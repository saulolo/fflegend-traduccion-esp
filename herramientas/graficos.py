"""Gráficos redibujados en español: `graficos/*.txt` -> tiles 4bpp en la ROM.

Cada archivo tiene una cabecera `clave: valor` y el dibujo en `#` (tinta) / `.` (fondo):

    ; comentario
    offset: 0x27CE20      primer tile en la ROM (offset de archivo)
    ancho: 192            píxeles (múltiplo de `celda`)
    alto: 16              píxeles (múltiplo de `celda`)
    celda: 16             16: celdas de 2×2 tiles (orden TL, TR, BL, BR); 8: tiles sueltos
    color: 1              índice de paleta de la tinta (el fondo es 0)
    sombra: 1             opcional: índice de la sombra (píxel sin tinta con tinta a
                          su izquierda o encima, como `fuente.con_sombra`)
    ########....          `alto` filas de `ancho` caracteres

Los tiles van en orden de celda de izquierda a derecha y de arriba abajo, como los
lee el mapa de cada frase de la intro (`00 01 04 05…` / `02 03 06 07…`). Formato 4bpp
packed (como `fuente.py`). Solo se escriben sin `--sin-acentos` (como la fuente).

Uso: lo llama `compilar.py`.
"""

from pathlib import Path

from fuente import empaquetar

RUTA_GRAFICOS = Path("graficos")
_CLAVES = ("offset", "ancho", "alto", "celda", "color")
_OPCIONALES = ("sombra",)


def leer_grafico(ruta: Path) -> dict:
    """{offset, ancho, alto, celda, color, filas}. ValueError con la línea si falla."""
    cab: dict[str, int] = {}
    filas: list[str] = []
    for n, linea in enumerate(Path(ruta).read_text(encoding="utf-8").splitlines(), 1):
        linea = linea.rstrip()
        if not linea or linea.startswith(";"):
            continue
        if ":" in linea:
            clave, valor = (p.strip() for p in linea.split(":", 1))
            if clave not in _CLAVES + _OPCIONALES:
                raise ValueError(f"{ruta}:{n}: clave desconocida {clave!r}")
            try:
                cab[clave] = int(valor, 0)
            except ValueError:
                raise ValueError(f"{ruta}:{n}: valor no numérico {valor!r}") from None
            continue
        if set(linea) - {"#", "."}:
            raise ValueError(f"{ruta}:{n}: fila con caracteres distintos de '#'/'.'")
        filas.append(linea)
    faltan = [c for c in _CLAVES if c not in cab]
    if faltan:
        raise ValueError(f"{ruta}: faltan claves {', '.join(faltan)}")
    ancho, alto, celda = cab["ancho"], cab["alto"], cab["celda"]
    if celda not in (8, 16) or ancho % celda or alto % celda:
        raise ValueError(f"{ruta}: ancho/alto deben ser múltiplos de la celda (8 o 16)")
    if not all(1 <= cab[c] <= 15 for c in ("color", "sombra") if c in cab):
        raise ValueError(f"{ruta}: color o sombra fuera de 1-15")
    if len(filas) != alto or any(len(f) != ancho for f in filas):
        raise ValueError(f"{ruta}: se esperaban {alto} filas de {ancho} píxeles")
    return {**cab, "filas": filas}


def a_tiles(grafico: dict) -> bytes:
    """Bytes de los tiles del gráfico, en orden de celda."""
    filas, color, celda = grafico["filas"], grafico["color"], grafico["celda"]
    sombra = grafico.get("sombra", 0)

    def pixel(x: int, y: int) -> int:
        if filas[y][x] == "#":
            return color
        if sombra and ((x and filas[y][x - 1] == "#") or (y and filas[y - 1][x] == "#")):
            return sombra
        return 0

    lado = celda // 8
    salida = bytearray()
    for cy in range(0, grafico["alto"], celda):
        for cx in range(0, grafico["ancho"], celda):
            for ty in range(lado):
                for tx in range(lado):
                    x0, y0 = cx + tx * 8, cy + ty * 8
                    pixeles = [[pixel(x0 + x, y0 + y) for x in range(8)] for y in range(8)]
                    salida += empaquetar(pixeles)
    return bytes(salida)


def escribir_graficos(rom: bytearray, carpeta: Path = RUTA_GRAFICOS) -> list[Path]:
    """Escribe cada `carpeta/*.txt` en su `offset`. Devuelve los archivos escritos."""
    escritos = []
    for ruta in sorted(Path(carpeta).glob("*.txt")):
        grafico = leer_grafico(ruta)
        datos = a_tiles(grafico)
        off = grafico["offset"]
        if off + len(datos) > len(rom):
            raise ValueError(f"{ruta}: se sale de la ROM")
        rom[off:off + len(datos)] = datos
        escritos.append(ruta)
    return escritos
