import json
import os
import pandas as pd
import streamlit as st
from database import SessionLocal, init_db, DorsalAsignado, Pedido, ConfigDisplay

st.set_page_config(page_title="Admin | Metrópoli Fighters", layout="wide")
init_db()

ADMIN_PASS = os.getenv("ADMIN_PASSWORD", "fighters2026")

if "auth" not in st.session_state:
    st.session_state.auth = False

if not st.session_state.auth:
    st.title("🏀 Metrópoli Fighters — Panel Administrativo")
    pwd = st.text_input("Contraseña de administrador", type="password")
    if st.button("Ingresar"):
        if pwd == ADMIN_PASS:
            st.session_state.auth = True
            st.rerun()
        else:
            st.error("Contraseña incorrecta")
    st.stop()


def _parsear_items(items):
    if isinstance(items, str):
        try:
            return json.loads(items)
        except Exception:
            return []
    return items or []


def render_tabla_items_pedido(items):
    data = _parsear_items(items)
    if not data:
        st.caption("Sin artículos en este pedido.")
        return

    if any(str(it.get("dorsal_numero")) == "00" for it in data):
        st.warning("Este pedido contiene un dorsal heredado (00) registrado antes de la restricción.")

    filas = []
    for it in data:
        tipo = it.get("tipo_compra", "jugador")
        if tipo == "padres":
            filas.append({
                "Tipo": "Padres / Fans",
                "Equipación": it.get("equipacion", "Padres"),
                "Prenda": it.get("prenda", "Camiseta Padres / Afición"),
                "Jugador": "-",
                "Categoría / Rama": "-",
                "Dorsal": it.get("dorsal_numero") or "-",
                "Nombre Espalda": it.get("dorsal_nombre") or "-",
                "Tallas": f"Cam: {it.get('talla_camiseta', '-')}",
                "Cant.": it.get("cantidad", 1),
            })
        else:
            tallas = []
            if it.get("talla_camiseta"):
                tallas.append(f"Cam {it['talla_camiseta']}")
            if it.get("talla_short"):
                tallas.append(f"Short {it['talla_short']}")

            rama_cat = " ".join(
                x for x in [it.get("categoria"), it.get("rama")] if x
            ) or "-"

            filas.append({
                "Tipo": "Jugador(a)",
                "Equipación": it.get("equipacion", "-"),
                "Prenda": it.get("prenda", "-"),
                "Jugador": it.get("jugador_nombre", "-"),
                "Categoría / Rama": rama_cat,
                "Dorsal": f"#{it.get('dorsal_numero')}" if it.get("dorsal_numero") else "-",
                "Nombre Espalda": it.get("dorsal_nombre") or "-",
                "Tallas": " | ".join(tallas) if tallas else "-",
                "Cant.": it.get("cantidad", 1),
            })

    st.dataframe(pd.DataFrame(filas), use_container_width=True, hide_index=True)


db = SessionLocal()
st.title("🏀 Administración de Uniformes — Metrópoli Fighters")

tab1, tab2, tab3 = st.tabs(["📦 Pedidos y Producción", "🔢 Control de Dorsales FIBA", "🎨 Calibrar Display"])

with tab1:
    pedidos = db.query(Pedido).order_by(Pedido.creado_en.desc()).all()
    if not pedidos:
        st.info("Aún no hay pedidos registrados.")
    else:
        filas_produccion = []
        estados_validos = ["Recibido", "Confirmado", "En producción", "Listo en academia", "Entregado"]
        for p in pedidos:
            estado_idx = estados_validos.index(p.estado) if p.estado in estados_validos else 0
            items_pedido = _parsear_items(p.items)
            with st.expander(f"{p.codigo_pedido} | {p.comprador_nombre} ({p.comprador_telefono}) — Estado: {p.estado}"):
                nuevo_estado = st.selectbox(
                    "Estado del pedido",
                    estados_validos,
                    index=estado_idx,
                    key=f"est_{p.id}",
                )
                if st.button("Guardar estado", key=f"btn_{p.id}"):
                    p.estado = nuevo_estado
                    db.commit()
                    st.success("Estado actualizado")
                    st.rerun()

                render_tabla_items_pedido(items_pedido)

            for it in items_pedido:
                filas_produccion.append({
                    "Pedido": p.codigo_pedido,
                    "Estado": p.estado,
                    "Comprador": p.comprador_nombre,
                    "Teléfono": p.comprador_telefono,
                    "Tipo": it.get("tipo_compra"),
                    "Equipación": it.get("equipacion"),
                    "Prenda": it.get("prenda"),
                    "Rama": it.get("rama", "-"),
                    "Categoría": it.get("categoria", "-"),
                    "Jugador": it.get("jugador_nombre", "-"),
                    "Dorsal #": it.get("dorsal_numero", "-"),
                    "Nombre Espalda": it.get("dorsal_nombre", "-"),
                    "Talla Camiseta": it.get("talla_camiseta", "-"),
                    "Talla Short": it.get("talla_short", "-"),
                })

        df_prod = pd.DataFrame(filas_produccion)
        st.subheader("Hoja Consolidada para Confección")
        st.dataframe(df_prod, use_container_width=True)
        st.download_button(
            "⬇️ Descargar CSV para Producción",
            data=df_prod.to_csv(index=False).encode("utf-8-sig"),
            file_name="produccion_metropoli_fighters.csv",
            mime="text/csv",
        )

with tab2:
    dorsales = db.query(DorsalAsignado).filter(DorsalAsignado.activo == True).all()
    if dorsales:
        df_d = pd.DataFrame([
            {"ID": d.id, "Rama": d.rama, "Categoría": d.categoria, "Número": d.numero, "Jugador": d.jugador_nombre, "Contacto": d.jugador_codigo}
            for d in dorsales
        ])
        st.dataframe(df_d, use_container_width=True)
        id_liberar = st.number_input("ID de registro a liberar", min_value=1, step=1)
        if st.button("Liberar dorsal"):
            reg = db.query(DorsalAsignado).filter(DorsalAsignado.id == id_liberar).first()
            if reg:
                reg.activo = False
                db.commit()
                st.warning(f"Dorsal #{reg.numero} liberado.")
                st.rerun()
    else:
        st.info("No hay dorsales asignados todavía.")

with tab3:
    cfg = db.query(ConfigDisplay).first()
    st.write("Ajusta dónde se dibujan el nombre y el número sobre tus imágenes reales:")
    c1, c2 = st.columns(2)
    with c1:
        nom_top = st.slider("Posición vertical Nombre (%)", 10, 80, cfg.nom_top_pct)
        nom_size = st.slider("Tamaño letra Nombre (px)", 12, 42, cfg.nom_size_px)
    with c2:
        num_top = st.slider("Posición vertical Número (%)", 15, 85, cfg.num_top_pct)
        num_size = st.slider("Tamaño letra Número (px)", 28, 96, cfg.num_size_px)

    if st.button("Guardar calibración"):
        cfg.nom_top_pct = nom_top
        cfg.nom_size_px = nom_size
        cfg.num_top_pct = num_top
        cfg.num_size_px = num_size
        db.commit()
        st.success("Calibración guardada.")

db.close()
