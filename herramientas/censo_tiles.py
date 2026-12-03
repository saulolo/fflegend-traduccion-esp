"""Censo de uso de los tiles de la fuente: elige los libres para `ACENTOS` (SPEC 05).

Un tile es **libre** si:
- no aparece en ningún texto de codificación menú (objetos, descripciones, monstruos,
  menús, combate en modo `palabra`), contando el `es` si existe y si no el `en`;
- en diálogo, solo aparece como bytecode: nunca pegado a una racha de 4 o más letras
  (mismo umbral que `es_dudoso`; el bytecode tiene bytes sueltos con forma de letra);
- no está en pantalla en ninguno de los save states dados (mapas BG/FG, mapas de
  `0x2000`-`0x3FFF` en 4bpp como la caja de diálogo, y sprites:
  lo usa el código directamente, p. ej. bordes, cursor, `/` del HP);
- y su byte de diálogo (`tile + 0x20`) no es `FE` ni `FF` (tile <= 0xDD): `FF` es un
  control fijo y `FE` abunda en el bytecode de eventos.
Se excluyen además el espacio (`D9`) y los glifos y ligaduras de `tabla.py`.

Uso (desde la raíz del proyecto):
    python herramientas/censo_tiles.py [state …]

Sin argumentos usa `original/states/*.state*`.
"""

import json
import sys
from collections import Counter
from pathlib import Path

from extraer import consola_utf8, region_de_off
from tabla import ACENTOS, ESPACIO, GLIFOS, LIGADURAS, codificar
from vram import MAPAS_EXTRA_4BPP, StateError, leer_state, registro, tiles_en_pantalla

TILE_FUENTE = 0x100          # la fuente ocupa los tiles 0x100-0x1FF de la VRAM
MAX_TILE_DIALOGO = 0xFD - 0x20   # bytes de diálogo FE/FF reservados
_LETRAS_DIALOGO = {t + 0x20 for t, c in GLIFOS.items() if c.isascii() and c.isalpha()}
RACHA_TEXTO = 4


def _racha(datos: bytes, i: int, paso: int) -> int:
    """Letras seguidas desde `i` en la dirección `paso`."""
    n = 0
    while 0 <= i < len(datos) and datos[i] in _LETRAS_DIALOGO:
        n += 1
        i += paso
    return n


_TILES_ACENTO = set(ACENTOS.values())


def _tiles_palabra(datos: bytes) -> list[int]:
    """Tiles de un texto en modo `palabra` (palabras LE = tile × 2)."""
    palabras = (int.from_bytes(datos[i:i + 2], "little") for i in range(0, len(datos), 2))
    return [w // 2 for w in palabras if w < 0x200 and w % 2 == 0]


def uso_en_texto(entradas: list[dict]) -> tuple[Counter, Counter, Counter]:
    """(menú, diálogo junto a una palabra, resto del diálogo/bytecode) por tile.

    Cuenta el texto que se ve en pantalla: el `es` si lo hay, si no el `en`. Los tiles de
    `ACENTOS` que aparecen en un `es` son los acentos dibujados y no ocupan el tile; en un
    `en` sí lo ocupan (la base usaba ese tile para otra cosa, p. ej. `D4` = `:` de la hora).
    Solo las regiones de la fuente de menú/diálogo; el resto usa otra fuente.
    """
    menu, texto, bytecode = Counter(), Counter(), Counter()
    for e in entradas:
        modo = region_de_off(int(e["off"], 16))["modo"]
        if modo not in ("menu", "dialogo", "palabra"):
            continue    # otra fuente (banco 0x33, prólogo, título)
        cadena, traducida = (e["es"], True) if e.get("es") else (e["en"], False)
        if modo != "dialogo":
            datos = codificar(cadena, modo)
            tiles = _tiles_palabra(datos) if modo == "palabra" else list(datos)
            menu.update(t for t in tiles if not (traducida and t in _TILES_ACENTO))
            continue
        datos = codificar(cadena, "dialogo")
        for i, b in enumerate(datos):
            if b < 0x20 or (traducida and b - 0x20 in _TILES_ACENTO):
                continue
            junto = e["tipo"] == "dialogo" and (_racha(datos, i - 1, -1) >= RACHA_TEXTO
                                                 or _racha(datos, i + 1, 1) >= RACHA_TEXTO)
            (texto if junto else bytecode)[b - 0x20] += 1
    return menu, texto, bytecode


def en_pantalla(rutas: list[Path]) -> dict[str, set[int]]:
    """Tiles de la fuente (0-255) en pantalla por state."""
    resultado = {}
    for ruta in rutas:
        ram = leer_state(ruta)
        fgbg = registro(ruta, "FGBGLoc")
        disp = registro(ruta, "DispControl") or 0
        spr = registro(ruta, "SPRBase") if disp & 0x04 else None
        n_spr = registro(ruta, "SpriteCount") or 0
        ini = registro(ruta, "SpriteStart") or 0
        if fgbg is None:
            raise StateError(f"{ruta}: sin registro FGBGLoc")
        modo = registro(ruta, "VideoMode") or 0
        extra = MAPAS_EXTRA_4BPP if modo & 0x40 else ()
        tiles = tiles_en_pantalla(ram, fgbg, spr, n_spr, ini, extra)
        resultado[ruta.name] = {t - TILE_FUENTE for t in tiles
                                if TILE_FUENTE <= t < TILE_FUENTE + 0x100}
    return resultado


def libres(menu: Counter, texto: Counter, pantalla: dict[str, set[int]]) -> list[int]:
    ocupados = set(GLIFOS) | set(LIGADURAS) | {ESPACIO["menu"]}
    vistos = set().union(*pantalla.values()) if pantalla else set()
    return [t for t in range(MAX_TILE_DIALOGO + 1)
            if t not in ocupados and not menu[t] and not texto[t] and t not in vistos]


def main(argv: list[str] | None = None) -> int:
    consola_utf8()
    args = sys.argv[1:] if argv is None else argv
    rutas = [Path(a) for a in args] or sorted(Path("original/states").glob("*.state*"))
    rutas = [r for r in rutas if r.suffix != ".png"]
    entradas = json.loads(Path("texto.json").read_text(encoding="utf-8"))
    menu, texto, bytecode = uso_en_texto(entradas)
    try:
        pantalla = en_pantalla(rutas)
    except (OSError, StateError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    print(f"states: {', '.join(pantalla) or '(ninguno)'}")
    for nombre, tiles in pantalla.items():
        print(f"  {nombre}: {len(tiles)} tiles de la fuente en pantalla")
    candidatos = libres(menu, texto, pantalla)
    print(f"\nlibres ({len(candidatos)}):")
    print("  tile  usos como bytecode")
    for t in candidatos:
        print(f"  {t:02X}    {bytecode[t]}")
    if ACENTOS:
        print("\nACENTOS:")
        for c, t in ACENTOS.items():
            estado = "ok" if t in candidatos else "NO LIBRE"
            print(f"  {c}  {t:02X}  {estado}")
        malos = [c for c, t in ACENTOS.items() if t not in candidatos]
        if malos:
            print(f"\nerror: tiles de ACENTOS no libres: {' '.join(malos)}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
