"""
borrador.py - Ayudas para escribir los borradores del paso 2

La extracción (Claude) lee las fotos y escribe un script corto que llama a
estas funciones. Resuelven solas el producto por código de barras o
equivalencia, copian categoría y presentación del catálogo, calculan el precio
por pieza y comprueban la suma contra el total impreso.

    import sys; sys.path.insert(0, r"C:\\dev\\mandadito\\tools")
    from functools import partial
    from borrador import articulo, duda, no_ticket, ticket

    c = partial(articulo, "chedpm")
    ticket("20261112_150729", "chedpm", "Chedraui Puerto Morelos (663)",
           "2026-11-12", "15:06", 32.19, [
        c("Chile Serrano Kg", 1.19, kg=.024, precio_kg=49.90),   # ya conocido
        c("Totopo Nat SB 500g", 31),
        c("Baguette", 20, producto="Baguette", categoria="Panadería",
          subcategoria="Pan dulce", presentacion="pza"),          # nuevo
    ], articulos=3, ocultar={"20261112_150729.jpg": [[.352, .443]]})

Un texto que nadie conoce y viene sin `producto` detiene el script: así no se
cuela un nombre inventado.
"""

import json

from comun import PROCESO, get
from contexto import construir, resolver

BORRADORES = PROCESO / "borradores"
_datos = {}


def _contexto():
    if not _datos:
        _datos["ctx"] = construir()   # fresco: contexto.json puede ser de otro día
        _datos["catalogo"] = {}
        for c in (get("catalogo") or {}).values():
            _datos["catalogo"].setdefault(c["producto"], c)
    return _datos["ctx"], _datos["catalogo"]


def articulo(tienda, texto, importe, cantidad=1, *, kg=None, precio_kg=None, codigo=None,
             producto=None, categoria=None, subcategoria="", presentacion="",
             descuento=0, promo=None, confianza="alta", notas="", preguntar=None):
    """Un renglón. `importe` es el total del renglón a precio de lista."""
    ctx, catalogo = _contexto()
    if producto is None:
        producto, via = resolver(ctx, tienda, texto, codigo)
        if not producto:
            raise SystemExit(f"Sin producto conocido para {tienda} «{texto}»: pásale producto=")
        match = via
    else:
        match = "catalogo" if producto in catalogo else "nuevo"
    if not categoria:
        base = catalogo.get(producto)
        if not base:
            raise SystemExit(f"«{producto}» no está en el catálogo: pásale categoria=")
        categoria = base["categoria"]
        subcategoria = base.get("subcategoria", "")
        presentacion = base.get("presentacion", "")
    if kg and abs(kg * precio_kg - importe) > 0.02:
        print(f"  [ojo] {texto}: {kg} kg x ${precio_kg} = {kg * precio_kg:.2f}, el ticket dice {importe}")
    d = {
        "texto": texto, "codigo": codigo, "cantidad": cantidad, "importe": importe,
        "descuento": descuento, "promo": promo,
        "precio_unitario": round((importe - descuento) / cantidad + 1e-9, 2),
        "granel": {"peso_kg": kg, "precio_kg": precio_kg} if kg else None,
        "producto": producto, "categoria": categoria, "subcategoria": subcategoria,
        "presentacion": presentacion, "match": match, "confianza": confianza, "notas": notas,
    }
    if preguntar:
        d["preguntar"] = preguntar
    return d


def duda(porque, *opciones):
    """duda("¿Pollo o res?", ("Milanesa de Pollo a granel", "Carnes y Pescados", "Ave"), ...)"""
    return {"porque": porque, "opciones": [
        {"producto": p, "categoria": c, "subcategoria": s} for p, c, s in opciones]}


def _guardar(d):
    BORRADORES.mkdir(parents=True, exist_ok=True)
    (BORRADORES / f"{d['id']}.json").write_text(
        json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def ticket(id_, tienda, sucursal, fecha, hora, total, items, *, articulos=None, pago="tarjeta",
           ocultar=None, fotos=None, subtotal=None, ahorro=0, dudas=(), rotar=None):
    d = {
        "id": id_, "fotos": fotos or [f"{id_}.jpg"], "tipo": "ticket", "tienda": tienda,
        "sucursal": sucursal, "fecha": fecha, "hora": hora, "subtotal": subtotal,
        "total": total, "ahorro": ahorro, "articulos_impresos": articulos,
        "forma_pago": pago, "ocultar": ocultar or {}, "items": items, "dudas": list(dudas),
    }
    if rotar:
        d["rotar"] = rotar
    _guardar(d)
    dif = round(total - sum(i["precio_unitario"] * i["cantidad"] for i in items), 2)
    marca = "" if abs(dif) <= 0.05 else f"   <<< NO CUADRA, diferencia ${dif}"
    print(f"{id_}  {tienda} {fecha} ${total:,.2f} · {len(items)} art.{marca}")


def no_ticket(id_, motivo, fotos=None):
    _guardar({"id": id_, "fotos": fotos or [f"{id_}.jpg"], "tipo": "no_ticket", "dudas": [motivo]})
    print(f"{id_}  no_ticket: {motivo}")
