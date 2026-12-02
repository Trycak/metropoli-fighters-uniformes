import uuid
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import SessionLocal, init_db, DorsalAsignado, Pedido, ConfigDisplay
from rules import CATEGORIAS_ORDEN, obtener_estado_numeros

app = FastAPI(title="Metrópoli Fighters - Tienda de Uniformes")
init_db()

app.mount("/static", StaticFiles(directory="static"), name="static")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class ItemPedido(BaseModel):
    tipo_compra: str               # "jugador" | "padres"
    equipacion: str                # "Casa" | "Visita" | "Padres"
    prenda: str                    # "Uniforme completo" | "Solo camiseta" | "Solo short"
    rama: Optional[str] = None
    categoria: Optional[str] = None
    jugador_nombre: Optional[str] = None
    dorsal_numero: Optional[str] = None   # Ej. "12" o "7 / 14 / 23" en padres
    dorsal_nombre: Optional[str] = None
    talla_camiseta: Optional[str] = None
    talla_short: Optional[str] = None
    cantidad: int = 1


class CrearPedidoRequest(BaseModel):
    comprador_nombre: str
    comprador_telefono: str
    comprador_email: Optional[str] = ""
    notas: Optional[str] = ""
    items: List[ItemPedido]


@app.get("/")
def home():
    return FileResponse("static/index.html")


@app.get("/api/config")
def get_config(db: Session = Depends(get_db)):
    cfg = db.query(ConfigDisplay).first()
    return {
        "categorias": CATEGORIAS_ORDEN,
        "display": {
            "num_top_pct": cfg.num_top_pct,
            "num_size_px": cfg.num_size_px,
            "nom_top_pct": cfg.nom_top_pct,
            "nom_size_px": cfg.nom_size_px,
        },
    }


@app.get("/api/numeros-disponibles")
def numeros_disponibles(
    rama: str,
    categoria: str,
    jugador_nombre: str = "",
    jugador_codigo: str = "",
    db: Session = Depends(get_db),
):
    return obtener_estado_numeros(db, rama, categoria, jugador_nombre, jugador_codigo)


@app.post("/api/pedidos")
def crear_pedido(payload: CrearPedidoRequest, db: Session = Depends(get_db)):
    if not payload.items:
        raise HTTPException(status_code=400, detail="El carrito está vacío.")

    # Validar y registrar dorsales oficiales de jugadores
    for item in payload.items:
        if item.tipo_compra == "jugador" and item.dorsal_numero:
            estado = obtener_estado_numeros(
                db,
                rama=item.rama,
                categoria=item.categoria,
                jugador_nombre=item.jugador_nombre or "",
                jugador_codigo=payload.comprador_telefono,
            )
            if item.dorsal_numero in estado["bloqueados"]:
                raise HTTPException(
                    status_code=409,
                    detail=f"El número #{item.dorsal_numero} ya no está disponible en {item.categoria} ({item.rama}).",
                )

            # Si aún no está registrado para este jugador, lo asignamos
            if item.dorsal_numero not in estado["propios"]:
                nuevo_dorsal = DorsalAsignado(
                    numero=item.dorsal_numero,
                    rama=item.rama,
                    categoria=item.categoria,
                    jugador_nombre=item.jugador_nombre or payload.comprador_nombre,
                    jugador_codigo=payload.comprador_telefono,
                )
                db.add(nuevo_dorsal)

    codigo = "MF-" + uuid.uuid4().hex[:6].upper()
    pedido = Pedido(
        codigo_pedido=codigo,
        comprador_nombre=payload.comprador_nombre,
        comprador_telefono=payload.comprador_telefono,
        comprador_email=payload.comprador_email,
        items=[i.model_dump() for i in payload.items],
        notas=payload.notas,
    )
    db.add(pedido)
    db.commit()
    return {"ok": True, "codigo_pedido": codigo}


# Endpoint listo para conectar Webhook de pasarela de pagos en el futuro
@app.post("/api/webhooks/pagos")
async def webhook_pagos(data: dict, db: Session = Depends(get_db)):
    codigo = data.get("codigo_pedido")
    estado_pago = data.get("status")
    if codigo and estado_pago == "APPROVED":
        pedido = db.query(Pedido).filter(Pedido.codigo_pedido == codigo).first()
        if pedido:
            pedido.estado = "Confirmado"
            db.commit()
    return {"received": True}
