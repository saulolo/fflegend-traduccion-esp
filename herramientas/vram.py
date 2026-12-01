"""Volcado de la RAM interna (tiles y mapas) desde un save state de RetroArch.

Core: Beetle Cygne (`mednafen_wswan`). La WonderSwan Color tiene 64 KB de RAM interna
compartida entre trabajo, mapas y tiles:

- `0x2000`-`0x3FFF`: tiles 2bpp (512 tiles de 16 B, modo mono/color 4 colores).
- `0x4000`-`0xBFFF`: tiles 4bpp (1024 tiles de 32 B, modo color 16 colores).
- `0xFE00`-`0xFFFF`: paletas (modo color).

Formato de tile (puerto `0x60`, entrada `VideoMode` del state: bit 7 color, bit 6
4bpp, bit 5 packed). Makai Toushi SaGa usa `0xE0`: color, 4bpp, packed.
- 2bpp planar: 2 bytes por fila (plano 0, plano 1)          -> 16 B por tile.
- 4bpp planar: 4 bytes por fila (planos 0-3, bit 7 = izq.)  -> 32 B por tile.
- 4bpp packed: 4 bytes por fila, 2 píxeles por byte (nibble alto = izq.) -> 32 B.

Capas del save state que se deshacen (en este orden):
1. RZIP de RetroArch (`#RZIPv` + bloques zlib), si `savestate_file_compression` está activo.
2. Contenedor `RASTATE` de RetroArch (bloque `MEM `), si existe.
3. Estado Mednafen: se busca la entrada `RAM` de la sección `MEMR` (Beetle Cygne
   v0.9.35.1; `wsRAM` en otras versiones): nombre con 1 byte de largo + nombre + tamaño
   LE de 4 bytes = 0x10000. Si no aparece, se cae a una búsqueda por firma: bytes
   conocidos en una posición conocida de la RAM (por defecto los tiles `A`-`Z` de la
   fuente, que el juego carga en `0x6140`; ver `--firma` y `--off-firma`).

Uso (desde la raíz del proyecto):
    python herramientas/vram.py <state> [--salida volcados/NOMBRE]

Escribe en la carpeta de salida (por defecto `volcados/<nombre del state>/`):
- `ram.bin`: los 64 KB de RAM interna.
- `tiles_2bpp.png`: 512 tiles desde `0x2000`.
- `tiles_4bpp.png`: 1024 tiles desde `0x4000` (packed o planar según `VideoMode`).
PNG en escala de grises (color 0 = blanco), 16 tiles por fila, ×2, rejilla de 1 px.
El tile de la fila `f` y columna `c` es el índice `f * 16 + c` desde el inicio del PNG.
"""

import argparse
import struct
import sys
import zlib
from pathlib import Path

TAM_RAM = 0x10000
TILES_2BPP = 0x2000
TILES_4BPP = 0x4000
OFF_FIRMA = 0x6000 + 0x0A * 32   # tile `A` de la fuente en RAM (fuente en tile 0x100)
N_2BPP = 512
N_4BPP = 1024
BYTES_TILE = {2: 16, 4: 32}
POR_FILA = 16
ESCALA = 2
REJILLA = 128           # gris de la rejilla entre tiles

_RZIP = b"#RZIPv"
_RASTATE = b"RASTATE"
_ENTRADAS_RAM = (b"\x03RAM", b"\x05wsRAM")
_ENTRADA_MODO = b"\x09VideoMode"
MODO_PACKED = 0x20


class StateError(Exception):
    """Save state ilegible o sin RAM interna reconocible."""


# --- save state ---------------------------------------------------------------

def _des_rzip(datos: bytes) -> bytes:
    """RZIP de RetroArch: cabecera de 20 B (`#RZIPv` + versión + `#` + tamaño de bloque
    u32 + tamaño total u64) y bloques `[u32 tamaño comprimido][zlib]`."""
    if len(datos) < 20:
        raise StateError("RZIP truncado (cabecera)")
    total = struct.unpack_from("<Q", datos, 12)[0]
    salida = bytearray()
    pos = 20
    while pos < len(datos):
        if pos + 4 > len(datos):
            raise StateError(f"RZIP truncado en 0x{pos:X}")
        tam = struct.unpack_from("<I", datos, pos)[0]
        pos += 4
        try:
            salida += zlib.decompress(datos[pos:pos + tam])
        except zlib.error as e:
            raise StateError(f"RZIP: bloque en 0x{pos:X} no descomprime ({e})") from e
        pos += tam
    if len(salida) != total:
        raise StateError(f"RZIP: {len(salida)} B descomprimidos, se esperaban {total}")
    return bytes(salida)


def _des_rastate(datos: bytes) -> bytes:
    """Contenedor RASTATE: `RASTATE` + versión (1 B), luego bloques
    `[id 4 B][tamaño u32][datos, alineados a 8]`. Devuelve el bloque `MEM `."""
    pos = 8
    while pos + 8 <= len(datos):
        ident = datos[pos:pos + 4]
        tam = struct.unpack_from("<I", datos, pos + 4)[0]
        pos += 8
        if ident == b"MEM ":
            return datos[pos:pos + tam]
        if ident == b"END ":
            break
        pos += (tam + 7) & ~7
    raise StateError("RASTATE sin bloque 'MEM '")


def _estado_mednafen(ruta: Path) -> bytes:
    """Bytes del estado Mednafen, sin RZIP ni contenedor RASTATE."""
    datos = Path(ruta).read_bytes()
    if datos.startswith(_RZIP):
        datos = _des_rzip(datos)
    if datos.startswith(_RASTATE):
        datos = _des_rastate(datos)
    return datos


def registro(ruta: Path, nombre: str) -> int | None:
    """Valor de una entrada de 1 B del estado de vídeo (`VideoMode`, `FGBGLoc`…)."""
    datos = _estado_mednafen(ruta)
    entrada = bytes([len(nombre)]) + nombre.encode("ascii")
    i = datos.find(entrada)
    if i == -1:
        return None
    p = i + len(entrada)
    if p + 5 > len(datos) or struct.unpack_from("<I", datos, p)[0] != 1:
        return None
    return datos[p + 4]


def modo_video(ruta: Path) -> int | None:
    """Valor del puerto `0x60` (entrada `VideoMode`, 1 B) o None si no aparece."""
    return registro(ruta, "VideoMode")


# En modo color 4bpp los tiles empiezan en 0x4000: 0x2000-0x3FFF solo guarda mapas.
# Makai Toushi SaGa dibuja la caja de diálogo con un mapa en 0x2000 al que cambia a
# mitad de pantalla (interrupción de línea), así que `FGBGLoc` no lo muestra.
MAPAS_EXTRA_4BPP = (0x2000, 0x2800, 0x3000, 0x3800)


def tiles_en_pantalla(ram: bytes, fgbgloc: int, spr_base: int | None = None,
                      n_sprites: int = 0, inicio_sprites: int = 0,
                      mapas_extra: tuple[int, ...] = ()) -> set[int]:
    """Índices de tile (0-1023) usados por los mapas BG y FG (32×32 completos), los
    `mapas_extra` y los sprites activos. Mapa en `(FGBGLoc & 0x0F) * 0x800` (BG) y
    `(FGBGLoc >> 4) * 0x800` (FG); entrada de 16 bits: bits 0-8 tile, bit 13 banco
    (+512 en modo color).
    """
    usados = set()
    bases = {(fgbgloc & 0x0F) * 0x800, (fgbgloc >> 4) * 0x800, *mapas_extra}
    for base_mapa in sorted(bases):
        for k in range(32 * 32):
            e = ram[base_mapa + 2 * k] | ram[base_mapa + 2 * k + 1] << 8
            usados.add((e & 0x1FF) | (0x200 if e & 0x2000 else 0))
    if spr_base is not None:
        tabla = spr_base * 0x200
        for k in range(inicio_sprites, inicio_sprites + n_sprites):
            e = ram[tabla + 4 * k] | ram[tabla + 4 * k + 1] << 8
            usados.add(e & 0x1FF)
    return usados


def leer_state(ruta: Path, firma: bytes = b"", off_firma: int = OFF_FIRMA) -> bytes:
    """RAM interna de 64 KB desde un save state de RetroArch (Beetle Cygne).

    `firma`/`off_firma`: bytes que están en `off_firma` de la RAM (p. ej. los tiles
    `A`-`Z`), para la búsqueda alternativa cuando no se encuentra la entrada
    `RAM`/`wsRAM`. La RAM empieza `off_firma` bytes antes de cada aparición de la firma.
    """
    datos = _estado_mednafen(ruta)

    for entrada in _ENTRADAS_RAM:
        i = datos.find(entrada)
        while i != -1:
            p = i + len(entrada)
            if p + 4 <= len(datos):
                tam = struct.unpack_from("<I", datos, p)[0]
                if tam == TAM_RAM and p + 4 + tam <= len(datos):
                    return datos[p + 4:p + 4 + tam]
            i = datos.find(entrada, i + 1)

    if firma:
        j = datos.find(firma)
        while j != -1:
            inicio = j - off_firma
            if inicio >= 0 and inicio + TAM_RAM <= len(datos):
                return datos[inicio:inicio + TAM_RAM]
            j = datos.find(firma, j + 1)
    raise StateError(
        f"{ruta}: no se encuentra la RAM interna (entrada 'RAM'/'wsRAM' de 64 KB)"
        + ("" if firma else "; pruebe con --firma")
    )


# --- tiles --------------------------------------------------------------------

def tile_a_pixeles(datos: bytes, bpp: int, packed: bool = False) -> list[list[int]]:
    """Un tile -> 8 filas de 8 índices de color."""
    if packed:
        if bpp != 4:
            raise ValueError("packed solo existe en 4bpp")
        return [[(datos[y * 4 + x // 2] >> (0 if x % 2 else 4)) & 0xF for x in range(8)]
                for y in range(8)]
    planos = bpp
    filas = []
    for y in range(8):
        fila_bytes = datos[y * planos:(y + 1) * planos]
        fila = []
        for x in range(8):
            bit = 7 - x
            fila.append(sum(((fila_bytes[p] >> bit) & 1) << p for p in range(planos)))
        filas.append(fila)
    return filas


def _png(ancho: int, alto: int, filas: list[bytes]) -> bytes:
    """PNG en escala de grises de 8 bits (sin filtro) escrito con zlib."""
    def trozo(tipo: bytes, cuerpo: bytes) -> bytes:
        return (struct.pack(">I", len(cuerpo)) + tipo + cuerpo
                + struct.pack(">I", zlib.crc32(tipo + cuerpo) & 0xFFFFFFFF))

    crudo = b"".join(b"\x00" + f for f in filas)
    return (b"\x89PNG\r\n\x1a\n"
            + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, 0, 0, 0, 0))
            + trozo(b"IDAT", zlib.compress(crudo, 9))
            + trozo(b"IEND", b""))


def tiles_a_png(ram: bytes, desde: int, n: int, ruta: Path, bpp: int,
                packed: bool = False) -> None:
    """Vuelca `n` tiles de `bpp` bits (planar o packed) desde `ram[desde]` a un PNG."""
    if bpp not in BYTES_TILE:
        raise ValueError(f"bpp no soportado: {bpp} (use 2 o 4)")
    tam = BYTES_TILE[bpp]
    if desde + n * tam > len(ram):
        raise ValueError(f"los tiles se salen de la RAM: 0x{desde:X} + {n} × {tam}")
    maximo = (1 << bpp) - 1
    celda = 8 * ESCALA + 1                    # tile escalado + 1 px de rejilla
    cols = POR_FILA
    filas_t = (n + cols - 1) // cols
    ancho, alto = cols * celda + 1, filas_t * celda + 1
    lienzo = [bytearray([REJILLA]) * ancho for _ in range(alto)]
    for k in range(n):
        px = tile_a_pixeles(ram[desde + k * tam:desde + (k + 1) * tam], bpp, packed)
        ox = (k % cols) * celda + 1
        oy = (k // cols) * celda + 1
        for y in range(8):
            for x in range(8):
                gris = 255 - px[y][x] * 255 // maximo   # color 0 = blanco
                for dy in range(ESCALA):
                    fila = lienzo[oy + y * ESCALA + dy]
                    for dx in range(ESCALA):
                        fila[ox + x * ESCALA + dx] = gris
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    Path(ruta).write_bytes(_png(ancho, alto, [bytes(f) for f in lienzo]))


def buscar_en_rom(base: bytes, tiles: bytes) -> list[int]:
    """Offsets de la ROM donde aparecen `tiles` tal cual."""
    if not tiles:
        return []
    offsets = []
    i = base.find(tiles)
    while i != -1:
        offsets.append(i)
        i = base.find(tiles, i + 1)
    return offsets


# --- CLI ----------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Vuelca tiles de un save state de RetroArch.")
    ap.add_argument("state", type=Path, help="save state de Beetle Cygne (.state, .state1…)")
    ap.add_argument("--salida", type=Path, help="carpeta de salida (por defecto volcados/<state>)")
    ap.add_argument("--firma", help="hex conocido de la RAM (búsqueda alternativa)")
    ap.add_argument("--off-firma", type=lambda x: int(x, 0), default=OFF_FIRMA,
                    help=f"posición de la firma en la RAM (por defecto 0x{OFF_FIRMA:04X}, tile A)")
    args = ap.parse_args(argv)

    firma = bytes.fromhex(args.firma) if args.firma else b""
    try:
        ram = leer_state(args.state, firma, args.off_firma)
    except (OSError, StateError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    salida = args.salida or Path("volcados") / args.state.name.replace(".", "_")
    salida.mkdir(parents=True, exist_ok=True)
    (salida / "ram.bin").write_bytes(ram)
    tiles_a_png(ram, TILES_2BPP, N_2BPP, salida / "tiles_2bpp.png", 2)
    modo = modo_video(args.state)
    packed = modo is not None and bool(modo & MODO_PACKED)
    tiles_a_png(ram, TILES_4BPP, N_4BPP, salida / "tiles_4bpp.png", 4, packed)
    print(f"{salida / 'ram.bin'}  (64 KB)")
    print(f"{salida / 'tiles_2bpp.png'}  ({N_2BPP} tiles desde 0x{TILES_2BPP:04X})")
    print(f"{salida / 'tiles_4bpp.png'}  ({N_4BPP} tiles desde 0x{TILES_4BPP:04X}, "
          f"{'packed' if packed else 'planar'}; VideoMode = "
          f"{'?' if modo is None else f'0x{modo:02X}'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
