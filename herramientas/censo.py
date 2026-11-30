"""Censo de texto por bloques: justifica los rangos de `REGIONES` en `extraer.py`.

Escanea las zonas amplias de SPEC 01 (bancos 0x34-0x39) con el mismo extractor de
cadenas, sin depender de `REGIONES` ni de `texto.json`, para que el informe se pueda
repetir despuÃ©s de acotar las regiones.

Uso (desde la raÃ­z del proyecto):
    python herramientas/censo.py

Columnas:
- bloque: offset inicial del bloque.
- reg: `*` si el bloque se solapa con alguna regiÃ³n de `REGIONES`.
- una columna por tipo: cadenas que empiezan en el bloque.
- letras: proporciÃ³n de bytes del bloque que decodifican a `A-Z a-z` en el modo de la zona.
"""

import sys

from direcciones import banco_a_offset
from extraer import REGIONES, consola_utf8, extraer_cadenas, fmt_off
from rom_base import RomError, cargar_base
from tabla import DESPLAZAMIENTO, GLIFOS

# Zonas amplias (las regiones originales de SPEC 01, sin la tabla de objetos).
ZONAS = [
    {"nombre": "dialogos-a", "tipo": "dialogo", "modo": "dialogo",
     "inicio": banco_a_offset(0x34, 0x0000), "fin": 0x394000},
    {"nombre": "menus", "tipo": "menu", "modo": "menu", "inicio": 0x394000, "fin": 0x398000},
    {"nombre": "dialogos-b", "tipo": "dialogo", "modo": "dialogo",
     "inicio": 0x398000, "fin": banco_a_offset(0x39, 0xFFFF) + 1},
]

BLOQUE = 0x1000
BLOQUE_FINO = 0x100
ZONA_FINA = (0x354000, 0x360000)    # bancos de diÃ¡logo candidatos (detalle de 256 B)
UMBRAL_LETRAS = 0.25                # fuera de REGIONES y por encima: revisar
TIPOS = ("dialogo", "menu", "dudoso")

_TILES_LETRA = {t for t, c in GLIFOS.items() if c.isascii() and c.isalpha()}


def bytes_letra(modo: str) -> set[int]:
    return {t + DESPLAZAMIENTO[modo] for t in _TILES_LETRA}


def en_regiones(inicio: int, fin: int, regiones: list[dict] = REGIONES) -> bool:
    return any(r["inicio"] < fin and inicio < r["fin"] for r in regiones)


def censar(base: bytes, tam: int, desde: int | None = None, hasta: int | None = None,
           zonas: list[dict] = ZONAS) -> list[dict]:
    """Filas por bloque de `tam` bytes: conteo por tipo y proporciÃ³n de letras."""
    filas = []
    for zona in zonas:
        inicio = max(zona["inicio"], desde) if desde is not None else zona["inicio"]
        fin = min(zona["fin"], hasta) if hasta is not None else zona["fin"]
        if inicio >= fin:
            continue
        entradas = extraer_cadenas(base, zona)
        letras = bytes_letra(zona["modo"])
        for bloque in range(inicio - inicio % tam, fin, tam):
            b_ini, b_fin = max(bloque, inicio), min(bloque + tam, fin)
            conteo = {t: 0 for t in TIPOS}
            for e in entradas:
                if b_ini <= int(e["off"], 16) < b_fin:
                    conteo[e["tipo"]] += 1
            datos = base[b_ini:b_fin]
            filas.append({
                "bloque": b_ini,
                "fin": b_fin,
                "zona": zona["nombre"],
                "conteo": conteo,
                "letras": sum(b in letras for b in datos) / len(datos),
                "reg": en_regiones(b_ini, b_fin),
            })
    return filas


def imprimir(titulo: str, filas: list[dict]) -> None:
    print(f"\n## {titulo}\n")
    print(f"{'bloque':<10} {'zona':<11} reg " + " ".join(f"{t:>7}" for t in TIPOS) + "  letras")
    for f in filas:
        conteos = " ".join(f"{f['conteo'][t]:>7}" for t in TIPOS)
        print(f"{fmt_off(f['bloque']):<10} {f['zona']:<11} {'*' if f['reg'] else ' ':^3} "
              f"{conteos}  {f['letras']:5.0%}")


def limites_dialogo(base: bytes) -> list[tuple[int, int, int]]:
    """Por banco de 16 KB en ZONA_FINA: (primer off, Ãºltimo off, n) de las cadenas `dialogo`."""
    zona = {"nombre": "fina", "tipo": "dialogo", "modo": "dialogo",
            "inicio": ZONA_FINA[0], "fin": ZONA_FINA[1]}
    offs = [int(e["off"], 16) for e in extraer_cadenas(base, zona) if e["tipo"] == "dialogo"]
    salida = []
    for b in range(ZONA_FINA[0], ZONA_FINA[1], 0x4000):
        dentro = [o for o in offs if b <= o < b + 0x4000]
        if dentro:
            salida.append((min(dentro), max(dentro), len(dentro)))
    return salida


def main() -> int:
    consola_utf8()
    try:
        base = cargar_base()
    except RomError as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1

    print("# Censo de texto (base JP + v1.2)")
    gruesas = censar(base, BLOQUE)
    imprimir(f"Bloques de {BLOQUE:#x} B", gruesas)
    imprimir(f"Bloques de {BLOQUE_FINO:#x} B en {fmt_off(ZONA_FINA[0])}-{fmt_off(ZONA_FINA[1])}",
             censar(base, BLOQUE_FINO, *ZONA_FINA))

    print("\n## Cadenas `dialogo` por bloque de 16 KB en la zona fina\n")
    for primero, ultimo, n in limites_dialogo(base):
        print(f"{fmt_off(primero)}-{fmt_off(ultimo)}  {n} cadenas")

    revisar = [f for f in gruesas if not f["reg"] and f["letras"] >= UMBRAL_LETRAS]
    print(f"\n## Fuera de REGIONES con letras >= {UMBRAL_LETRAS:.0%}\n")
    if revisar:
        for f in revisar:
            print(f"{fmt_off(f['bloque'])}  {f['zona']}  {f['letras']:.0%}  "
                  f"dialogo={f['conteo']['dialogo']} menu={f['conteo']['menu']}")
    else:
        print("(ninguno)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
