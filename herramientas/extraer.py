"""Genera `texto.json` desde la base JP + v1.2.

Uso (desde la raíz del proyecto):
    python herramientas/extraer.py
"""

import json
import re
import sys
from pathlib import Path

from direcciones import banco_a_offset
from rom_base import RomError, cargar_base
from tabla import ESPACIO, codificar, decodificar

RUTA_TEXTO = Path("texto.json")
RUTA_HUERFANOS = Path("texto_huerfanos.json")

ESPACIO_MENU = ESPACIO["menu"]
FIN_MENU = 0xFF

# Regiones a escanear. Ampliar aquí: cada región nueva solo añade entradas.
REGIONES = [
    # Nombres de objetos: registros fijos de 8 B (7 tiles + FF), relleno con espacios.
    # La tabla empieza en Potion (0x394BE0), no en 0x394C00: 256 registros.
    {"nombre": "objetos", "tipo": "objeto", "modo": "menu",
     "inicio": 0x394BE0, "fin": 0x3953E0, "registro": 8},
    # Cadenas FF-terminadas (monstruos, descripciones, menús), sin la tabla de objetos.
    {"nombre": "menus-a", "tipo": "menu", "modo": "menu", "inicio": 0x394000, "fin": 0x394BE0},
    {"nombre": "menus-b", "tipo": "menu", "modo": "menu", "inicio": 0x3953E0, "fin": 0x398000},
    # Diálogos 00-terminados en los bancos 0x34-0x39, sin la región de menús.
    {"nombre": "dialogos-a", "tipo": "dialogo", "modo": "dialogo",
     "inicio": banco_a_offset(0x34, 0x0000), "fin": 0x394000},
    {"nombre": "dialogos-b", "tipo": "dialogo", "modo": "dialogo",
     "inicio": 0x398000, "fin": banco_a_offset(0x39, 0xFFFF) + 1},
]

MIN_LETRAS_SEGUIDAS = 4
_LETRAS_SEGUIDAS = re.compile(r"[A-Za-z]{%d}" % MIN_LETRAS_SEGUIDAS)
_ETIQUETA = re.compile(r"\{[^{}]*\}")
_ETIQUETA_HEX = re.compile(r"\{((?:[0-9A-F]{2} )*[0-9A-F]{2})\}")


def consola_utf8() -> None:
    """Fuerza stdout/stderr a UTF-8 (en Windows/Git Bash usan la página de códigos local)."""
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8")


def fmt_off(off: int) -> str:
    return f"0x{off:06X}"


def es_dudoso(en: str) -> bool:
    """Menos de 4 letras consecutivas, o más bytes en hex que letras.

    Las etiquetas (`{BR}`, `{NOMBRE:03}`, `{6A}`) no cuentan como letras y cortan la racha.
    """
    sin_etiquetas = _ETIQUETA.sub("|", en)
    if not _LETRAS_SEGUIDAS.search(sin_etiquetas):
        return True
    letras = sum(c.isascii() and c.isalpha() for c in sin_etiquetas)
    hex_bytes = sum(len(m.split(" ")) for m in _ETIQUETA_HEX.findall(en))
    return hex_bytes > letras


def region_de_off(off: int, regiones: list[dict] = REGIONES) -> dict:
    for region in regiones:
        if region["inicio"] <= off < region["fin"]:
            return region
    raise ValueError(f"offset fuera de las regiones: {fmt_off(off)}")


def bytes_de_entrada(entrada: dict, regiones: list[dict] = REGIONES) -> bytes:
    """Bytes que `entrada['en']` ocupa en la ROM a partir de `off` (sin terminador)."""
    region = region_de_off(int(entrada["off"], 16), regiones)
    datos = codificar(entrada["en"], region["modo"])
    if region["tipo"] == "objeto":
        return datos.ljust(region["registro"] - 1, bytes([ESPACIO_MENU]))
    return datos


def largo_original(entrada: dict, regiones: list[dict] = REGIONES) -> int:
    """Bytes que ocupa el original en la ROM (sin terminador). Objetos: 7 tiles."""
    return len(bytes_de_entrada(entrada, regiones))


def extraer_objetos(base: bytes, region: dict) -> list[dict]:
    entradas = []
    tam = region["registro"]
    for off in range(region["inicio"], region["fin"], tam):
        registro = base[off:off + tam]
        if registro[-1] != FIN_MENU:
            raise ValueError(f"registro de objeto sin FF en {fmt_off(off)}")
        en = decodificar(registro[:-1], "menu").rstrip(" ")
        if not en:
            continue  # registro vacío (solo espacios)
        entradas.append({"off": fmt_off(off), "tipo": region["tipo"], "en": en, "es": ""})
    return entradas


def extraer_cadenas(base: bytes, region: dict) -> list[dict]:
    """Cadenas terminadas en el fin del modo de la región; clasifica `tipo` o `dudoso`."""
    modo = region["modo"]
    fin_cadena = bytes([FIN_MENU if modo == "menu" else 0x00])
    entradas = []
    off = region["inicio"]
    while off < region["fin"]:
        fin = base.find(fin_cadena, off, region["fin"])
        if fin < 0:
            break  # cola sin terminador: no es una cadena completa
        if fin > off:
            en = decodificar(base[off:fin], modo)
            if en.strip(" "):
                tipo = "dudoso" if es_dudoso(en) else region["tipo"]
                entradas.append({"off": fmt_off(off), "tipo": tipo, "en": en, "es": ""})
        off = fin + 1
    return entradas


EXTRACTORES = {
    "objeto": extraer_objetos,
    "menu": extraer_cadenas,
    "dialogo": extraer_cadenas,
}


def extraer(base: bytes) -> list[dict]:
    entradas = []
    for region in REGIONES:
        entradas += EXTRACTORES[region["tipo"]](base, region)
    entradas.sort(key=lambda e: int(e["off"], 16))
    vistos = set()
    for e in entradas:
        if e["off"] in vistos:
            raise ValueError(f"offset duplicado: {e['off']}")
        vistos.add(e["off"])
    return entradas


def verificar(base: bytes, entradas: list[dict], regiones: list[dict] = REGIONES) -> None:
    """Comprueba que codificar(en) reproduce exactamente los bytes de la ROM."""
    for e in entradas:
        datos = bytes_de_entrada(e, regiones)
        off = int(e["off"], 16)
        if base[off:off + len(datos)] != datos:
            raise ValueError(f"{e['off']}: codificar({e['en']!r}) no reproduce la ROM")


def a_json(entradas: list[dict]) -> str:
    lineas = [json.dumps(e, ensure_ascii=False) for e in entradas]
    return "[\n  " + ",\n  ".join(lineas) + "\n]\n" if lineas else "[]\n"


def leer_json(ruta: Path) -> list[dict]:
    """Lista de entradas de `ruta`, o [] si no existe. ValueError si está corrupta."""
    if not ruta.is_file():
        return []
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        raise ValueError(f"{ruta} no es JSON válido: {err}") from err
    if not isinstance(datos, list) or not all(isinstance(e, dict) and "off" in e for e in datos):
        raise ValueError(f"{ruta}: se esperaba una lista de entradas con 'off'")
    return datos


def fusionar(nuevas: list[dict], previas: list[dict], huerfanas_previas: list[dict]
             ) -> tuple[list[dict], list[dict], list[dict]]:
    """Conserva `es` por `off`.

    Devuelve (entradas, huérfanas, huérfanas_nuevas):
    - entradas: `nuevas` con el `es` recuperado de `previas` o, si no, de `huerfanas_previas`.
    - huérfanas: entradas con `es` cuyo `off` ya no existe (las previas siguen ahí,
      salvo las que se recuperaron porque su `off` volvió a aparecer).
    - huérfanas_nuevas: las que quedaron huérfanas en esta ejecución (para avisar).
    """
    traducidas = {e["off"]: e for e in huerfanas_previas if e.get("es")}
    traducidas.update({e["off"]: e for e in previas if e.get("es")})
    offs_nuevos = {e["off"] for e in nuevas}

    entradas = []
    for e in nuevas:
        previa = traducidas.get(e["off"])
        entradas.append({**e, "es": previa["es"]} if previa else e)

    huerfanas_nuevas = [e for e in previas if e.get("es") and e["off"] not in offs_nuevos]
    huerfanas = {e["off"]: e for e in huerfanas_previas if e["off"] not in offs_nuevos}
    huerfanas.update({e["off"]: e for e in huerfanas_nuevas})
    lista = sorted(huerfanas.values(), key=lambda e: int(e["off"], 16))
    return entradas, lista, huerfanas_nuevas


def main() -> int:
    consola_utf8()
    try:
        base = cargar_base()
        entradas = extraer(base)
        verificar(base, entradas)
        previas = leer_json(RUTA_TEXTO)
        huerfanas_previas = leer_json(RUTA_HUERFANOS)
    except (RomError, ValueError) as err:
        print(f"ERROR: {err}", file=sys.stderr)
        print("No se escribió nada.", file=sys.stderr)
        return 1
    entradas, huerfanas, huerfanas_nuevas = fusionar(entradas, previas, huerfanas_previas)
    for e in huerfanas_nuevas:
        print(f"AVISO: {e['off']} tiene 'es' pero ya no se extrae; "
              f"guardado en {RUTA_HUERFANOS}", file=sys.stderr)
    if huerfanas or RUTA_HUERFANOS.is_file():
        RUTA_HUERFANOS.write_text(a_json(huerfanas), encoding="utf-8")
    RUTA_TEXTO.write_text(a_json(entradas), encoding="utf-8")
    traducidas = sum(1 for e in entradas if e["es"])
    por_tipo: dict[str, int] = {}
    for e in entradas:
        por_tipo[e["tipo"]] = por_tipo.get(e["tipo"], 0) + 1
    resumen = ", ".join(f"{t}: {n}" for t, n in sorted(por_tipo.items()))
    print(f"{RUTA_TEXTO}: {len(entradas)} entradas ({resumen}); "
          f"con 'es': {traducidas}; huérfanas: {len(huerfanas)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
