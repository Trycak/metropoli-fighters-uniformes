import json
import pandas as pd
import streamlit as st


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

    df = pd.DataFrame(filas)
    st.dataframe(df, use_container_width=True, hide_index=True)
