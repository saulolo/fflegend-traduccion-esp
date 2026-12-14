"""Genera los parches BPS del parcheador en parche/bps/ (SPEC 10).

Uso (desde la raíz del proyecto): python parche/build_patch.py

Compila la ROM española en memoria con la misma lógica que herramientas/compilar.py
(con acentos) y escribe un .bps por cada ROM de entrada aceptada, más parches.json
(SHA-1 de cada entrada → su .bps, y SHA-1 de la ROM española). No usa rom_mod.wsc,
para no generar el parche desde una compilación vieja. Solo lee original/.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "herramientas"))

import bps  # noqa: E402
from compilar import con_checksum, insertar, verificar_insercion  # noqa: E402
from extraer import RUTA_TEXTO, consola_utf8, leer_json  # noqa: E402
from rom_base import RUTA_JP, RomError, cargar_base  # noqa: E402

VERSION = "1.0"
NOMBRE = f"MakaiToushiSaGa_ES_v{VERSION}"
TAMANO = 0x400000
METADATOS = f"Makai Toushi SaGa (WSC) - Traducción al español v{VERSION} - Saulolo"
SALIDA = HERE / "bps"
MANIFIESTO = SALIDA / "parches.json"
RUTA_ENG_2011 = Path("original/eng/Makai Toushi Sa-Ga (J) [T+Eng].wsc")

SHA1_BASE = "f800e5305292a81be738f15426269329a8d139b1"
# (SHA-1 esperado, nombre para el usuario, sufijo del .bps, ruta en original/ o None = base en memoria)
ENTRADAS = [
    (SHA1_BASE, "inglesa v1.2 (Tower Reversed)", "desde_ingles_v1.2", None),
    ("92c06eebbe04765d6babf371a8154b21502156b0", "inglesa 2011", "desde_ingles_2011", RUTA_ENG_2011),
    ("6b7a9b810c932974cbda4de7178cf0ea5a90e628", "japonesa", "desde_japones", RUTA_JP),
]


def sha1(datos: bytes) -> str:
    return hashlib.sha1(datos).hexdigest()


def rom_espanola(base: bytes) -> bytes:
    """ROM española como la de `compilar.py` sin `--sin-acentos`. Lanza SystemExit si falla."""
    entradas = leer_json(RUTA_TEXTO)
    rom, errores = insertar(base, entradas, sin_acentos=False)
    if not errores:
        errores = verificar_insercion(rom, entradas, sin_acentos=False)
    if errores:
        for err in errores:
            print(f"ERROR: {err}", file=sys.stderr)
        raise SystemExit(f"[-] {len(errores)} errores al compilar: no se generó ningún parche.")
    return con_checksum(rom)


def main() -> int:
    consola_utf8()
    os.chdir(REPO)  # las rutas de herramientas/ son relativas a la raíz
    try:
        base = cargar_base()
    except RomError as err:
        print(f"[-] {err}", file=sys.stderr)
        return 1
    destino = rom_espanola(base)
    if len(destino) != TAMANO:
        print(f"[-] la ROM española mide {len(destino):,} B, se esperaban {TAMANO:,}", file=sys.stderr)
        return 1
    destino_sha1 = sha1(destino)
    print(f"[+] ROM española: SHA-1 {destino_sha1}, CRC32 {bps.crc32(destino):08X}")

    origenes = {}
    for esperado, nombre, _, ruta in ENTRADAS:
        datos = base if ruta is None else (ruta.read_bytes() if ruta.is_file() else None)
        if datos is None:
            print(f"[-] no se encuentra {ruta}", file=sys.stderr)
            return 1
        if sha1(datos) != esperado or len(datos) != TAMANO:
            print(f"[-] ROM {nombre}: SHA-1 {sha1(datos)}, se esperaba {esperado}", file=sys.stderr)
            return 1
        origenes[esperado] = datos

    SALIDA.mkdir(exist_ok=True)
    manifiesto = {"version": VERSION, "tamano": TAMANO, "destino_sha1": destino_sha1, "entradas": {}}
    for esperado, nombre, sufijo, _ in ENTRADAS:
        origen = origenes[esperado]
        parche = bps.crear_bps(origen, destino, METADATOS)
        if bps.aplicar_bps(origen, parche) != destino:
            print(f"[-] el parche desde la ROM {nombre} no reproduce la ROM española", file=sys.stderr)
            return 1
        archivo = f"{NOMBRE}_{sufijo}.bps"
        (SALIDA / archivo).write_bytes(parche)
        manifiesto["entradas"][esperado] = {"nombre": nombre, "bps": archivo}
        print(f"[+] {SALIDA.relative_to(REPO) / archivo}: {len(parche):,} B")
    MANIFIESTO.write_text(json.dumps(manifiesto, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[+] {MANIFIESTO.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
