"""Censo del bytecode que rodea el texto de los diálogos (SPEC 08).

Para cada cadena `00`-terminada de las regiones de diálogo (`dialogos-1`,
`dialogos-2`) separa el prefijo y el sufijo que quedan antes del primer y después
del último **texto real** (palabras, no letras sueltas), los agrupa por patrón y
puntúa longitudes de comando para los bytes de control. No depende de
`recortar_dialogo`: sirve para fijar `COMANDOS_DIALOGO` y revisar el recorte.

Texto real (heurística del censo, no del extractor):
- inicio: primera palabra (`{NOMBRE:xx}`, mayúscula + 2 minúsculas, `I'`/`I `/`A `,
  o 3 minúsculas seguidas), con los `¿`/`¡` que la preceden;
- fin: última palabra, con la puntuación y los `‥` (`46`) que la siguen.

Uso (desde la raíz del proyecto):
    python herramientas/censo_bytecode.py [--desde 0x… --hasta 0x…] [--detalle] [--top N]
"""

import argparse
import re
import sys
from collections import Counter, defaultdict

from extraer import REGIONES, consola_utf8, fmt_off
from rom_base import RomError, cargar_base
from tabla import (ACENTOS, CONTROL_BR, CONTROL_CAJA, CONTROL_NOMBRE, DESPLAZAMIENTO,
                   ESPACIO, GLIFOS, decodificar)

_DESP = DESPLAZAMIENTO["dialogo"]
_ESPACIO = ESPACIO["dialogo"]
_ELIPSIS = 0x46            # `‥` del diálogo (sin glifo confirmado)
_RELLENO = 0xFF            # relleno entre cadenas de `dialogos-2`
_SIGNOS_INICIALES = {ACENTOS["¿"] + _DESP, ACENTOS["¡"] + _DESP}
_LETRAS_SUELTAS = {_DESP + t for t, c in GLIFOS.items() if c in "AIa"}

LARGOS = (1, 2, 3, 4)
UMBRAL_PROPUESTA = 0.95    # mayor largo con aciertos >= 95 % de la mejor


def _clase(b: int) -> str:
    """Una letra por byte: U mayúscula, l minúscula, d cifra, ' apóstrofo, p otra
    puntuación, s espacio, B `{BR}`, x el resto (control, ligadura, kana)."""
    if b == _ESPACIO:
        return "s"
    if b == CONTROL_BR:
        return "B"
    tile = b - _DESP
    c = GLIFOS.get(tile)
    if c is None:
        for glifo, t in ACENTOS.items():
            if t == tile:
                c = glifo
        if c is None:
            return "x"
    if c.isalpha():
        return "U" if c.isupper() else "l"
    if c.isdigit():
        return "d"
    return "'" if c == "'" else "p"


def clases(datos: bytes) -> str:
    """Cadena de clases, un carácter por byte; `19 xx` = NN y `13 0E` = EE."""
    salida = []
    i = 0
    while i < len(datos):
        b = datos[i]
        if b == CONTROL_NOMBRE and i + 1 < len(datos):
            salida.append("NN")
            i += 2
            continue
        if b == CONTROL_CAJA and i + 1 < len(datos) and datos[i + 1] == 0x0E:
            salida.append("EE")
            i += 2
            continue
        salida.append(_clase(b))
        i += 1
    return "".join(salida)


_PALABRA = re.compile(r"NN|U'?l{2,}|U'l|l{3,}|U(?=s[lU])")


def texto_real(datos: bytes) -> tuple[int, int] | None:
    """(inicio, fin) del texto real en `datos`, o None si no hay palabras."""
    cl = clases(datos)
    palabras = []
    for m in _PALABRA.finditer(cl):
        ini = m.start()
        # Palabra de una letra (`U(?=s…)`): solo `A`/`I`.
        if m.group() == "U" and datos[ini] not in _LETRAS_SUELTAS:
            continue
        palabras.append((ini, m.end()))
    if not palabras:
        return None
    ini = palabras[0][0]
    while ini > 0 and datos[ini - 1] in _SIGNOS_INICIALES:
        ini -= 1
    fin = palabras[-1][1]
    while fin < len(datos) and (cl[fin] in "p'" or datos[fin] == _ELIPSIS):
        fin += 1
    return ini, fin


def cadenas(base: bytes, desde: int | None = None, hasta: int | None = None):
    """(off, datos) de cada cadena de las regiones de diálogo, sin el terminador."""
    for region in REGIONES:
        if region["modo"] != "dialogo":
            continue
        off = region["inicio"]
        while off < region["fin"]:
            fin = base.find(b"\x00", off, region["fin"])
            if fin < 0:
                break
            if fin > off and (desde is None or off >= desde) and (hasta is None or off < hasta):
                yield off, base[off:fin]
            off = fin + 1


def sin_relleno(prefijo: bytes) -> bytes:
    return prefijo.lstrip(bytes([_RELLENO]))


def hexa(datos: bytes) -> str:
    return datos.hex(" ") if datos else "-"


def inicios_de_comando(zona: bytes, largos: dict[int, int]) -> list[int]:
    """Posiciones de los bytes < 0x20 (salvo `0D`) que abren un comando al leer la
    zona de izquierda a derecha con los `largos` supuestos (1 si no hay)."""
    posiciones = []
    p = 0
    while p < len(zona):
        b = zona[p]
        if b < 0x20 and b != CONTROL_BR:
            posiciones.append(p)
            p += largos.get(b, 1)
        else:
            p += 1
    return posiciones


def puntuar_largos(zonas: list[bytes], largos: dict[int, int] | None = None
                   ) -> dict[int, dict[int, tuple[int, int]]]:
    """Por byte de control: {largo: (aciertos, total)}, solo en los inicios de comando
    que da `inicios_de_comando` con `largos` (los argumentos no cuentan).

    Acierto: tras `largo` bytes viene otro byte < 0x20 o el final de la zona.
    """
    largos = largos or {}
    puntos: dict[int, dict[int, list[int]]] = defaultdict(lambda: {n: [0, 0] for n in LARGOS})
    for zona in zonas:
        for p in inicios_de_comando(zona, largos):
            for n in LARGOS:
                q = p + n
                if q > len(zona):
                    continue
                cuenta = puntos[zona[p]][n]
                cuenta[1] += 1
                if q == len(zona) or zona[q] < 0x20:
                    cuenta[0] += 1
    return {b: {n: tuple(v) for n, v in d.items()} for b, d in puntos.items()}


def proponer(puntos: dict[int, tuple[int, int]]) -> int:
    """Mayor largo cuya proporción de aciertos llega al 95 % de la mejor."""
    tasas = {n: (a / t if t else 0.0) for n, (a, t) in puntos.items()}
    mejor = max(tasas.values())
    return max(n for n, r in tasas.items() if r >= UMBRAL_PROPUESTA * mejor)


def estimar_largos(zonas: list[bytes], vueltas: int = 5):
    """Itera puntuar → proponer → releer las zonas hasta que los largos no cambian."""
    largos: dict[int, int] = {}
    for _ in range(vueltas):
        puntos = puntuar_largos(zonas, largos)
        nuevos = {b: proponer(d) for b, d in puntos.items()}
        if nuevos == largos:
            break
        largos = nuevos
    return puntos, largos


def main() -> int:
    consola_utf8()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--desde", type=lambda s: int(s, 16))
    ap.add_argument("--hasta", type=lambda s: int(s, 16))
    ap.add_argument("--detalle", action="store_true", help="una línea por cadena")
    ap.add_argument("--top", type=int, default=25, help="patrones por tabla (25)")
    args = ap.parse_args()
    try:
        base = cargar_base()
    except RomError as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1

    prefijos: Counter = Counter()
    sufijos: Counter = Counter()
    ejemplo: dict[tuple[str, str], str] = {}
    zonas = []
    sin_texto = 0
    filas = []
    for off, datos in cadenas(base, args.desde, args.hasta):
        tramo = texto_real(datos)
        if tramo is None:
            sin_texto += 1
            zonas.append(sin_relleno(datos))
            filas.append((off, sin_relleno(datos), None, b""))
            continue
        ini, fin = tramo
        pre, suf = sin_relleno(datos[:ini]), datos[fin:]
        zonas += [z for z in (pre, suf) if z]
        # Patrón: los 4 bytes pegados al texto (cola del prefijo, cabeza del sufijo).
        clave_p, clave_s = hexa(pre[-4:]), hexa(suf[:4])
        prefijos[clave_p] += 1
        sufijos[clave_s] += 1
        ejemplo.setdefault(("p", clave_p), fmt_off(off))
        ejemplo.setdefault(("s", clave_s), fmt_off(off))
        filas.append((off, pre, datos[ini:fin], suf))

    total = len(filas)
    print("# Censo de bytecode de diálogo (base JP + v1.2)")
    rango = (f"{fmt_off(args.desde) if args.desde is not None else 'inicio'}-"
             f"{fmt_off(args.hasta) if args.hasta is not None else 'fin'}")
    print(f"\nCadenas: {total} en {rango}; sin texto real: {sin_texto}")

    for titulo, cont, tipo in (("Prefijos (últimos 4 bytes antes del texto)", prefijos, "p"),
                               ("Sufijos (primeros 4 bytes tras el texto)", sufijos, "s")):
        print(f"\n## {titulo}\n")
        print(f"{'n':>4}  {'patrón':<12}  {'como texto':<14}  ejemplo")
        for clave, n in cont.most_common(args.top):
            datos = bytes.fromhex(clave.replace(" ", "")) if clave != "-" else b""
            print(f"{n:>4}  {clave:<12}  {decodificar(datos, 'dialogo'):<14}  "
                  f"{ejemplo[(tipo, clave)]}")

    print("\n## Largo de comando (aciertos / apariciones por largo; propuesta)\n")
    puntos, largos = estimar_largos(zonas)
    print(f"{'byte':<5} {'n':>5}  " + "  ".join(f"{'L' + str(n):>9}" for n in LARGOS)
          + "  propuesta")
    for b in sorted(puntos):
        d = puntos[b]
        celdas = "  ".join(f"{d[n][0]:>4}/{d[n][1]:<4}" for n in LARGOS)
        print(f"{b:02X}    {d[1][1]:>5}  {celdas}  {largos[b]}")

    if args.detalle:
        print("\n## Detalle (off: prefijo | texto | sufijo)\n")
        for off, pre, texto, suf in filas:
            if texto is None:
                print(f"{fmt_off(off)}: SIN TEXTO [{hexa(pre)}]")
                continue
            t = decodificar(texto, "dialogo")
            t = t if len(t) <= 50 else t[:47] + "…"
            print(f"{fmt_off(off)}: [{hexa(pre)}] {t!r} [{hexa(suf)}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
