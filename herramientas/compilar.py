"""Genera `rom_mod.wsc` insertando los `es` de `texto.json` in situ.

Cada traducción se escribe en su mismo `off` y ocupa como máximo los bytes del
original; el sobrante se rellena con espacios (nunca con terminadores). En las regiones
con `ranura` (`menus-v12`) el límite es la ranura (`extraer.capacidad`).

Sin `--sin-acentos` dibuja los glifos de `fuente/acentos.txt` en la fuente (tiles de
`ACENTOS`) y en la del prólogo (`ACENTOS_MAPA`), escribe los gráficos de `graficos/`
(intro y glifos del título) y codifica `áéíóúñÁÉÓÚ¿¡` con ellos; los caracteres sin
glifo (`ü`, `Ü`, `Ñ`, `Í`) se transliteran siempre. Con `--sin-acentos` no se toca
ninguna fuente ni gráfico y se quitan todas las tildes y `¿¡`.

Uso (desde la raíz del proyecto):
    python herramientas/compilar.py [--sin-acentos]
"""

import argparse
import sys
from pathlib import Path

from extraer import (RUTA_TEXTO, capacidad, consola_utf8, crece, escribir_tramo, largo_original,
                     leer_json, leer_tramo, region_de_off)
from rom_base import RomError, cargar_base, crc32
from fuente import escribir_acentos, escribir_acentos_prologo
from graficos import escribir_graficos
from tabla import buscar_fin, codificar, decodificar, relleno, terminador

RUTA_ROM_MOD = Path("rom_mod.wsc")

# --sin-acentos: alternativa sin tocar la fuente.
_SIN_ACENTOS = str.maketrans("áéíóúüñÁÉÍÓÚÜÑ", "aeiouunAEIOUUN", "¿¡")
# Sin glifo en la fuente (no hay tiles libres, SPEC 05): siempre se transliteran.
_SIN_GLIFO = str.maketrans("üÜÑÍ", "uUNI")
# Modos cuya fuente no tiene glifos de acentos: se transliteran siempre.
# `original` (banco 0x33): su fuente no está localizada (SPEC 06).
MODOS_SIN_ACENTOS = {"original"}


def quitar_acentos(texto: str) -> str:
    """Quita tildes, diéresis y la tilde de la ñ; elimina `¿` y `¡`."""
    return texto.translate(_SIN_ACENTOS)


def normalizar(texto: str, sin_acentos: bool, modo: str = "menu") -> str:
    """Texto listo para codificar: sin acentos, o solo sin los caracteres sin glifo.

    En los modos de `MODOS_SIN_ACENTOS` se quitan siempre.
    """
    if sin_acentos or modo in MODOS_SIN_ACENTOS:
        return quitar_acentos(texto)
    return texto.translate(_SIN_GLIFO)


def espacio_disponible(entrada: dict) -> int:
    """Bytes que puede ocupar el `es` (`extraer.capacidad`): los del original (objeto: 7)
    o, en una región con `ranura`, hasta el final de su ranura menos el FF."""
    return capacidad(entrada)


def tramo_a_escribir(entrada: dict, datos: bytes) -> bytes:
    """Bytes que se escriben en `off` para el `es` codificado `datos`.

    Sin `ranura`: `datos` rellenos con espacio hasta el espacio disponible (nunca con
    terminadores). Con `ranura`: `datos` rellenos con espacio hasta el largo del `en`
    (borra el texto previo en campos de ancho fijo) y después el terminador; si `datos`
    supera al `en`, ocupa el relleno FF de la ranura. El resto de la ranura no se toca.
    """
    region = region_de_off(int(entrada["off"], 16))
    modo = region["modo"]
    espacio = relleno(modo)

    def rellenar(n: int) -> bytes:
        return datos + espacio * max(0, (n - len(datos)) // len(espacio))

    if region.get("relleno_fin"):
        # Piezas que el juego une a nombres: el sobrante va con terminadores, no con
        # espacios (evita `con  Estoque`).
        fin = terminador(modo)
        return datos + fin * ((max(0, largo_original(entrada) - len(datos))) // len(fin) + 1)
    if crece(region):
        return rellenar(largo_original(entrada)) + terminador(modo)
    return rellenar(espacio_disponible(entrada))


def codificar_es(entrada: dict, sin_acentos: bool) -> bytes:
    """`es` codificado en el modo de su región, sin relleno. ValueError si hay glifo desconocido."""
    modo = region_de_off(int(entrada["off"], 16))["modo"]
    return codificar(normalizar(entrada["es"], sin_acentos, modo), modo)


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
    """Devuelve (rom nueva, errores). Con algún error la ROM no debe escribirse.

    Sin `sin_acentos`, escribe también los glifos de acentos en la fuente.
    """
    rom = bytearray(base)
    errores = []
    if not sin_acentos:
        try:
            escribir_acentos(rom)
            escribir_acentos_prologo(rom)
            escribir_graficos(rom)
        except (OSError, ValueError) as err:
            errores.append(f"fuente: {err}")
    for e in entradas:
        if not e.get("es"):
            continue
        error = validar_entrada(e, sin_acentos)
        if error:
            errores.append(f"{e['off']}: {error}")
            continue
        off = int(e["off"], 16)
        region = region_de_off(off)
        escribir_tramo(rom, off, tramo_a_escribir(e, codificar_es(e, sin_acentos)), region)
    return bytes(rom), errores


def verificar_insercion(rom: bytes, entradas: list[dict], sin_acentos: bool) -> list[str]:
    """Re-decodifica cada `off` con `es` en la ROM nueva y lo compara con `es` (sin relleno)."""
    errores = []
    for e in entradas:
        if not e.get("es"):
            continue
        off = int(e["off"], 16)
        region = region_de_off(off)
        modo = region["modo"]
        tramo = leer_tramo(rom, off, espacio_disponible(e), region)
        if crece(region):
            # Con ranura (o `hasta`) el juego lee hasta el FF: la cadena acaba en el primer terminador.
            tramo = bytes(rom[off:off + len(tramo) + len(terminador(modo))])
            fin = buscar_fin(tramo, 0, len(tramo), modo)
            if fin < 0:
                errores.append(f"{e['off']}: verificación: sin terminador en la ranura")
                continue
            tramo = tramo[:fin]
        leido = decodificar(tramo, modo).rstrip(" ")
        esperado = normalizar(e["es"], sin_acentos, modo).rstrip(" ")
        if leido != esperado:
            errores.append(f"{e['off']}: verificación: se leyó {leido!r}, se esperaba {esperado!r}")
    return errores


def main(argv: list[str] | None = None) -> int:
    consola_utf8()
    parser = argparse.ArgumentParser(description="Inserta los 'es' de texto.json en rom_mod.wsc.")
    parser.add_argument("--sin-acentos", action="store_true",
                        help="no toca la fuente: quita tildes y ñ, y elimina ¿¡")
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
