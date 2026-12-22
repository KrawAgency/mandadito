"""
unificar_nombres.py - Junta productos repetidos con distinto nombre

    python unificar_nombres.py                      (muestra qué cambiaría)
    python unificar_nombres.py --incluir papa,huevo (suma grupos de DUDOSOS)
    python unificar_nombres.py --escribir           (respaldo + escritura)

Renombra en tickets/, catalogo/, codigos/, equivalencias/ y lista/, y deja una
sola fila de catálogo por producto y tienda. Nada se pierde: lo que se quita
queda en archivo/unificar_{fecha}/. Todo entra en UNA escritura (PATCH).

Para juntar otros productos, agrega la pareja a SEGUROS.
"""

import sys
from datetime import datetime

from comun import clave_producto, get, patch, respaldo

# nombre viejo -> nombre que queda
SEGUROS = {
    # Mismo producto, escrito distinto
    "Bisteck de Res a granel": "Bistec de Res a granel",
    "Tuny Jumbo en agua aleta amarilla": "Tuny Jumbo Atún en agua aleta amarilla",
    "Semilla de Chía Buenahora 1kg · Superfood Omega-3": "Semilla de Chía Buenahora 1kg",
    "Trapos de Papel Regio Uso Rudo 75 hojas triples": "Trapos de Papel Regio Uso Rudo",
    "Regio Trapos de Papel Uso Rudo": "Trapos de Papel Regio Uso Rudo",
    "Rexona Clinical Crema 3x XL (café)": "Rexona Clinical Crema 3x XL",
    "OLD SPICE Dragonblast cedro": "Old Spice Dragonblast barra desodorante 50g",
    "OLD SPICE Fresh / Ocean Legend": "Old Spice Ocean Legend barra desodorante 50g",
    "Old Spice VIP barra 50g": "Old Spice VIP barra desodorante 50g",
    "Suavitel Cuidado Superior": "Suavitel Cuidado Superior 3L",
    "Verde Valle Frijol Negro grano 1kg": "Verde Valle Frijol Negro grano",
    "Kefir Natural": "Kefirnat 946ml",
    "Tocino Ahumado Sabori/Safar": "Tocino Ahumado Sabori 200g",
    "Chile Serrano": "Chile Serrano a granel",
    "Aguacate a granel": "Aguacate Hass a granel",
    "Jabón Grisi pack higiene": "Jabón Grisi 4-pack",
    # Notas metidas en el nombre
    "Old Spice VIP barra desodorante 50g — sistema marcó $77 (antes estante $50)": "Old Spice VIP barra desodorante 50g",
    "Old Spice Ocean Legend barra — precio unitario": "Old Spice Ocean Legend barra desodorante 50g",
    "Avena Grano de Oro hojuelas — precio unitario suelto": "Avena en Hojuelas Grano de Oro",
    # Para que se encuentren al buscar "carne" o "leche"
    "Carne Molida Fina 95/5kg": "Carne Molida Fina 95/5 a granel",
    "Molida de Res a granel": "Carne Molida de Res a granel",
    "Molida Selecta de Res a granel": "Carne Molida Selecta de Res a granel",
    "Santa Clara Deslactosada 1L": "Leche Santa Clara Deslactosada 1L",
}

# Puede que sean lo mismo: solo con --incluir
DUDOSOS = {
    "papa": {"Papa Blanca Alpha": "Papa Blanca a granel", "Papa Blanca E a granel": "Papa Blanca a granel"},
    "huevo": {"Huevo San Juan": "Huevo San Juan Blanco 30 pzas"},
    "manzana": {"Manzana Roja Mediana": "Manzana Roja a granel"},
}


def armar(mapa, d, etiqueta):
    """Devuelve (cambios, cuentas {viejo: n registros}, filas de catálogo repetidas)."""
    cambios, cuentas = {}, {v: 0 for v in mapa}
    archivo = f"archivo/unificar_{etiqueta}"

    def renombra(ruta, r):
        viejo = r.get("producto") if isinstance(r, dict) else None
        if viejo not in mapa:
            return r
        cuentas[viejo] += 1
        cambios[f"{ruta}/producto"] = mapa[viejo]
        cambios[f"{archivo}/nombres/{ruta}"] = viejo
        return dict(r, producto=mapa[viejo])

    for k, t in d["tickets"].items():
        renombra(f"tickets/{k}", t)
    for k, c in d["codigos"].items():
        renombra(f"codigos/{k}", c)
    for tienda, textos in d["equivalencias"].items():
        for texto, e in textos.items():
            nuevo = renombra(f"equivalencias/{tienda}/{texto}", e)
            if e.get("alternativas"):
                alt = sorted({mapa.get(a, a) for a in e["alternativas"]} - {nuevo["producto"]})
                if alt != sorted(e["alternativas"]):
                    cambios[f"equivalencias/{tienda}/{texto}/alternativas"] = alt or None
                    if not alt:   # ya no hay dos productos posibles
                        cambios[f"equivalencias/{tienda}/{texto}/ambiguo"] = None

    grupos = {}
    for k, c in d["catalogo"].items():
        nuevo = renombra(f"catalogo/{k}", c)
        if "SIN IDENTIFICAR" in nuevo["producto"].upper():   # no se sabe si son lo mismo
            continue
        grupos.setdefault((clave_producto(nuevo["producto"]), nuevo.get("tienda")), []).append((k, nuevo))
    repetidas = []
    for filas in grupos.values():
        if len(filas) < 2:
            continue
        # Se queda la que tiene código; si no, la más reciente
        filas.sort(key=lambda f: (bool(f[1].get("codigo")), f[0].startswith("c_"), f[0]))
        for k, c in filas[:-1]:
            repetidas.append((c["producto"], c["tienda"], c["precio"], filas[-1][1]["precio"]))
            for ruta in [r for r in (f"catalogo/{k}/producto", f"{archivo}/nombres/catalogo/{k}") if r in cambios]:
                del cambios[ruta]
            cambios[f"{archivo}/catalogo/{k}"] = d["catalogo"][k]
            cambios[f"catalogo/{k}"] = None

    lista = d["lista"]
    for k, i in (enumerate(lista) if isinstance(lista, list) else lista.items()):
        if i and i.get("nombre") in mapa:
            cambios[f"lista/{k}/nombre"] = mapa[i["nombre"]]
    return cambios, cuentas, repetidas


def main():
    escribir = "--escribir" in sys.argv
    incluir = sys.argv[sys.argv.index("--incluir") + 1].split(",") if "--incluir" in sys.argv else []
    mapa = dict(SEGUROS)
    for g in incluir:
        mapa.update(DUDOSOS[g])
    if set(mapa) & set(mapa.values()):
        raise SystemExit("Hay un nombre que es viejo y nuevo a la vez.")
    if escribir and not respaldo("antes_unificar"):
        raise SystemExit("Respaldo fallido: no se escribió nada.")
    d = {n: get(n) or {} for n in ("tickets", "catalogo", "codigos", "equivalencias", "lista")}
    cambios, cuentas, repetidas = armar(mapa, d, datetime.now().strftime("%Y%m%d"))
    for viejo, nuevo in mapa.items():
        if cuentas[viejo]:
            print(f"  {viejo}  →  {nuevo}   ({cuentas[viejo]} registros)")
    print(f"\nFilas de catálogo repetidas que se archivan: {len(repetidas)}")
    for p, t, viejo, queda in sorted(repetidas):
        print(f"  {p} · {t}: ${viejo} (queda ${queda})")
    print(f"\nEscrituras: {len(cambios)}")
    if not cambios:
        print("Nada que cambiar.")
    elif escribir:
        patch("", cambios)
        print("Guardado.")
    else:
        print("MODO PRUEBA: no se escribió nada. Usa --escribir.")


if __name__ == "__main__":
    main()
