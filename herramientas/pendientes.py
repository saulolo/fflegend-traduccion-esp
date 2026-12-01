"""Genera un lote plantilla `{off: ""}` con entradas de `texto.json` sin `es`.

La plantilla sale por stdout; con `--referencia` se escribe aparte `{off: en}`
para traducir mirando el original.

Uso (desde la raíz del proyecto):
    python herramientas/pendientes.py --tipo objeto [--desde 0x… --hasta 0x…] [--max N]
        [--referencia lotes/NN.ref.json] > lotes/NN.json

`--desde` es inclusivo y `--hasta` exclusivo, como los rangos de `REGIONES`.
"""

import argparse
import json
import sys
from pathlib import Path

from extraer import RUTA_TEXTO, consola_utf8, leer_json

TIPOS = ("objeto", "descripcion", "monstruo", "dialogo", "dudoso", "menu", "original", "mapa",
         "titulo")


def pendientes(entradas: list[dict], tipo: str, desde: int | None = None,
               hasta: int | None = None, maximo: int | None = None) -> list[dict]:
    """Entradas sin `es` del `tipo` dado, en `[desde, hasta)`, como mucho `maximo`."""
    elegidas = []
    for e in entradas:
        off = int(e["off"], 16)
        if e.get("es") or e.get("tipo") != tipo:
            continue
        if (desde is not None and off < desde) or (hasta is not None and off >= hasta):
            continue
        elegidas.append(e)
        if maximo is not None and len(elegidas) >= maximo:
            break
    return elegidas


def plantilla(entradas: list[dict]) -> dict[str, str]:
    """Lote `{off: ""}` listo para traducir."""
    return {e["off"]: "" for e in entradas}


def referencia(entradas: list[dict]) -> dict[str, str]:
    """Vista `{off: en}` con el original de cada entrada de la plantilla."""
    return {e["off"]: e["en"] for e in entradas}


def a_json_mapa(mapa: dict[str, str]) -> str:
    return json.dumps(mapa, ensure_ascii=False, indent=2) + "\n"


def _hex(texto: str) -> int:
    return int(texto, 16)


def main(argv: list[str] | None = None) -> int:
    consola_utf8()
    parser = argparse.ArgumentParser(description="Lote plantilla con entradas sin 'es'.")
    parser.add_argument("--tipo", required=True, choices=TIPOS)
    parser.add_argument("--desde", type=_hex, help="off inicial (inclusivo), p. ej. 0x394BE0")
    parser.add_argument("--hasta", type=_hex, help="off final (exclusivo)")
    parser.add_argument("--max", type=int, dest="maximo", help="como mucho N entradas")
    parser.add_argument("--referencia", type=Path, help="escribe {off: en} en esta ruta")
    args = parser.parse_args(argv)
    try:
        entradas = leer_json(RUTA_TEXTO)
    except ValueError as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1
    if not entradas:
        print(f"ERROR: {RUTA_TEXTO} no existe o está vacío.", file=sys.stderr)
        return 1
    elegidas = pendientes(entradas, args.tipo, args.desde, args.hasta, args.maximo)
    sys.stdout.write(a_json_mapa(plantilla(elegidas)))
    if args.referencia:
        args.referencia.parent.mkdir(parents=True, exist_ok=True)
        args.referencia.write_text(a_json_mapa(referencia(elegidas)), encoding="utf-8")
    print(f"{len(elegidas)} entradas '{args.tipo}' sin 'es'"
          + (f"; referencia en {args.referencia}" if args.referencia else ""), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
