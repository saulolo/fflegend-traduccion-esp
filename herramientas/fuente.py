"""Fuente de diálogo y menús: escribe los glifos de `fuente/acentos.txt` en la ROM.

La fuente está sin comprimir en `0x390080` (banco `0x39`, dir `0x0080`): 256 tiles de
8×8 en 4bpp packed (32 B; 2 píxeles por byte, nibble alto = izquierda). Tile `n` =
byte de menú `n`. Colores: `2` tinta, `1` sombra, `9`/`A`/`B` fondo (textura de la
ventana pintada en cada tile).

Cada glifo nuevo conserva la textura de fondo del tile que reemplaza; donde el tile
viejo tenía tinta o sombra se usa el fondo del espacio (`D9`) en esa posición. La
sombra se calcula como en la fuente original: píxel sin tinta con tinta a su izquierda
o encima.
"""

from pathlib import Path

from direcciones import banco_a_offset
from tabla import ACENTOS, ACENTOS_MAPA, ESPACIO

FUENTE = banco_a_offset(0x39, 0x0080)
BYTES_TILE = 32
N_TILES = 256
# Fuente del prólogo (SPEC 06): 88 tiles 4bpp packed sin comprimir justo antes de su
# mapa (`0x28D330`). Mismas letras que la de menú; fondo `0`, tinta `2`, sombra `1`.
FUENTE_PROLOGO = banco_a_offset(0x28, 0xC830)
N_TILES_PROLOGO = 88
TINTA, SOMBRA = 2, 1
RUTA_ACENTOS = Path("fuente/acentos.txt")


def off_tile(tile: int) -> int:
    if not 0 <= tile < N_TILES:
        raise ValueError(f"tile fuera de la fuente: 0x{tile:X}")
    return FUENTE + tile * BYTES_TILE


def desempaquetar(datos: bytes) -> list[list[int]]:
    """32 B en 4bpp packed -> 8 filas de 8 colores."""
    return [[(datos[y * 4 + x // 2] >> (0 if x % 2 else 4)) & 0xF for x in range(8)]
            for y in range(8)]


def empaquetar(pixeles: list[list[int]]) -> bytes:
    """8 filas de 8 colores -> 32 B en 4bpp packed."""
    return bytes((fila[x] << 4) | fila[x + 1] for fila in pixeles for x in range(0, 8, 2))


def leer_glifos(ruta: Path = RUTA_ACENTOS) -> dict[str, list[str]]:
    """{glifo: 8 filas de 8 caracteres '#'/'.'}. ValueError con la línea si el formato falla."""
    glifos: dict[str, list[str]] = {}
    actual = None
    for n, linea in enumerate(Path(ruta).read_text(encoding="utf-8").splitlines(), 1):
        linea = linea.rstrip()
        if not linea or linea.startswith(";"):
            continue
        if len(linea) == 1:
            if linea in glifos:
                raise ValueError(f"{ruta}:{n}: glifo {linea!r} repetido")
            actual = linea
            glifos[actual] = []
            continue
        if actual is None:
            raise ValueError(f"{ruta}:{n}: fila sin glifo")
        if len(linea) != 8 or set(linea) - {"#", "."}:
            raise ValueError(f"{ruta}:{n}: fila de {actual!r} no es de 8 '#'/'.': {linea!r}")
        if len(glifos[actual]) == 8:
            raise ValueError(f"{ruta}:{n}: {actual!r} tiene más de 8 filas")
        glifos[actual].append(linea)
    for glifo, filas in glifos.items():
        if len(filas) != 8:
            raise ValueError(f"{ruta}: {glifo!r} tiene {len(filas)} filas, se esperaban 8")
    return glifos


def con_sombra(filas: list[str]) -> list[list[int | None]]:
    """Filas '#'/'.' -> TINTA, SOMBRA o None (fondo) por píxel."""
    tinta = {(x, y) for y in range(8) for x in range(8) if filas[y][x] == "#"}
    salida = []
    for y in range(8):
        fila = []
        for x in range(8):
            if (x, y) in tinta:
                fila.append(TINTA)
            elif (x - 1, y) in tinta or (x, y - 1) in tinta:
                fila.append(SOMBRA)
            else:
                fila.append(None)
        salida.append(fila)
    return salida


def dibujar_tile(original: bytes, fondo: bytes, filas: list[str]) -> bytes:
    """Tile nuevo: el glifo de `filas` sobre la textura de `original` (o de `fondo`
    donde `original` tenía tinta o sombra)."""
    viejo, liso = desempaquetar(original), desempaquetar(fondo)
    glifo = con_sombra(filas)
    pixeles = []
    for y in range(8):
        fila = []
        for x in range(8):
            if glifo[y][x] is not None:
                fila.append(glifo[y][x])
            elif viejo[y][x] in (TINTA, SOMBRA):
                fila.append(liso[y][x])
            else:
                fila.append(viejo[y][x])
        pixeles.append(fila)
    return empaquetar(pixeles)


def _comprobar_glifos(glifos: dict[str, list[str]]) -> None:
    faltan = sorted(set(ACENTOS) - set(glifos))
    sobran = sorted(set(glifos) - set(ACENTOS))
    if faltan or sobran:
        raise ValueError(f"{RUTA_ACENTOS}: faltan {''.join(faltan) or '-'}, "
                         f"sobran {''.join(sobran) or '-'} (respecto de ACENTOS)")


def escribir_acentos_prologo(rom: bytearray, glifos: dict[str, list[str]] | None = None
                             ) -> list[int]:
    """Escribe cada glifo de `ACENTOS_MAPA` en la fuente del prólogo (fondo `0`).

    Mismos dibujos que `escribir_acentos`. ValueError si un tile destino no está vacío
    (la fuente cambió) o falta algún dibujo. Devuelve los tiles escritos.
    """
    glifos = leer_glifos() if glifos is None else glifos
    _comprobar_glifos(glifos)
    vacio = bytes(BYTES_TILE)
    escritos = []
    for glifo, tile in ACENTOS_MAPA.items():
        if not 0 <= tile < N_TILES_PROLOGO:
            raise ValueError(f"tile fuera de la fuente del prólogo: 0x{tile:X}")
        off = FUENTE_PROLOGO + tile * BYTES_TILE
        if bytes(rom[off:off + BYTES_TILE]) != vacio:
            raise ValueError(f"tile 0x{tile:02X} de la fuente del prólogo no está vacío")
        rom[off:off + BYTES_TILE] = dibujar_tile(vacio, vacio, glifos[glifo])
        escritos.append(tile)
    return escritos


def escribir_acentos(rom: bytearray, glifos: dict[str, list[str]] | None = None) -> list[int]:
    """Escribe cada glifo de `ACENTOS` en su tile. Devuelve los tiles escritos.

    ValueError si falta el dibujo de algún glifo de `ACENTOS` o sobra alguno.
    """
    glifos = leer_glifos() if glifos is None else glifos
    _comprobar_glifos(glifos)
    espacio = off_tile(ESPACIO["menu"])
    fondo = bytes(rom[espacio:espacio + BYTES_TILE])
    escritos = []
    for glifo, tile in ACENTOS.items():
        off = off_tile(tile)
        rom[off:off + BYTES_TILE] = dibujar_tile(bytes(rom[off:off + BYTES_TILE]), fondo,
                                                 glifos[glifo])
        escritos.append(tile)
    return escritos
