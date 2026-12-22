"""
responder.py - Contestar dudas desde Claude Code, sin abrir la app

    python responder.py                    lista las dudas abiertas
    python responder.py respuestas.json    guarda las respuestas

respuestas.json: {"{id de la duda}": {"producto": "...", "categoria": "...",
"subcategoria": "...", "presentacion": "..."}} o {"quitar": true}.

Escribe pipeline/respuestas/{id}, igual que la pestaña Dudas. Después hay que
correr aplicar.py --escribir. No pisa una respuesta que ya se dio en la app.
"""

import sys
from datetime import datetime

from comun import cargar_json, get, put


def main():
    preguntas = get("pipeline/preguntas") or {}
    contestadas = get("pipeline/respuestas") or {}
    if len(sys.argv) < 2:
        for id_, q in preguntas.items():
            estado = " [ya contestada]" if id_ in contestadas else ""
            print(f"{id_}{estado}\n   {q['tienda']} {q.get('fecha')} «{q['texto']}» ${q.get('precio')}: {q.get('porque')}")
            for o in q.get("opciones") or []:
                print(f"     - {o.get('producto') or o.get('etiqueta')}")
        print(f"\nDudas abiertas: {len(preguntas)}")
        return
    respuestas = cargar_json(sys.argv[1], {})
    for id_, r in respuestas.items():
        if id_ not in preguntas:
            raise SystemExit(f"No existe la duda {id_}. No se guardó nada.")
        if not r.get("quitar") and not (r.get("producto") and r.get("categoria")):
            raise SystemExit(f"{id_}: falta producto o categoria. No se guardó nada.")
    for id_, r in respuestas.items():
        if id_ in contestadas:
            print(f"  [ya contestada en la app, se respeta] {id_}")
            continue
        put(f"pipeline/respuestas/{id_}", {**r, "respondido_en": datetime.now().isoformat(timespec="seconds")})
        print(f"  [respondida] {id_} -> {r.get('producto') or 'quitar'}")


if __name__ == "__main__":
    main()
