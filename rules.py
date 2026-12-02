from typing import List, Set, Optional
from sqlalchemy.orm import Session
from database import DorsalAsignado

CATEGORIAS_ORDEN = [
    {"nombre": "Babybasket", "detalle": "Nacidos después de 2018"},
    {"nombre": "U8", "detalle": "Nacidos 2017–2018"},
    {"nombre": "U10", "detalle": "Nacidos 2015–2016"},
    {"nombre": "U12", "detalle": "Nacidos 2014"},
    {"nombre": "U13", "detalle": "Nacidos 2013"},
    {"nombre": "U14", "detalle": "Nacidos 2012"},
    {"nombre": "U15", "detalle": "Nacidos 2011"},
    {"nombre": "U16", "detalle": "Nacidos 2010"},
    {"nombre": "U17", "detalle": "Nacidos 2009"},
    {"nombre": "U18", "detalle": "Nacidos 2008"},
    {"nombre": "U19", "detalle": "Nacidos 2007"},
    {"nombre": "U21", "detalle": "Nacidos 2005–2006"},
]

NOMBRES_CATEGORIAS = [c["nombre"] for c in CATEGORIAS_ORDEN]
CATEGORIAS_CRUCE_MIXTO = {"U8", "U10", "U12"}
NUMEROS_FIBA = ["00", "0"] + [str(i) for i in range(1, 100)]


def _normalizar(texto: Optional[str]) -> str:
    return (texto or "").strip().lower()


def _hay_conflicto(
    rama_solicitada: str,
    cat_solicitada: str,
    rama_existente: str,
    cat_existente: str,
) -> bool:
    # 1. Cruce obligatorio en U8, U10 y U12 entre niños y niñas
    if cat_solicitada in CATEGORIAS_CRUCE_MIXTO and cat_existente == cat_solicitada:
        return True

    # 2. Si el registro existente está en U8, U10 o U12 femenino y se pide masculino (o viceversa),
    # además del cruce exacto arriba, aplicamos reglas propias de cada rama:
    if rama_solicitada == "Femenino":
        # En femenino no se repite en ninguna categoría femenina
        if rama_existente == "Femenino":
            return True
        # Y si la categoría solicitada es U8/U10/U12, tampoco puede coincidir con masculino de esa categoría
        if cat_solicitada in CATEGORIAS_CRUCE_MIXTO and rama_existente == "Masculino" and cat_existente == cat_solicitada:
            return True
        return False

    if rama_solicitada == "Masculino":
        idx_sol = NOMBRES_CATEGORIAS.index(cat_solicitada)
        idx_ex = NOMBRES_CATEGORIAS.index(cat_existente)

        if rama_existente == "Masculino":
            # Ventana de 3 categorías hacia arriba y hacia abajo para que nunca choquen al subir
            return abs(idx_sol - idx_ex) <= 3

        if rama_existente == "Femenino":
            # Si la categoría existente es U8, U10 o U12 femenino, bloquea esa misma categoría en masculino
            # y sus 3 superiores en masculino
            if cat_existente in CATEGORIAS_CRUCE_MIXTO:
                return 0 <= (idx_sol - idx_ex) <= 3
        return False

    return False


def obtener_estado_numeros(
    db: Session,
    rama: str,
    categoria: str,
    jugador_nombre: str = "",
    jugador_codigo: str = "",
) -> dict:
    asignados: List[DorsalAsignado] = (
        db.query(DorsalAsignado).filter(DorsalAsignado.activo == True).all()
    )

    nom_norm = _normalizar(jugador_nombre)
    cod_norm = _normalizar(jugador_codigo)

    bloqueados: Set[str] = set()
    propios: Set[str] = set()

    for reg in asignados:
        es_mismo_jugador = False
        if nom_norm and _normalizar(reg.jugador_nombre) == nom_norm and reg.rama == rama and reg.categoria == categoria:
            es_mismo_jugador = True
        if cod_norm and reg.jugador_codigo and _normalizar(reg.jugador_codigo) == cod_norm and reg.rama == rama and reg.categoria == categoria:
            es_mismo_jugador = True

        if es_mismo_jugador:
            propios.add(reg.numero)
            continue

        if _hay_conflicto(rama, categoria, reg.rama, reg.categoria):
            bloqueados.add(reg.numero)

    # Si un número está en propios y no fue bloqueado por otro, queda disponible como "tuyo"
    bloqueados -= propios

    return {
        "todos": NUMEROS_FIBA,
        "bloqueados": sorted(list(bloqueados)),
        "propios": sorted(list(propios)),
    }
