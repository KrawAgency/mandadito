"""
verificar.py - Revisa que la base esté sana (solo lectura)

    python verificar.py

Tickets que no cuadran con sus artículos, artículos sin ticket, compras del
pipeline sin fila en el catálogo de su tienda, tiendas sin alta y lo que quede
en pipeline/. Sale con código 1 si hay algo que revisar.
"""

import sys
from concurrent.futures import ThreadPoolExecutor

from comun import TIENDAS, base_abierta, get

# Diferencias ya explicadas: no son errores.
CONOCIDAS = {"s_20260105_203443": "accesorio devuelto; Fernando pidió no contarlo"}


def revisar(sesiones, tickets, catalogo, pipeline):
    fallas = []
    sumas = {}
    for k, t in tickets.items():
        if t.get("tipo") != "compra":
            continue
        if t.get("sesion") not in sesiones:
            fallas.append(f"artículo sin ticket: {k} {t['producto']}")
        sumas[t.get("sesion")] = sumas.get(t.get("sesion"), 0) + t["precio"] * t["cantidad"]
    for k, s in sesiones.items():
        dif = round((s.get("total") or 0) - sumas.get(k, 0), 2)
        if abs(dif) > 0.05 and k not in CONOCIDAS:
            fallas.append(f"no cuadra: {k} {s['tienda']} {s['fecha']} diferencia ${dif}")
    en_catalogo = {(c["producto"], c.get("tienda")) for c in catalogo.values()}
    for k, t in tickets.items():
        if k.startswith("t_20") and (t["producto"], t["tienda"]) not in en_catalogo:
            fallas.append(f"sin fila en catálogo: {t['tienda']} {t['producto']} ({k})")
    for tienda in sorted({s["tienda"] for s in sesiones.values()} - set(TIENDAS)):
        fallas.append(f"tienda sin alta en comun.py e index.html: {tienda}")
    if (pipeline or {}).get("pendientes"):
        fallas.append(f"{len(pipeline['pendientes'])} tickets subidos sin guardar: corre aplicar.py --escribir")
    return fallas


def main():
    with ThreadPoolExecutor(4) as ex:
        s, t, c, p = [r or {} for r in ex.map(get, ("sesiones", "tickets", "catalogo", "pipeline"))]
    fallas = revisar(s, t, c, p)
    print(f"Tickets: {len(s)}   Artículos: {len(t)}   Catálogo: {len(c)}   "
          f"Dudas abiertas: {len(p.get('preguntas') or {})}")
    for f in fallas:
        print(f"  [revisar] {f}")
    if base_abierta():
        print("  [aviso] la base sigue abierta: cualquiera con la dirección la lee y la escribe (docs/SEGURIDAD.md)")
    print("Todo en orden." if not fallas else f"{len(fallas)} cosas por revisar.")
    sys.exit(1 if fallas else 0)


if __name__ == "__main__":
    main()
