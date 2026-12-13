"""Tabla de caracteres: tres codificaciones de 1 byte.

- menu:     byte = índice de tile.          Fin de cadena `FF`.
- dialogo:  byte = índice de tile + 0x20.   Fin de cadena `00`.
            Bytes < 0x20 son códigos de control.
- original: banco `0x33` (guion y nombres del juego de Game Boy, modo `ORIGINAL`).
            Tabla propia (`GLIFOS_ORIGINAL`), espacio `FF`, fin `00`.
            Sin ligaduras ni acentos (su fuente no está localizada).
- mapa:     byte bajo de un mapa de tiles (prólogo `0x28D330`): índices de menú,
            pero el espacio es el tile `00` (no `D9`) y los acentos van en los tiles
            libres de la fuente del prólogo (`ACENTOS_MAPA`). Sin ligaduras ni
            terminador.
- titulo:   byte bajo de las tiras de mapa del título (`0x2F7F08`): índice en su
            juego de 39 glifos de 1 tile (`GLIFOS_TITULO`, `0x2F7A28`). Espacio `05`.
- galeria:  byte bajo del mapa de la pantalla final de guardar la galería
            (`0x2F320A`): índice en su fuente de 41 tiles (`GLIFOS_GALERIA`,
            `0x2F2CEA`). Espacio `00`; solo minúsculas, `Y T L , . '` y los acentos
            de `ACENTOS_GALERIA`.
- palabra:  mensajes de combate de v1.2 (`0x385010`, SPEC 08): palabras de 16 bits LE,
            valor = tile de menú × 2 (`a` = `5C 00`, espacio `B2 01`). Fin `FF FF`.
            Mismos glifos, ligaduras y acentos que el menú; una palabra que no es un
            tile par (< 0x200) va como hex de 4 cifras (`{FFFE}`).

Formato del texto decodificado:
- Glifos conocidos: su carácter (también los acentos de `ACENTOS`).
- Ligaduras confirmadas: etiqueta con su par (`{if}`).
- Controles conocidos: etiqueta con nombre (`{BR}`, `{ESPERA}`, `{NOMBRE:03}`).
- Controles con subcódigo desconocido: hex entre llaves (`{13 15}`).
- Cualquier otro byte sin glifo: hex entre llaves (`{6A}`).
La decodificación es reversible: codificar(decodificar(b, m), m) == b.
"""

import re

# `palabra`: el terminador es la palabra `FF FF` (ver `terminador`).
FIN = {"menu": 0xFF, "dialogo": 0x00, "original": 0x00, "mapa": None, "titulo": None,
       "galeria": None, "palabra": 0xFF}
# Solo los modos que comparten la fuente de tiles (menu/dialogo).
DESPLAZAMIENTO = {"menu": 0x00, "dialogo": 0x20}

# Glifos por índice de tile (codificación menú).
GLIFOS: dict[int, str] = {}
# Dígitos en 0xBB-0xC4 (confirmado con el volcado de VRAM, SPEC 05). 0x00-0x09 son
# ligaduras de v1.2 (p. ej. 0x09 en `A{09}atross`), no dígitos.
GLIFOS.update({0xBB + i: chr(ord("0") + i) for i in range(10)})
GLIFOS.update({0x0A + i: chr(ord("A") + i) for i in range(26)})
GLIFOS.update({0x2E + i: chr(ord("a") + i) for i in range(26)})
GLIFOS.update({
    0xD9: " ",
    0x27: ",",
    0x28: "'",
    0x2A: ".",
    0x2B: "-",
    0x4C: "?",
    0x4D: "!",
    0x4E: ":",
})
# Sin confirmar (quedan en hex): 0x26 '…'.

# Ligaduras de v1.2 (tile -> par). Solo las confirmadas con la fuente (`0x390080`,
# SPEC 05): el tile contiene las dos letras completas y todos sus usos en objetos,
# descripciones y monstruos forman palabras reales. Se escriben como etiqueta con
# nombre (`{if}`), nunca como letras sueltas, para mantener la reversibilidad.
# El nombre distingue mayúsculas: `{ff}` es la ligadura, `{FF}` el byte hex.
# Quedan en hex los tiles que parten una letra entre dos tiles (p. ej. `{51}{7E}`
# = `and`, `{60}{8A}` = `gon`, `{87}{90}{8A}` = `oison`), los iconos y los dudosos.
LIGADURAS: dict[int, str] = {
    0x00: "fl",   # Spray {fl}u{id}
    0x01: "dl",   # F{id}{dl}{er}
    0x02: "ee",   # Qu{ee}, N{ee}dle
    0x05: "te",   # S{te}gosaurus
    0x09: "lb",   # A{lb}atross
    0x50: "al",   # He{al}Sta{ff}, Cor{al}
    0x53: "ar",   # D{ar}kness
    0x54: "at",   # De{at}h
    0x57: "es",   # reviv{es}
    0x58: "or",   # Sw{or}d
    0x5A: "ch",   # LifeLee{ch}
    0x5B: "d.",   # Longsw{d.}
    0x5C: "ei",   # for{ei}gn, S{ei}ryū
    0x5D: "el",   # Shi{el}d, H{el}m
    0x5E: "er",   # Dagg{er}
    0x5F: "ff",   # Sta{ff}
    0x62: "hi",   # S{hi}eld
    0x63: "hl",   # S{hl}{d.}, Matc{hl}ock
    0x65: "hr",   # Mit{hr}il
    0x66: "ht",   # Lig{ht}saber
    0x67: "ck",   # atta{ck}s
    0x68: "ib",   # Excal{ib}ur
    0x69: "ic",   # Mag{ic}
    0x6A: "if",   # Cruc{if}ix
    0x6B: "ig",   # T{ig}erKey
    0x6C: "ry",   # F{ry}ingPan, Sei{ry}ū
    0x6D: "in",   # Cha{in}saw
    0x6F: "ir",   # F{ir}eBook
    0x70: "is",   # Aeg{is}
    0x71: "it",   # w{it}h
    0x72: "iz",   # W{iz}ard
    0x73: "k.",   # BodyAt{k.}
    0x74: "Ki",   # {Ki}ngSword, Ogre{Ki}ller
    0x77: "ac",   # DeathM{ac}hine
    0x78: "la",   # SunB{la}de
    0x79: "le",   # Battle, BeamRif{le}
    0x7A: "li",   # B{li}zzard
    0x7B: "ll",   # Ki{ll}er
    0x7C: "lo",   # B{lo}od
    0x7F: "ro",   # Eyed{ro}ps
    0x80: "ne",   # Masamu{ne}
    0x85: "id",   # flu{id}
    0x87: "oi",   # P{oi}sonous
    0x89: "ol",   # G{ol}d
    0x8C: "ra",   # IceB{ra}nd
    0x8D: "ri",   # Surp{ri}se
    0x8E: "ia",   # G{ia}nt
    0x8F: "si",   # P{si}Dagger
    0x91: "st",   # mon{st}ers
    0x92: "t.",   # GoldGn{t.}
    0x93: "ta",   # MagicS{ta}ff
    0x94: "Th",   # {Th}underAxe
    0x95: "ti",   # An{ti}dote
    0x97: "tt",   # Ba{tt}le
    0x98: "ty",   # 2Swd.S{ty}le
    0x9D: "re",   # T{re}atment
    0x9F: "ji",   # Gen{ji}
    0xA0: "il",   # Ag{il}., Ma{il}
    0xA2: "bi",   # Mo{bi}le
}

# Acentos y signos del español (glifo -> tile libre). Elegidos con
# `herramientas/censo_tiles.py` (SPEC 05): ningún objeto, descripción, monstruo ni
# texto de diálogo usa el tile, ni aparece en pantalla en los states de diálogo,
# menú, combate y estado, y su byte de diálogo no es `FE`/`FF` (tile <= 0xDD).
# Hay 12 tiles libres: `ü`, `Ñ` e `Í` quedan fuera (se escriben `u`, `N`, `I`).
# Los tiles sin uso como bytecode van a las minúsculas (decodificación más limpia).
ACENTOS: dict[str, int] = {
    "é": 0xB8, "á": 0xC5, "ó": 0xC7, "í": 0xCD, "ú": 0xD4, "ñ": 0xBA,
    "¿": 0x24, "¡": 0x7D,
    "É": 0xCC, "Á": 0xD3, "Ó": 0x25, "Ú": 0xCB,
}

# Acentos del prólogo (glifo -> tile de su fuente, `0x28C830`, 88 tiles). Tiles vacíos
# (todo 0) de esa fuente que no aparecen en pantalla en los states donde está cargada
# (`prologo`, `chara_select`), SPEC 06. `¿` y `Ó` usan el mismo tile que en menú.
# Quedan libres `2B` (`-`, vacío en esta fuente), `2C` y `2D`.
ACENTOS_MAPA: dict[str, int] = {
    "é": 0x01, "á": 0x02, "ó": 0x03, "í": 0x04, "ú": 0x05, "ñ": 0x06,
    "¿": 0x24, "¡": 0x07,
    "É": 0x08, "Á": 0x09, "Ó": 0x25, "Ú": 0x29,
}
assert set(ACENTOS_MAPA) == set(ACENTOS), "el prólogo debe tener los mismos acentos que menú"
assert len(set(ACENTOS_MAPA.values())) == len(ACENTOS_MAPA), "dos acentos en el mismo tile"
assert not set(ACENTOS_MAPA.values()) & set(GLIFOS), "acento del prólogo en tile de glifo"
_ACENTO_MAPA_POR_TILE = {t: c for c, t in ACENTOS_MAPA.items()}

# Controles de diálogo (bytes < 0x20).
CONTROL_BR = 0x0D
CONTROL_CAJA = 0x13      # 13 xx: 13 0E = espera / caja nueva
CONTROL_NOMBRE = 0x19    # 19 xx: nombre de personaje xx
CONTROLES_DOBLES = (CONTROL_CAJA, CONTROL_NOMBRE)

# Bytecode de eventos pegado al texto de los diálogos (SPEC 08, `censo_bytecode.py`):
# byte de comando -> largo total en bytes. Solo sirve para recortar el borde de las
# entradas de diálogo (`recortar_dialogo`); `decodificar` no lo usa.
# - `01 xx yy` y `11 xx yy`: 3 B (`…seawater.` `11 30 B1`; `Blue Orb` `01 09 16`).
# - `02 xx yy`: 3 B (`a rock` `02 09 0D`).
# - `16 xx`: 2 B. `13 xx`, `19 xx`: 2 B (los de `decodificar`). `14`, `1A`: 1 B.
# El `14` abre el texto con hablante (`{14}Genbu:`).
COMANDOS_DIALOGO: dict[int, int] = {
    0x01: 3, 0x02: 3, 0x11: 3, 0x13: 2, 0x14: 1, 0x16: 2, 0x19: 2, 0x1A: 1,
}
# `13 xx` con argumentos: subcódigo -> largo total (`13 11 30 35`, `13 01 08 87`).
COMANDOS_13: dict[int, int] = {0x01: 4, 0x11: 4}
CONTROL_TEXTO = 0x14     # `14`: el texto empieza tras él

_GLIFO_A_TILE = {c: t for t, c in GLIFOS.items()}
_LIGADURA_A_TILE = {par: t for t, par in LIGADURAS.items()}
assert len(_LIGADURA_A_TILE) == len(LIGADURAS), "ligaduras con nombre repetido"
assert not set(LIGADURAS) & set(GLIFOS), "un tile no puede ser glifo y ligadura"
assert not set(ACENTOS.values()) & (set(GLIFOS) | set(LIGADURAS)), "acento en tile ocupado"
assert len(set(ACENTOS.values())) == len(ACENTOS), "dos acentos en el mismo tile"
# Los acentos son glifos normales: `codificar("Poción")` usa el tile de `ó` y
# `decodificar` lo devuelve como `ó`. Sus tiles se dibujan con `fuente.py`.
_ACENTO_POR_TILE = {t: c for c, t in ACENTOS.items()}
_GLIFO_A_TILE.update(ACENTOS)

# Codificación del banco `0x33` (modo `original`), byte -> glifo. Confirmada (SPEC 06)
# comparando frases que se repiten en los diálogos del banco `0x35`
# (`This is the Hero's Town`, `Hey! Who are you?`, `Zeke‥6F 24-2-12`).
# Sin confirmar (quedan en hex): `C2` (= `{46}` del diálogo, ¿`‥`?), `C5` (¿comilla?),
# `E5` (`Human{E5}M`), `DA`/`DB`/`E3`/`E4` (¿ligaduras?, `Mithr{DA}`, `Seiry{E4}`)
# y `0A` (salto en el prólogo, icono en los nombres).
GLIFOS_ORIGINAL: dict[int, str] = {}
GLIFOS_ORIGINAL.update({0x80 + i: chr(ord("0") + i) for i in range(10)})
GLIFOS_ORIGINAL.update({0x8A + i: chr(ord("A") + i) for i in range(26)})
GLIFOS_ORIGINAL.update({0xA8 + i: chr(ord("a") + i) for i in range(26)})
GLIFOS_ORIGINAL.update({
    0xFF: " ",
    0xC3: ",",
    0xC4: "'",
    0xC6: ".",
    0xC7: "-",
    0xC9: "?",
    0xCA: "!",
    0xCB: ":",
})
_GLIFO_A_BYTE_ORIGINAL = {c: b for b, c in GLIFOS_ORIGINAL.items()}
assert len(_GLIFO_A_BYTE_ORIGINAL) == len(GLIFOS_ORIGINAL), "glifo original repetido"
assert not set(GLIFOS_ORIGINAL) & {0x00, CONTROL_BR, CONTROL_NOMBRE}, "glifo en byte de control"

# Byte de espacio por modo (relleno): D9 en menú, F9 en diálogo, FF en original.
ESPACIO = {m: _GLIFO_A_TILE[" "] + d for m, d in DESPLAZAMIENTO.items()}
ESPACIO["original"] = _GLIFO_A_BYTE_ORIGINAL[" "]
# Mapa de tiles: el tile 00 (ligadura `fl` en la fuente de menú) es el vacío.
ESPACIO["mapa"] = 0x00

# Título (SPEC 06): juego de glifos propio de 1 tile en `0x2F7A28` (índice -> glifo),
# leído en las tiras `START`/`CONTINUE`/`ORIGINAL`/©/`PUSH ANY BUTTON`. `14` es `O` y
# también el `0` de `2002`; `1D` es otra coma (la de `CO.,LTD.`), queda en hex. Los
# índices `00`-`04`, `06`-`0A`, `0C`, `0D` son kana del título japonés sin uso.
GLIFOS_TITULO: dict[int, str] = {
    0x05: " ", 0x0B: "G", 0x0E: "©", 0x0F: "1", 0x10: "9", 0x11: "8", 0x12: ",",
    0x13: "2", 0x14: "O", 0x15: "S", 0x16: "Q", 0x17: "U", 0x18: "A", 0x19: "R",
    0x1A: "E", 0x1B: "C", 0x1C: ".", 0x1E: "L", 0x1F: "T", 0x20: "D", 0x21: "I",
    0x22: "N", 0x23: "B", 0x24: "Y", 0x25: "P", 0x26: "H",
}
# Acentos del título: glifos dibujados en `graficos/titulo_*.txt` sobre kana libres.
ACENTOS_TITULO: dict[str, int] = {"Ó": 0x00}
assert not set(ACENTOS_TITULO.values()) & set(GLIFOS_TITULO), "acento del título en tile ocupado"
_GLIFO_A_INDICE_TITULO = {c: i for i, c in GLIFOS_TITULO.items()}
_GLIFO_A_INDICE_TITULO.update(ACENTOS_TITULO)
_GLIFO_TITULO_POR_INDICE = {**GLIFOS_TITULO, **{i: c for c, i in ACENTOS_TITULO.items()}}
ESPACIO["titulo"] = _GLIFO_A_INDICE_TITULO[" "]

# Pantalla final de guardar la galería (`You can save your monster gallery data here.`):
# fuente propia de 41 tiles 4bpp (`0x2F2CEA`, tinta `2`, sombra `1`; la carga el código
# de `0x3C3913`) y mapa de 28 × 18 en `0x2F320A`. `00` vacío, `01`-`1A` `a`-`z`; de las
# mayúsculas solo hay `Y T L`. `21`-`28` son kana del japonés sin uso.
GLIFOS_GALERIA: dict[int, str] = {0x00: " ", **{i: chr(0x60 + i) for i in range(1, 27)},
                                  0x1B: "Y", 0x1C: "T", 0x1D: "L", 0x1E: ",", 0x1F: ".",
                                  0x20: "'"}
# Acentos: glifos dibujados en `graficos/galeria_*.txt` sobre kana libres.
ACENTOS_GALERIA: dict[str, int] = {"á": 0x21, "í": 0x22}
assert not set(ACENTOS_GALERIA.values()) & set(GLIFOS_GALERIA), "acento de la galería en tile ocupado"
_GLIFO_A_INDICE_GALERIA = {c: i for i, c in GLIFOS_GALERIA.items()}
_GLIFO_A_INDICE_GALERIA.update(ACENTOS_GALERIA)
_GLIFO_GALERIA_POR_INDICE = {**GLIFOS_GALERIA, **{i: c for c, i in ACENTOS_GALERIA.items()}}
ESPACIO["galeria"] = _GLIFO_A_INDICE_GALERIA[" "]

# Modos de 1 tile por glifo con tabla propia: (glifo -> índice, índice -> glifo, ayuda).
_TABLAS_PROPIAS = {
    "titulo": (_GLIFO_A_INDICE_TITULO, _GLIFO_TITULO_POR_INDICE,
               "el título solo tiene A-E G H I L N-U Y, 1 2 8 9 © , . Ó"),
    "galeria": (_GLIFO_A_INDICE_GALERIA, _GLIFO_GALERIA_POR_INDICE,
                "la galería solo tiene a-z, Y T L , . ' á í"),
}


def relleno(modo: str) -> bytes:
    """Bytes de un espacio en el modo (dos en `palabra`)."""
    if modo == "palabra":
        return (ESPACIO["menu"] * 2).to_bytes(2, "little")
    return bytes([ESPACIO[modo]])


def terminador(modo: str) -> bytes:
    """Bytes del fin de cadena del modo (`FF FF` en `palabra`)."""
    return bytes([FIN[modo]]) * (2 if modo == "palabra" else 1)


def buscar_fin(datos: bytes, desde: int, hasta: int, modo: str) -> int:
    """Posición del terminador del modo en `datos[desde:hasta]` (alineado a 2 en
    `palabra`, contando desde `desde`), o -1."""
    fin = terminador(modo)
    if modo != "palabra":
        return datos.find(fin, desde, hasta)
    for i in range(desde, hasta - 1, 2):
        if datos[i:i + 2] == fin:
            return i
    return -1
_ETIQUETA = re.compile(r"\{([^{}]*)\}")


def _modo(modo: str) -> None:
    if modo not in FIN:
        raise ValueError(f"modo desconocido: {modo!r} "
                         "(use 'menu', 'dialogo', 'original', 'mapa', 'titulo', 'galeria' o 'palabra')")


def _decodificar_propia(datos: bytes, modo: str) -> str:
    por_indice = _TABLAS_PROPIAS[modo][1]
    return "".join(por_indice.get(b, f"{{{b:02X}}}") for b in datos)


def _codificar_propia(texto: str, modo: str) -> bytes:
    a_indice, _, ayuda = _TABLAS_PROPIAS[modo]
    salida = bytearray()
    i = 0
    while i < len(texto):
        if texto[i] == "{":
            m = _ETIQUETA.match(texto, i)
            if not m or not re.fullmatch(r"(?:[0-9A-Fa-f]{2} )*[0-9A-Fa-f]{2}", m.group(1)):
                raise ValueError(f"etiqueta desconocida en modo {modo}: {texto!r}")
            salida += bytes(int(t, 16) for t in m.group(1).split(" "))
            i = m.end()
            continue
        if texto[i] not in a_indice:
            raise ValueError(f"glifo desconocido {texto[i]!r} en {texto!r} ({ayuda})")
        salida.append(a_indice[texto[i]])
        i += 1
    return bytes(salida)


def _decodificar_mapa(datos: bytes) -> str:
    """Como menú, pero `00` = espacio, acentos de `ACENTOS_MAPA`, sin ligaduras.

    `D9` y los tiles de acento de menú salen en hex, para ser reversible.
    """
    partes = []
    for b in datos:
        if b == ESPACIO["mapa"]:
            partes.append(" ")
        elif b in _ACENTO_MAPA_POR_TILE:
            partes.append(_ACENTO_MAPA_POR_TILE[b])
        elif b in GLIFOS and b != ESPACIO["menu"]:
            partes.append(GLIFOS[b])
        else:
            partes.append(f"{{{b:02X}}}")
    return "".join(partes)


def _codificar_mapa(texto: str) -> bytes:
    salida = bytearray()
    i = 0
    while i < len(texto):
        m = _ETIQUETA.match(texto, i) if texto[i] == "{" else None
        if texto[i] == "{" and not m:
            raise ValueError(f"llave sin cerrar en la posición {i}: {texto!r}")
        trozo = m.group(0) if m else texto[i]
        if trozo == " ":
            salida.append(ESPACIO["mapa"])
        elif trozo in ACENTOS_MAPA:
            salida.append(ACENTOS_MAPA[trozo])
        elif m:
            contenido = m.group(1)
            if not re.fullmatch(r"(?:[0-9A-Fa-f]{2} )*[0-9A-Fa-f]{2}", contenido):
                raise ValueError(f"etiqueta desconocida en modo mapa: {trozo} en {texto!r}")
            salida += bytes(int(t, 16) for t in contenido.split(" "))
        else:
            if trozo not in GLIFOS.values():
                raise ValueError(f"glifo desconocido {trozo!r} en {texto!r}")
            salida.append(_GLIFO_A_TILE[trozo])
        i = m.end() if m else i + 1
    return bytes(salida)


def _decodificar_original(datos: bytes) -> str:
    """Banco `0x33`: `0D` = `{BR}`, `19 xx` = `{NOMBRE:xx}`; el resto de controles en hex.

    `13` no se agrupa con el byte siguiente (aquí va seguido de `0D`, `01`, `15`…):
    así un `{BR}` nunca queda oculto dentro de un control.
    """
    partes = []
    i = 0
    while i < len(datos):
        b = datos[i]
        if b == CONTROL_BR:
            partes.append("{BR}")
        elif b == CONTROL_NOMBRE and i + 1 < len(datos):
            partes.append(f"{{NOMBRE:{datos[i + 1]:02X}}}")
            i += 1
        elif b in GLIFOS_ORIGINAL:
            partes.append(GLIFOS_ORIGINAL[b])
        else:
            partes.append(f"{{{b:02X}}}")
        i += 1
    return "".join(partes)


_PALABRA_HEX = re.compile(r"\{([0-9A-Fa-f]{4})\}")


def _decodificar_palabra(datos: bytes) -> str:
    if len(datos) % 2:
        raise ValueError(f"modo palabra: largo impar ({len(datos)} bytes)")
    partes = []
    for i in range(0, len(datos), 2):
        w = datos[i] | datos[i + 1] << 8
        if w % 2 == 0 and w < 0x200:
            partes.append(decodificar(bytes([w // 2]), "menu"))
        else:
            partes.append(f"{{{w:04X}}}")
    return "".join(partes)


def _codificar_palabra(texto: str) -> bytes:
    salida = bytearray()
    pos = 0
    for m in list(_PALABRA_HEX.finditer(texto)) + [None]:
        tramo = texto[pos:m.start() if m else len(texto)]
        for t in codificar(tramo, "menu"):
            salida += (t * 2).to_bytes(2, "little")
        if m:
            salida += int(m.group(1), 16).to_bytes(2, "little")
            pos = m.end()
    return bytes(salida)


def decodificar(datos: bytes, modo: str) -> str:
    _modo(modo)
    if modo == "original":
        return _decodificar_original(datos)
    if modo == "mapa":
        return _decodificar_mapa(datos)
    if modo in _TABLAS_PROPIAS:
        return _decodificar_propia(datos, modo)
    if modo == "palabra":
        return _decodificar_palabra(datos)
    desp = DESPLAZAMIENTO[modo]
    partes = []
    i = 0
    while i < len(datos):
        b = datos[i]
        if modo == "dialogo" and b < 0x20:
            if b == CONTROL_BR:
                partes.append("{BR}")
            elif b in CONTROLES_DOBLES and i + 1 < len(datos):
                arg = datos[i + 1]
                if b == CONTROL_CAJA and arg == 0x0E:
                    partes.append("{ESPERA}")
                elif b == CONTROL_NOMBRE:
                    partes.append(f"{{NOMBRE:{arg:02X}}}")
                else:
                    partes.append(f"{{{b:02X} {arg:02X}}}")
                i += 1
            else:
                partes.append(f"{{{b:02X}}}")
        else:
            tile = b - desp
            if tile in LIGADURAS:
                partes.append(f"{{{LIGADURAS[tile]}}}")
            elif tile in GLIFOS:
                partes.append(GLIFOS[tile])
            elif tile in _ACENTO_POR_TILE:
                partes.append(_ACENTO_POR_TILE[tile])
            else:
                partes.append(f"{{{b:02X}}}")
        i += 1
    return "".join(partes)


def _etiqueta_a_bytes(contenido: str, modo: str) -> bytes:
    if modo != "original" and contenido in _LIGADURA_A_TILE:
        return bytes([_LIGADURA_A_TILE[contenido] + DESPLAZAMIENTO[modo]])
    if modo in ("dialogo", "original"):
        if contenido == "BR":
            return bytes([CONTROL_BR])
        if contenido == "ESPERA" and modo == "dialogo":
            return bytes([CONTROL_CAJA, 0x0E])
        m = re.fullmatch(r"NOMBRE:([0-9A-Fa-f]{2})", contenido)
        if m:
            return bytes([CONTROL_NOMBRE, int(m.group(1), 16)])
    tokens = contenido.split(" ")
    if not tokens or not all(re.fullmatch(r"[0-9A-Fa-f]{2}", t) for t in tokens):
        raise ValueError(f"etiqueta desconocida en modo {modo}: {{{contenido}}}")
    return bytes(int(t, 16) for t in tokens)


def codificar(texto: str, modo: str) -> bytes:
    """Texto -> bytes (sin terminador). ValueError ante glifo o etiqueta desconocidos."""
    _modo(modo)
    if modo == "mapa":
        return _codificar_mapa(texto)
    if modo in _TABLAS_PROPIAS:
        return _codificar_propia(texto, modo)
    if modo == "palabra":
        return _codificar_palabra(texto)
    if modo == "original":
        glifos, desp = _GLIFO_A_BYTE_ORIGINAL, 0
    else:
        glifos, desp = _GLIFO_A_TILE, DESPLAZAMIENTO[modo]
    salida = bytearray()
    i = 0
    while i < len(texto):
        if texto[i] == "{":
            m = _ETIQUETA.match(texto, i)
            if not m:
                raise ValueError(f"llave sin cerrar en la posición {i}: {texto!r}")
            salida += _etiqueta_a_bytes(m.group(1), modo)
            i = m.end()
            continue
        c = texto[i]
        if c not in glifos:
            raise ValueError(f"glifo desconocido {c!r} en {texto!r}")
        salida.append(glifos[c] + desp)
        i += 1
    return bytes(salida)
