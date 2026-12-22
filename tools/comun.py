"""
comun.py - Piezas compartidas del pipeline de Mandadito

Configuración, acceso a Firebase por REST, respaldo, fechas y normalización
de texto. Solo librería estándar (Pillow solo lo usa preparar.py, y cryptography
solo hace falta cuando existe la clave de Firebase).
"""

import base64
import json
import os
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

# --- Configuracion -----------------------------------------------------------

BASE_URL = "https://compras-visor-default-rtdb.firebaseio.com"
ENTRADA = Path(r"C:\GoogleDrive\Tickets-compras")
PROCESO = Path(r"C:\dev\mandadito-proceso")
RESPALDOS = PROCESO / "respaldos"
# Cuenta de servicio de Firebase (JSON). Nunca va en el repo. Si no existe, se
# lee y escribe sin identificarse, que solo funciona con las reglas abiertas.
CLAVE = Path(os.environ.get("MANDADITO_CLAVE") or PROCESO / "clave-firebase.json")

# Misma lista que CONFIG_TIENDAS en index.html, más las que ya existen en datos.
TIENDAS = {
    "costco": ("Costco", "Cancún"),
    "walmart": ("Walmart", "Cancún"),
    "chedraui": ("Chedraui", "Cancún"),
    "chedpm": ("Chedraui P.M.", "Puerto Morelos"),
    "aki": ("Super Aki", "Puerto Morelos"),
    "ml": ("MercadoLibre", "Cancún"),
    "pachamama": ("Pachamama P.M.", "Puerto Morelos"),
    "oceanleader": ("Ocean Leader", "Cancún"),
    "multiproteinas": ("Multiproteínas", "Cancún"),
    "aurrera": ("Bodega Aurrera", "Puerto Morelos"),
    "similares": ("Farmacias Similares", "Puerto Morelos"),
    "delsol": ("Tiendas Del Sol", "Cancún"),
    "oxxo": ("Oxxo", "Puerto Morelos"),
    "gomart": ("GoMart", "Cancún"),
    "velvet": ("Papelería Velvet", "Puerto Morelos"),
    "soriana": ("Soriana", "Cancún"),
    "yza": ("Farmacia YZA", "Puerto Morelos"),
}

# Nodos de datos "de verdad" (los que lee la app). pipeline/ no cuenta.
NODOS_DATOS = ("tickets", "catalogo", "sesiones", "codigos", "equivalencias")


# --- Firebase ----------------------------------------------------------------


_token = {"valor": None, "vence": 0}


def _firmar(cuenta, ahora):
    """JWT firmado con la cuenta de servicio, para cambiarlo por un token de Google."""
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding

    def b64(b):
        return base64.urlsafe_b64encode(b).rstrip(b"=")

    cabeza = b64(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    cuerpo = b64(json.dumps({
        "iss": cuenta["client_email"], "aud": cuenta["token_uri"],
        "scope": "https://www.googleapis.com/auth/firebase.database https://www.googleapis.com/auth/userinfo.email",
        "iat": ahora, "exp": ahora + 3600,
    }).encode())
    llave = serialization.load_pem_private_key(cuenta["private_key"].encode(), None)
    firma = llave.sign(cabeza + b"." + cuerpo, padding.PKCS1v15(), hashes.SHA256())
    return (cabeza + b"." + cuerpo + b"." + b64(firma)).decode()


def _autorizacion():
    if not CLAVE.exists():
        return {}
    if time.time() > _token["vence"] - 120:
        cuenta = json.loads(CLAVE.read_text(encoding="utf-8"))
        datos = urllib.parse.urlencode({
            "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
            "assertion": _firmar(cuenta, int(time.time())),
        }).encode()
        with urllib.request.urlopen(cuenta["token_uri"], data=datos, timeout=30) as r:
            d = json.loads(r.read())
        _token.update(valor=d["access_token"], vence=time.time() + d["expires_in"])
    return {"Authorization": f"Bearer {_token['valor']}"}


def base_abierta():
    """True si cualquiera puede leer la base sin identificarse."""
    try:
        urllib.request.urlopen(f"{BASE_URL}/sesiones.json?shallow=true", timeout=30).close()
        return True
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            return False
        raise


def _pedir(metodo, ruta, valor=None):
    url = f"{BASE_URL}/{ruta}.json"
    data = None
    headers = _autorizacion()
    if valor is not None:
        data = json.dumps(valor, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=metodo, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            cuerpo = r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        if e.code in (401, 403) and not CLAVE.exists():
            raise SystemExit(f"Firebase pide identificarse y no está la clave: {CLAVE}\n"
                             "Pasos en docs/SEGURIDAD.md del repo.") from None
        raise
    return json.loads(cuerpo) if cuerpo else None


def get(ruta):
    return _pedir("GET", ruta)


def put(ruta, valor):
    return _pedir("PUT", ruta, valor)


def patch(ruta, valor):
    """Escritura múltiple en una sola llamada: {"a/b": 1, "c": null, ...}."""
    return _pedir("PATCH", ruta, valor)


def delete(ruta):
    return _pedir("DELETE", ruta)


def respaldo(etiqueta="respaldo"):
    """
    Baja la base completa a respaldos/{etiqueta}_{fecha}.json.
    Devuelve la ruta, o None si falló (quien llama debe cancelar).
    """
    RESPALDOS.mkdir(parents=True, exist_ok=True)
    try:
        datos = get("")
    except Exception as e:
        print(f"  [error] respaldo: {e}")
        return None
    if not datos or "tickets" not in datos:
        print("  [error] respaldo vacío o sin tickets/")
        return None
    ruta = RESPALDOS / f"{etiqueta}_{datetime.now():%Y%m%d_%H%M%S}.json"
    ruta.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    print(f"  respaldo: {ruta}")
    return ruta


# --- Fechas ------------------------------------------------------------------
# Firebase guarda "DD/MM/AAAA" (así lo escribe la app). Para comparar y ordenar
# se usa ISO "AAAA-MM-DD".


def a_iso(fecha):
    if not fecha:
        return ""
    fecha = str(fecha).strip()
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", fecha)
    if m:
        return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", fecha)
    if m:
        return fecha
    return ""


def a_firebase(fecha_iso):
    a, m, d = fecha_iso.split("-")
    return f"{d}/{m}/{a}"


# --- Texto -------------------------------------------------------------------


def sin_acentos(s):
    return "".join(
        c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn"
    )


def clave_texto(s):
    """
    Clave para la tabla de equivalencias: mayúsculas, sin acentos, sin
    signos, espacios simples. "Lch Desl. 1L" -> "LCH DESL 1L".
    Firebase no acepta . $ # [ ] / en claves, por eso se quitan.
    """
    s = sin_acentos(str(s or "")).upper()
    s = re.sub(r"[^A-Z0-9 %]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def clave_producto(s):
    """Clave para comparar nombres canónicos entre sí (detectar duplicados)."""
    return clave_texto(s).lower()


def cargar_json(ruta, defecto):
    ruta = Path(ruta)
    if ruta.exists():
        return json.loads(ruta.read_text(encoding="utf-8"))
    return defecto


def guardar_json(ruta, datos):
    Path(ruta).write_text(
        json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8"
    )
