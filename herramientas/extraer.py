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
from tabla import (ACENTOS, COMANDOS_13, COMANDOS_DIALOGO, CONTROL_BR, CONTROL_CAJA,
                   CONTROL_NOMBRE, CONTROL_TEXTO, CONTROLES_DOBLES, DESPLAZAMIENTO, ESPACIO,
                   FIN, GLIFOS, GLIFOS_ORIGINAL, buscar_fin, codificar, decodificar,
                   terminador)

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
    # Pantalla final de guardar la galería (`You can save your monster gallery data
    # here.`…): mapa de 28 × 18 palabras (byte alto 0x00) con su propia fuente
    # (modo `galeria`); el código de 0x3C3913 carga fuente, paleta y mapa.
    {"nombre": "galeria", "tipo": "mapa", "modo": "galeria",
     "inicio": 0x2F320A, "fin": 0x2F35FA, "ancho": 28, "paso": 2},
    # Combate (SPEC 08): mensajes de batalla del banco 0x32 (` loses HP` … `cut to pieces`),
    # codificación `original`, 00-terminados. Los huecos `{2D}`-`{31}` son el actor, el
    # objetivo, el arma o la cifra; `{3B}` cierra el mensaje. Antes, tablas; después, punteros.
    {"nombre": "combate", "tipo": "original", "modo": "original",
     "inicio": 0x32B503, "fin": 0x32B85F},
    # Menú de combate `Fight`/`Run` (sangría `{E5}{E5}` delante de cada opción).
    {"nombre": "combate-menu", "tipo": "original", "modo": "original",
     "inicio": 0x32EC8C, "fin": 0x32EC9A},
    # Fichas y objetos en combate (`EMPTY`, `No items are usable!`…), codificación menú.
    {"nombre": "combate-objetos", "tipo": "menu", "modo": "menu",
     "inicio": 0x381961, "fin": 0x3819CE, "sin_dudoso": True},
    # Mensajes de combate del juego (v1.2, SPEC 08): palabras de 16 bits = tile × 2
    # (modo `palabra`), terminadas en `FF FF`, en ranuras alineadas a 16 B rellenas con
    # `FF FF` (` attacks `, `with `, `!`, ` damage`…; el juego une las piezas con los
    # nombres y cifras). Antes, en 0x385000, 3 palabras de datos. Los mensajes del banco
    # 0x32 (`combate`) son los del modo ORIGINAL. La tabla abreviada de 0x383010
    # (`atk.`, `dmg.`) no se usa en las partidas probadas: fuera.
    {"nombre": "combate-v12", "tipo": "menu", "modo": "palabra",
     "inicio": 0x385010, "fin": 0x385D60, "sin_dudoso": True, "ranura": True,
     "relleno_fin": True},     # piezas que se unen a nombres: sin espacios de relleno
    # Textos de v1.2 dentro del código (SPEC 09), codificación menú, FF-terminados.
    # `Item list full!` (cofre con el inventario lleno; punteros en 0x357F0C y 0x3581CD).
    # Le sigue la copia muerta de `Discard?` (0x358276, sin puntero desde v1.2), que el
    # `es` puede pisar: capacidad hasta 0x35827E (20 tiles + FF). Antes, en 0x358260, la
    # copia muerta de ` acquired` (no se extrae).
    {"nombre": "cofre-lleno", "tipo": "menu", "modo": "menu",
     "inicio": 0x358269, "fin": 0x358276, "sin_dudoso": True, "hasta": 0x35827E},
    # `Discard which?` y ` acquired.` (sufijo tras el nombre del objeto del cofre), en
    # ranuras de 16 B rellenas con FF; después, FF hasta `dialogos-2` (0x35C100).
    {"nombre": "cofre-v12", "tipo": "menu", "modo": "menu",
     "inicio": 0x35C080, "fin": 0x35C0A0, "sin_dudoso": True, "ranura": True},
    # Pantalla de comer carne: `HP`, `Str.`, `Ag{il}.`, `Def.`, `Mana`, `Eat`, `Don't`
    # (`B8`, hoy `é`), `Ch.:`, `Now:`; ranuras fijas de la JP con un puntero cada una.
    {"nombre": "carne", "tipo": "menu", "modo": "menu",
     "inicio": 0x381A30, "fin": 0x381A5A, "sin_dudoso": True},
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


def crece(region: dict) -> bool:
    """La cadena puede ocupar más que su `en` (`ranura`, SPEC 07, o `hasta`, SPEC 09):
    se escribe `es` + relleno hasta el largo del `en` + terminador y el juego lee hasta él."""
    return bool(region.get("ranura")) or "hasta" in region


def capacidad(entrada: dict, base: bytes | None = None,
              regiones: list[dict] = REGIONES) -> int:
    """Bytes que puede ocupar el `es` de la entrada, sin terminador.

    Región sin `ranura`: `largo_original` (nunca más que el original).
    Región con `ranura` (SPEC 07): desde `off` hasta el siguiente byte no-FF de la base
    tras el terminador del original (o `fin` de la región), menos 1 para el FF.
    Se calcula de la ROM base, no de una lista de tamaños. `base` por defecto: la
    base JP + v1.2 (`cargar_base`, una sola vez).
    Región con `hasta` (SPEC 09): hasta ese offset (exclusivo) menos el terminador; los
    bytes entre el final del original y `hasta` se dan por muertos (sin punteros).
    """
    off = int(entrada["off"], 16)
    region = region_de_off(off, regiones)
    largo = largo_original(entrada, regiones)
    if "hasta" in region:
        return max(largo, region["hasta"] - off - len(terminador(region["modo"])))
    if not region.get("ranura"):
        return largo
    if base is None:
        base = _base_cacheada()
    fin = off + largo
    if fin >= region["fin"] or base[fin] != FIN[region["modo"]]:
        raise ValueError(f"{entrada['off']}: la ranura no termina en FF tras el original")
    while fin < region["fin"] and base[fin] == FIN[region["modo"]]:
        fin += 1
    disponible = fin - off - len(terminador(region["modo"]))
    if region["modo"] == "palabra":
        disponible -= disponible % 2      # palabras enteras
    return disponible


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
# Letras de diálogo (con acentos): para la regla del `14` (primera palabra).
_LETRAS_DIALOGO = ({t + _DESP_DIALOGO for t, c in GLIFOS.items() if c.isalpha()}
                   | {t + _DESP_DIALOGO for c, t in ACENTOS.items() if c.isalpha()})
_LETRAS_PALABRA = 3        # letras seguidas que cuentan como palabra (regla del `14`)

# Inicio de cadena (offset tras el `00`) -> primer byte del texto (SPEC 08). Restos de
# kana del guion japonés que se leen como letras y que ningún comando separa del
# texto. Solo modo `dialogo`. Revisadas a mano con `censo_bytecode.py --detalle`.
INICIOS_TEXTO: dict[int, int] = {
    # El comando `01 xx yy` se comería la primera letra (`01 07` + `T`, `01 FE` + `B`).
    0x354DF5: 0x354E00,   # `…{01}{22}{05}{01}{07}` + `Thank you so much.…`
    0x3559BE: 0x3559C0,   # `{01}{FE}` + `Betray m`
    # Mundo 1 (traducidas en el lote 01 con el prefijo copiado; su `es` migra sin él).
    0x354B6A: 0x354B70,   # `OJ{ee}P ` + `There's another town…`
    0x354BE6: 0x354BF0,   # `{ESPERA}Ó.{dl}O{24}{ee}{E6}E` + `The most beautiful girl…`
    0x354C2E: 0x354C40,   # `VKVOW{46}OWCXnK{E9}{BR} o{ee}B` + `A gang of bandits…`
    0x354C6E: 0x354C70,   # `{BR} ` + `It seems King Sword…`
    0x354CAD: 0x354CC0,   # `HLP J{ee}j{27}a{BR}C{4D}n{dl}'{4D}k` + `The armor that King…`
    0x354E33: 0x354E40,   # `,aJ{ee}ef{dl}UC{E9}{BR}{lb}` + `Thank you.`
    0x354F5E: 0x354F60,   # `ZB` + `Hey! Who are you?…`
    0x35518D: 0x355190,   # `LK` + `When the Hero's Statue…`
    0x3551D5: 0x3551E0,   # `Oj{ee}P EO` + `In times past, `
    0x35522F: 0x355231,   # `B{0C}` + `adorned the Hero's Statue.`
    0x35524C: 0x355250,   # ` Ó.` + `The three kings are…`
    0x35528D: 0x3552A0,   # `Ha UFnF{te}Ú{13 15}…{lb}{49}n` + `God made this paradise…`
    0x355307: 0x355310,   # `nP KÁ{4D}L` + `We never have to do…`
    0x355336: 0x355338,   # `O` + `If I can endure this…`
    0x35538F: 0x355390,   # `R` + `Few ships will travel…`
    0x3553D1: 0x3553D8,   # `k{dl}a{BR}{dl}'` + `I have brothers in a…`
    # Mundo 2.
    0x355462: 0x355470,   # `P ,:{ee}c{ee}g{6F}{ee}L C` + `Seiry{6B} is living in…`
    0x3554E5: 0x3554E8,   # `b{6F}{27}` + `Seiry{6B} is obsessed with…`
    0x355535: 0x355538,   # `{22}{26}O` + `Immerse it in the ocean…`
    0x355687: 0x355693,   # ` Y?I{26}I{24}{0C}.{BR}` + `That's correct.…`
}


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
    """(posición, largo, clase) por token.

    clase: "glifo", "texto" (espacio, `{BR}`, `{ESPERA}`, `{NOMBRE:xx}`), "abre" (el
    comando `14`) o "borde". En modo `dialogo` los comandos de eventos se leen con su
    largo (`COMANDOS_DIALOGO`, `COMANDOS_13`, SPEC 08): sus argumentos no son glifos.
    """
    if modo == "original":
        yield from _tokens_original(datos)
        return
    i = 0
    while i < len(datos):
        b = datos[i]
        if b < 0x20:
            if b == CONTROL_BR:
                yield i, 1, "texto"
                i += 1
                continue
            if b in CONTROLES_DOBLES and i + 1 < len(datos):
                arg = datos[i + 1]
                if b == CONTROL_NOMBRE or (b == CONTROL_CAJA and arg == 0x0E):
                    yield i, 2, "texto"
                    i += 2
                    continue
            largo = COMANDOS_DIALOGO.get(b, 1)
            if b == CONTROL_CAJA and i + 1 < len(datos):
                largo = COMANDOS_13.get(datos[i + 1], largo)
            largo = min(largo, len(datos) - i)
            yield i, largo, "abre" if b == CONTROL_TEXTO else "borde"
            i += largo
            continue
        if b in _GLIFOS_DIALOGO:
            yield i, 1, "glifo"
        else:
            yield i, 1, "texto" if b == _ESPACIO_DIALOGO else "borde"
        i += 1


def _primera_palabra(datos: bytes, tokens: list) -> int | None:
    """Posición de la primera palabra: `{NOMBRE:xx}` o 3 letras seguidas."""
    seguidas = 0
    for pos, largo, clase in tokens:
        if clase == "texto" and datos[pos] == CONTROL_NOMBRE:
            return pos
        if clase == "glifo" and datos[pos] in _LETRAS_DIALOGO:
            seguidas += 1
            if seguidas == _LETRAS_PALABRA:
                return pos - (_LETRAS_PALABRA - 1)
        else:
            seguidas = 0
    return None


def recortar_dialogo(datos: bytes, modo: str = "dialogo", off: int | None = None
                     ) -> tuple[int, int]:
    """(inicio, fin) del texto dentro de una cadena de diálogo (sin terminador).

    Recorta los bytes de borde (hex, `{FF}`, comandos de eventos) del principio y
    del final; el texto empieza y termina en un glifo, espacio, `{BR}`, `{ESPERA}` o
    `{NOMBRE:xx}`. Sin ningún glifo devuelve (0, 0): la cadena no se extrae.

    En modo `dialogo` (SPEC 08), antes del recorte:
    1. `INICIOS_TEXTO[off]` (si `off`, inicio de la cadena, está en la lista) fija
       el primer byte posible del texto;
    2. los comandos se leen con su largo (`_tokens_dialogo`);
    3. si hay un `14` antes de la primera palabra, el texto empieza tras el último.
    `modo` "original" aplica solo el recorte al banco 0x33, sin estas reglas.
    """
    base = 0
    if modo == "dialogo" and off is not None and off in INICIOS_TEXTO:
        base = INICIOS_TEXTO[off] - off
        if not 0 <= base < len(datos):
            raise ValueError(f"INICIOS_TEXTO[{fmt_off(off)}] fuera de la cadena")
    tramo = datos[base:]
    tokens = list(_tokens_dialogo(tramo, modo))
    if not any(clase == "glifo" for _, _, clase in tokens):
        return 0, 0
    desde = 0
    if modo == "dialogo":
        palabra = _primera_palabra(tramo, tokens)
        if palabra is not None:
            abre = [pos + largo for pos, largo, clase in tokens
                    if clase == "abre" and pos < palabra]
            if abre:
                desde = abre[-1]
    texto = [(pos, largo) for pos, largo, clase in tokens
             if clase in ("glifo", "texto") and pos >= desde]
    inicio = texto[0][0]
    fin = texto[-1][0] + texto[-1][1]
    return base + inicio, base + fin


def extraer_cadenas(base: bytes, region: dict) -> list[dict]:
    """Cadenas terminadas en el fin del modo de la región; clasifica `tipo` o `dudoso`.

    En modo diálogo, la entrada es solo el texto recortado (`recortar_dialogo`):
    `off` apunta a su primer byte y el bytecode de borde queda fuera.
    """
    modo = region["modo"]
    paso_fin = len(terminador(modo))
    entradas = []
    off = region["inicio"]
    while off < region["fin"]:
        fin = buscar_fin(base, off, region["fin"], modo)
        if fin < 0:
            break  # cola sin terminador: no es una cadena completa
        if fin > off:
            ini_texto, fin_texto = off, fin
            if modo in ("dialogo", "original"):
                ini, fin_rel = recortar_dialogo(base[off:fin], modo, off)
                ini_texto, fin_texto = off + ini, off + fin_rel
            en = decodificar(base[ini_texto:fin_texto], modo)
            if en.strip(" "):
                dudoso = not region.get("sin_dudoso") and es_dudoso(en)
                tipo = "dudoso" if dudoso else region["tipo"]
                entradas.append({"off": fmt_off(ini_texto), "tipo": tipo, "en": en, "es": ""})
        off = fin + paso_fin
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
    """Destino de una entrada de diálogo cuyo texto se acortó por `recortar_dialogo`.

    Si el texto nuevo es un tramo del de la `previa` (con `es`): empieza en
    `off + k` (k >= 0) y le faltan `k` bytes del principio y/o los del final, y el
    `es` empieza con exactamente ese prefijo y acaba con ese sufijo (en etiquetas),
    devuelve (`off` nuevo, `es` sin prefijo ni sufijo). Si no, None.
    """
    try:
        datos = codificar(previa["en"], "dialogo")
    except ValueError:
        return None
    off = int(previa["off"], 16)
    for k in range(len(datos)):
        nueva = nuevas_por_off.get(fmt_off(off + k))
        if nueva is None or nueva["tipo"] not in ("dialogo", "dudoso"):
            continue
        try:
            texto = codificar(nueva["en"], "dialogo")
        except ValueError:
            continue
        if len(texto) + k > len(datos) or len(texto) + k == len(datos) and k == 0:
            continue   # no es un tramo más corto
        if datos[k:k + len(texto)] != texto:
            continue
        prefijo = decodificar(datos[:k], "dialogo")
        sufijo = decodificar(datos[k + len(texto):], "dialogo")
        es = previa["es"]
        if (es.startswith(prefijo) and es.endswith(sufijo)
                and len(es) >= len(prefijo) + len(sufijo)):
            return nueva["off"], es[len(prefijo):len(es) - len(sufijo)]
        return None
    return None


def fusionar(nuevas: list[dict], previas: list[dict], huerfanas_previas: list[dict]
             ) -> tuple[list[dict], list[dict], list[dict], list[tuple[str, str]]]:
    """Conserva `es` por `off`.

    Devuelve (entradas, huérfanas, huérfanas_nuevas, migradas):
    - entradas: `nuevas` con el `es` recuperado de `previas` o, si no, de `huerfanas_previas`.
      Si el recorte del diálogo acortó el texto (prefijo y/o sufijo) y lo recortado
      coincide con el principio y el final del `es`, el `es` pasa al `off` nuevo sin
      eso (`migrar_recortada`); también si el `off` no cambió y solo se quitó sufijo.
    - huérfanas: entradas con `es` cuyo `off` ya no existe (las previas siguen ahí,
      salvo las que se recuperaron o migraron).
    - huérfanas_nuevas: las que quedaron huérfanas en esta ejecución (para avisar).
    - migradas: pares (`off` viejo, `off` nuevo) movidos en esta ejecución.
    """
    traducidas = {e["off"]: e for e in huerfanas_previas if e.get("es")}
    traducidas.update({e["off"]: e for e in previas if e.get("es")})
    nuevas_por_off = {e["off"]: e for e in nuevas}

    es_por_off = {}
    migradas = []
    # Primero las que conservan su `off` (y su texto, o solo perdieron sufijo).
    for off, previa in traducidas.items():
        nueva = nuevas_por_off.get(off)
        if nueva is None:
            continue
        es_por_off[off] = previa["es"]
        if nueva["en"] != previa.get("en", nueva["en"]):
            destino = migrar_recortada(previa, {off: nueva})
            if destino:
                es_por_off[off] = destino[1]
                migradas.append((off, off))
    for off, previa in traducidas.items():
        if off in nuevas_por_off:
            continue
        destino = migrar_recortada(previa, nuevas_por_off)
        if destino and destino[0] not in es_por_off:
            es_por_off[destino[0]] = destino[1]
            migradas.append((off, destino[0]))
    movidas = {viejo for viejo, nuevo in migradas if viejo != nuevo}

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
        destino = "recortado" if viejo == nuevo else f"movido a {nuevo}"
        print(f"MIGRADA: 'es' de {viejo} {destino} (sin el bytecode de borde)",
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
