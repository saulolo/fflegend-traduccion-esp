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
from tabla import (CONTROL_BR, CONTROL_CAJA, CONTROL_NOMBRE, CONTROLES_DOBLES,
                   DESPLAZAMIENTO, ESPACIO, FIN, GLIFOS, GLIFOS_ORIGINAL, codificar,
                   decodificar)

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
    # Descripciones de objetos/habilidades: 252 registros de 27 B (26 tiles + FF).
    {"nombre": "descripciones", "tipo": "descripcion", "modo": "menu",
     "inicio": 0x3953E0, "fin": 0x396E74, "registro": 27},
    # Nombres de monstruos: 198 registros de 9 B (8 tiles + FF), BeeWoman ... God.
    {"nombre": "monstruos", "tipo": "monstruo", "modo": "menu",
     "inicio": 0x396FF2, "fin": 0x3976E8, "registro": 9},
    # Diálogos 00-terminados: los dos bloques de texto del banco 0x35 (límites de
    # `censo.py`, SPEC 04). El resto de los bancos 0x34-0x39 es código V30 y tablas.
    {"nombre": "dialogos-1", "tipo": "dialogo", "modo": "dialogo",
     "inicio": 0x354AAD, "fin": 0x357B61},
    # dialogos-2 empieza en 0x35C100 (SPEC 07): `If you lose all your{BR}hearts…`
    # (0x35C100-0x35C131) quedaba fuera; antes solo hay relleno FF desde 0x35C06B.
    {"nombre": "dialogos-2", "tipo": "dialogo", "modo": "dialogo",
     "inicio": 0x35C100, "fin": banco_a_offset(0x35, 0xFFFF) + 1},
    # Textos de menú FF-terminados (SPEC 06): `Item` en 0x34B940 ... `Keep that rarity!`.
    # Antes y después hay tablas de datos (desde 0x34C0E7, tiles de la fuente).
    # Sin bytecode: todas sus cadenas son interfaz (`Str.`, `Eq.`), nunca `dudoso`.
    {"nombre": "menus", "tipo": "menu", "modo": "menu",
     "inicio": 0x34B940, "fin": 0x34C0E7, "sin_dudoso": True},
    # Segunda tabla de menús, añadida por v1.2 (SPEC 07): menú Start, Config, Gallery,
    # posada, castillo, tienda y gremio. Cadenas FF-terminadas en ranuras fijas de 16 B
    # (0x34D000-0x34D10F) y 32 B (0x34D110-0x34D41F) rellenas con FF; el juego lee cada
    # una desde el inicio de su ranura hasta el FF. `ranura`: el `es` puede ocupar el
    # relleno FF de su ranura (ver `capacidad`).
    {"nombre": "menus-v12", "tipo": "menu", "modo": "menu",
     "inicio": 0x34D000, "fin": 0x34D420, "sin_dudoso": True, "ranura": True},
    # Banco 0x33: guion y nombres del juego de Game Boy (modo ORIGINAL), 00-terminados.
    # Antes de 0x334000 hay gráficos 2bpp; el texto acaba en `into buildings.` (0x3393A9).
    # Se extrae pero no se traduce en la SPEC 06.
    {"nombre": "original", "tipo": "original", "modo": "original",
     "inicio": 0x334000, "fin": 0x3393AA},
    # Prólogo (`Translation by TowerReversed`…): mapa de tiles de 28 × 18 sin comprimir.
    # Palabras de 16 bits (byte bajo = tile, byte alto 0x28 = atributos): `paso` 2, solo
    # se leen y escriben los bytes bajos. Una entrada por fila con texto.
    {"nombre": "prologo", "tipo": "mapa", "modo": "mapa",
     "inicio": 0x28D330, "fin": 0x28D720, "ancho": 28, "paso": 2},
    # Título: 6 tiras de mapa de 26 palabras (byte bajo = índice en su juego de glifos,
    # byte alto 0x20): START, CONTINUE, ORIGINAL, ©, LICENSED BY BANDAI, PUSH ANY BUTTON.
    {"nombre": "titulo", "tipo": "titulo", "modo": "titulo",
     "inicio": 0x2F7F08, "fin": 0x2F8040, "ancho": 26, "paso": 2},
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
    """Bytes que `entrada['en']` ocupa en la ROM a partir de `off` (sin terminador).

    En un mapa son los tiles de la fila (bytes bajos), no los bytes de la ROM: se leen y
    escriben con `leer_tramo`/`escribir_tramo`.
    """
    region = region_de_off(int(entrada["off"], 16), regiones)
    datos = codificar(entrada["en"], region["modo"])
    if "registro" in region:
        return datos.ljust(region["registro"] - 1, bytes([ESPACIO_MENU]))
    if "ancho" in region:
        return datos.ljust(region["ancho"], bytes([ESPACIO[region["modo"]]]))
    return datos


def largo_original(entrada: dict, regiones: list[dict] = REGIONES) -> int:
    """Bytes (tiles en un mapa) que ocupa el original, sin terminador.

    Registros fijos: `registro - 1`. Mapas: `ancho`.
    """
    return len(bytes_de_entrada(entrada, regiones))


_BASE: bytes | None = None


def _base_cacheada() -> bytes:
    """Base JP + v1.2, cargada una vez (solo hace falta para las regiones con `ranura`)."""
    global _BASE
    if _BASE is None:
        _BASE = cargar_base()
    return _BASE


def capacidad(entrada: dict, base: bytes | None = None,
              regiones: list[dict] = REGIONES) -> int:
    """Bytes que puede ocupar el `es` de la entrada, sin terminador.

    Región sin `ranura`: `largo_original` (nunca más que el original).
    Región con `ranura` (SPEC 07): desde `off` hasta el siguiente byte no-FF de la base
    tras el terminador del original (o `fin` de la región), menos 1 para el FF.
    Se calcula de la ROM base, no de una lista de tamaños. `base` por defecto: la
    base JP + v1.2 (`cargar_base`, una sola vez).
    """
    off = int(entrada["off"], 16)
    region = region_de_off(off, regiones)
    largo = largo_original(entrada, regiones)
    if not region.get("ranura"):
        return largo
    if base is None:
        base = _base_cacheada()
    fin = off + largo
    if fin >= region["fin"] or base[fin] != FIN[region["modo"]]:
        raise ValueError(f"{entrada['off']}: la ranura no termina en FF tras el original")
    while fin < region["fin"] and base[fin] == FIN[region["modo"]]:
        fin += 1
    return fin - off - 1


def leer_tramo(rom: bytes, off: int, n: int, region: dict) -> bytes:
    """`n` unidades desde `off`: bytes seguidos, o bytes bajos cada `paso` en un mapa."""
    paso = region.get("paso", 1)
    return bytes(rom[off:off + n * paso:paso])


def escribir_tramo(rom: bytearray, off: int, datos: bytes, region: dict) -> None:
    """Escribe `datos` desde `off`; en un mapa solo los bytes bajos (los atributos no cambian)."""
    paso = region.get("paso", 1)
    rom[off:off + len(datos) * paso:paso] = datos


def extraer_mapa(base: bytes, region: dict) -> list[dict]:
    """Mapa de tiles: una entrada por fila de `ancho` tiles con texto.

    `en` conserva los espacios iniciales (centrado) y va sin los finales.
    """
    entradas = []
    tam_fila = region["ancho"] * region["paso"]
    for off in range(region["inicio"], region["fin"], tam_fila):
        en = decodificar(leer_tramo(base, off, region["ancho"], region), region["modo"]).rstrip(" ")
        if en:
            entradas.append({"off": fmt_off(off), "tipo": region["tipo"], "en": en, "es": ""})
    return entradas


def extraer_registros(base: bytes, region: dict) -> list[dict]:
    """Tabla de registros fijos de `registro` bytes (tiles + FF), codificación menú.

    `en` va sin el relleno final de espacios; un registro vacío no se extrae.
    """
    entradas = []
    tam = region["registro"]
    for off in range(region["inicio"], region["fin"], tam):
        registro = base[off:off + tam]
        if registro[-1] != FIN_MENU:
            raise ValueError(f"registro de {region['tipo']} sin FF en {fmt_off(off)}")
        en = decodificar(registro[:-1], region["modo"]).rstrip(" ")
        if not en:
            continue  # registro vacío (solo espacios)
        entradas.append({"off": fmt_off(off), "tipo": region["tipo"], "en": en, "es": ""})
    return entradas


_DESP_DIALOGO = DESPLAZAMIENTO["dialogo"]
_ESPACIO_DIALOGO = ESPACIO["dialogo"]
# Bytes de diálogo que son un glifo (letra, cifra o puntuación). Las ligaduras no
# cuentan para el recorte (SPEC 05): sus bytes de diálogo `0x20`-`0x29` (tiles
# `0x00`-`0x09`) abundan en el bytecode de eventos y el diálogo real casi no las usa.
# Se decodifican igual (`{ry}`) cuando quedan dentro del texto.
_GLIFOS_DIALOGO = {t + _DESP_DIALOGO for t in GLIFOS
                   if 0 <= t + _DESP_DIALOGO <= 0xFF} - {_ESPACIO_DIALOGO}


_ESPACIO_ORIGINAL = ESPACIO["original"]
_GLIFOS_ORIGINAL = set(GLIFOS_ORIGINAL) - {_ESPACIO_ORIGINAL}


def _tokens_original(datos: bytes):
    """Como `_tokens_dialogo`, para el modo `original` (`13` no se agrupa)."""
    i = 0
    while i < len(datos):
        b = datos[i]
        if b == CONTROL_NOMBRE and i + 1 < len(datos):
            yield i, 2, "texto"
            i += 2
            continue
        if b in _GLIFOS_ORIGINAL:
            yield i, 1, "glifo"
        else:
            yield i, 1, "texto" if b in (CONTROL_BR, _ESPACIO_ORIGINAL) else "borde"
        i += 1


def _tokens_dialogo(datos: bytes, modo: str = "dialogo"):
    """(posición, largo, clase) por token, con la misma división que `decodificar`.

    clase: "glifo", "texto" (espacio, `{BR}`, `{ESPERA}`, `{NOMBRE:xx}`) o "borde".
    """
    if modo == "original":
        yield from _tokens_original(datos)
        return
    i = 0
    while i < len(datos):
        b = datos[i]
        if b < 0x20:
            if b in CONTROLES_DOBLES and i + 1 < len(datos):
                arg = datos[i + 1]
                conocido = b == CONTROL_NOMBRE or (b == CONTROL_CAJA and arg == 0x0E)
                yield i, 2, "texto" if conocido else "borde"
                i += 2
                continue
            yield i, 1, "texto" if b == CONTROL_BR else "borde"
        elif b in _GLIFOS_DIALOGO:
            yield i, 1, "glifo"
        else:
            yield i, 1, "texto" if b == _ESPACIO_DIALOGO else "borde"
        i += 1


def recortar_dialogo(datos: bytes, modo: str = "dialogo") -> tuple[int, int]:
    """(inicio, fin) del texto dentro de una cadena de diálogo (sin terminador).

    Recorta los bytes de borde (hex, `{FF}`, controles desconocidos) del principio y
    del final; el texto empieza y termina en un glifo, espacio, `{BR}`, `{ESPERA}` o
    `{NOMBRE:xx}`. Sin ningún glifo devuelve (0, 0): la cadena no se extrae.
    `modo` "original" aplica lo mismo al banco 0x33.
    """
    tokens = list(_tokens_dialogo(datos, modo))
    if not any(clase == "glifo" for _, _, clase in tokens):
        return 0, 0
    texto = [(pos, largo) for pos, largo, clase in tokens if clase != "borde"]
    inicio = texto[0][0]
    fin = texto[-1][0] + texto[-1][1]
    return inicio, fin


def extraer_cadenas(base: bytes, region: dict) -> list[dict]:
    """Cadenas terminadas en el fin del modo de la región; clasifica `tipo` o `dudoso`.

    En modo diálogo, la entrada es solo el texto recortado (`recortar_dialogo`):
    `off` apunta a su primer byte y el bytecode de borde queda fuera.
    """
    modo = region["modo"]
    fin_cadena = bytes([FIN[modo]])
    entradas = []
    off = region["inicio"]
    while off < region["fin"]:
        fin = base.find(fin_cadena, off, region["fin"])
        if fin < 0:
            break  # cola sin terminador: no es una cadena completa
        if fin > off:
            ini_texto, fin_texto = off, fin
            if modo in ("dialogo", "original"):
                ini, fin_rel = recortar_dialogo(base[off:fin], modo)
                ini_texto, fin_texto = off + ini, off + fin_rel
            en = decodificar(base[ini_texto:fin_texto], modo)
            if en.strip(" "):
                dudoso = not region.get("sin_dudoso") and es_dudoso(en)
                tipo = "dudoso" if dudoso else region["tipo"]
                entradas.append({"off": fmt_off(ini_texto), "tipo": tipo, "en": en, "es": ""})
        off = fin + 1
    return entradas


def extraer(base: bytes) -> list[dict]:
    entradas = []
    for region in REGIONES:
        if "registro" in region:
            extractor = extraer_registros
        elif "ancho" in region:
            extractor = extraer_mapa
        else:
            extractor = extraer_cadenas
        entradas += extractor(base, region)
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
        if leer_tramo(base, off, len(datos), region_de_off(off, regiones)) != datos:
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


def migrar_recortada(previa: dict, nuevas_por_off: dict[str, dict]) -> tuple[str, str] | None:
    """Destino de una entrada de diálogo cuyo `off` se movió por `recortar_dialogo`.

    Si la `previa` (con `es`) empezaba en `off` y ahora su texto empieza en `off + k`,
    y su `es` empieza con exactamente los `k` bytes recortados (en etiquetas),
    devuelve (`off` nuevo, `es` sin ese prefijo). Si no, None (queda huérfana).
    """
    try:
        datos = codificar(previa["en"], "dialogo")
    except ValueError:
        return None
    off = int(previa["off"], 16)
    for k in range(1, len(datos)):
        nueva = nuevas_por_off.get(fmt_off(off + k))
        if nueva is None or nueva["tipo"] not in ("dialogo", "dudoso"):
            continue
        try:
            texto = codificar(nueva["en"], "dialogo")
        except ValueError:
            continue
        if not datos.startswith(texto, k):
            continue
        prefijo = decodificar(datos[:k], "dialogo")
        if previa["es"].startswith(prefijo):
            return nueva["off"], previa["es"][len(prefijo):]
        return None
    return None


def fusionar(nuevas: list[dict], previas: list[dict], huerfanas_previas: list[dict]
             ) -> tuple[list[dict], list[dict], list[dict], list[tuple[str, str]]]:
    """Conserva `es` por `off`.

    Devuelve (entradas, huérfanas, huérfanas_nuevas, migradas):
    - entradas: `nuevas` con el `es` recuperado de `previas` o, si no, de `huerfanas_previas`.
      Si el `off` desapareció por el recorte del diálogo y el prefijo recortado coincide,
      el `es` se mueve al `off` nuevo sin ese prefijo (`migrar_recortada`).
    - huérfanas: entradas con `es` cuyo `off` ya no existe (las previas siguen ahí,
      salvo las que se recuperaron o migraron).
    - huérfanas_nuevas: las que quedaron huérfanas en esta ejecución (para avisar).
    - migradas: pares (`off` viejo, `off` nuevo) movidos en esta ejecución.
    """
    traducidas = {e["off"]: e for e in huerfanas_previas if e.get("es")}
    traducidas.update({e["off"]: e for e in previas if e.get("es")})
    nuevas_por_off = {e["off"]: e for e in nuevas}

    es_por_off = {off: e["es"] for off, e in traducidas.items() if off in nuevas_por_off}
    migradas = []
    for off, previa in traducidas.items():
        if off in nuevas_por_off:
            continue
        destino = migrar_recortada(previa, nuevas_por_off)
        if destino and destino[0] not in es_por_off:
            es_por_off[destino[0]] = destino[1]
            migradas.append((off, destino[0]))
    movidas = {viejo for viejo, _ in migradas}

    entradas = [{**e, "es": es_por_off[e["off"]]} if e["off"] in es_por_off else e
                for e in nuevas]

    huerfanas_nuevas = [e for e in previas if e.get("es") and e["off"] not in nuevas_por_off
                        and e["off"] not in movidas]
    huerfanas = {e["off"]: e for e in huerfanas_previas
                 if e["off"] not in nuevas_por_off and e["off"] not in movidas}
    huerfanas.update({e["off"]: e for e in huerfanas_nuevas})
    lista = sorted(huerfanas.values(), key=lambda e: int(e["off"], 16))
    migradas.sort(key=lambda par: int(par[0], 16))
    return entradas, lista, huerfanas_nuevas, migradas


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
    entradas, huerfanas, huerfanas_nuevas, migradas = fusionar(entradas, previas, huerfanas_previas)
    for viejo, nuevo in migradas:
        print(f"MIGRADA: 'es' de {viejo} movido a {nuevo} (sin el bytecode de borde)",
              file=sys.stderr)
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
