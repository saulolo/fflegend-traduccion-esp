"""Genera `rom_mod.wsc` insertando los `es` de `texto.json` in situ.

Cada traducción se escribe en su mismo `off` y ocupa como máximo los bytes del
original; el sobrante se rellena con espacios (nunca con terminadores).

Uso (desde la raíz del proyecto):
    python herramientas/compilar.py [--sin-acentos]
"""

import argparse
import sys
from pathlib import Path

from extraer import RUTA_TEXTO, consola_utf8, largo_original, leer_json, region_de_off
from rom_base import RomError, cargar_base, crc32
from tabla import ESPACIO, codificar, decodificar

RUTA_ROM_MOD = Path("rom_mod.wsc")

# --sin-acentos: puente hasta tener glifos de acentos (spec de fuente).
_SIN_ACENTOS = str.maketrans("áéíóúüñÁÉÍÓÚÜÑ", "aeiouunAEIOUUN", "¿¡")


def quitar_acentos(texto: str) -> str:
    """Quita tildes, diéresis y la tilde de la ñ; elimina `¿` y `¡`."""
    return texto.translate(_SIN_ACENTOS)


def espacio_disponible(entrada: dict) -> int:
    """Bytes originales de la entrada (objeto: 7)."""
    return largo_original(entrada)


def codificar_es(entrada: dict, sin_acentos: bool) -> bytes:
    """`es` codificado en el modo de su región, sin relleno. ValueError si hay glifo desconocido."""
    modo = region_de_off(int(entrada["off"], 16))["modo"]
    es = quitar_acentos(entrada["es"]) if sin_acentos else entrada["es"]
    return codificar(es, modo)


def checksum(rom: bytes) -> int:
    """Suma de 16 bits de todos los bytes salvo los 2 últimos (footer WonderSwan)."""
    return sum(rom[:-2]) & 0xFFFF


def con_checksum(rom: bytes) -> bytes:
    """ROM con el checksum del footer (últimos 2 bytes, LE) recalculado."""
    return rom[:-2] + checksum(rom).to_bytes(2, "little")


def validar_entrada(entrada: dict, sin_acentos: bool = False) -> str | None:
    """Error de la entrada (no codifica / no cabe) o None si su `es` se puede insertar."""
    try:
        datos = codificar_es(entrada, sin_acentos)
        disponible = espacio_disponible(entrada)
    except ValueError as err:
        return str(err)
    if len(datos) > disponible:
        return f"no cabe ('es' {len(datos)} bytes, disponible {disponible})"
    return None


def insertar(base: bytes, entradas: list[dict], sin_acentos: bool
             ) -> tuple[bytes, list[str]]:
    """Devuelve (rom nueva, errores). Con algún error la ROM no debe escribirse."""
    rom = bytearray(base)
    errores = []
    for e in entradas:
        if not e.get("es"):
            continue
        error = validar_entrada(e, sin_acentos)
        if error:
            errores.append(f"{e['off']}: {error}")
            continue
        off = int(e["off"], 16)
        datos = codificar_es(e, sin_acentos)
        disponible = espacio_disponible(e)
        relleno = ESPACIO[region_de_off(off)["modo"]]
        rom[off:off + disponible] = datos.ljust(disponible, bytes([relleno]))
    return bytes(rom), errores


def verificar_insercion(rom: bytes, entradas: list[dict], sin_acentos: bool) -> list[str]:
    """Re-decodifica cada `off` con `es` en la ROM nueva y lo compara con `es` (sin relleno)."""
    errores = []
    for e in entradas:
        if not e.get("es"):
            continue
        off = int(e["off"], 16)
        modo = region_de_off(off)["modo"]
        leido = decodificar(rom[off:off + espacio_disponible(e)], modo).rstrip(" ")
        esperado = (quitar_acentos(e["es"]) if sin_acentos else e["es"]).rstrip(" ")
        if leido != esperado:
            errores.append(f"{e['off']}: verificación: se leyó {leido!r}, se esperaba {esperado!r}")
    return errores


def main(argv: list[str] | None = None) -> int:
    consola_utf8()
    parser = argparse.ArgumentParser(description="Inserta los 'es' de texto.json en rom_mod.wsc.")
    parser.add_argument("--sin-acentos", action="store_true",
                        help="quita tildes y ñ, y elimina ¿¡ (hasta tener glifos)")
    args = parser.parse_args(argv)
    try:
        base = cargar_base()
        entradas = leer_json(RUTA_TEXTO)
    except (RomError, ValueError) as err:
        print(f"ERROR: {err}", file=sys.stderr)
        print(f"No se escribió {RUTA_ROM_MOD}.", file=sys.stderr)
        return 1
    for e in entradas:
        if e.get("es") and e.get("tipo") == "dudoso":
            print(f"AVISO: {e['off']} es 'dudoso' (posible código) y se inserta", file=sys.stderr)
    rom, errores = insertar(base, entradas, sin_acentos=args.sin_acentos)
    if not errores:
        errores = verificar_insercion(rom, entradas, args.sin_acentos)
    traducidas = sum(1 for e in entradas if e.get("es"))
    if errores:
        for err in errores:
            print(f"ERROR: {err}", file=sys.stderr)
        print(f"{len(errores)} de {traducidas} entradas con error. "
              f"No se escribió {RUTA_ROM_MOD}.", file=sys.stderr)
        return 1
    rom = con_checksum(rom)
    RUTA_ROM_MOD.write_bytes(rom)
    print(f"{RUTA_ROM_MOD}: {traducidas} entradas con 'es' insertadas; "
          f"checksum 0x{checksum(rom):04X}; CRC32 {crc32(rom):08X}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
