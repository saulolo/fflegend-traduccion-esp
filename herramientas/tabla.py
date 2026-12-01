"""Tabla de caracteres: una fuente, dos codificaciones de 1 byte.

- menu:    byte = índice de tile.          Fin de cadena `FF`.
- dialogo: byte = índice de tile + 0x20.   Fin de cadena `00`.
           Bytes < 0x20 son códigos de control.

Formato del texto decodificado:
- Glifos conocidos: su carácter (también los acentos de `ACENTOS`).
- Ligaduras confirmadas: etiqueta con su par (`{if}`).
- Controles conocidos: etiqueta con nombre (`{BR}`, `{ESPERA}`, `{NOMBRE:03}`).
- Controles con subcódigo desconocido: hex entre llaves (`{13 15}`).
- Cualquier otro byte sin glifo: hex entre llaves (`{6A}`).
La decodificación es reversible: codificar(decodificar(b, m), m) == b.
"""

import re

FIN = {"menu": 0xFF, "dialogo": 0x00}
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

# Controles de diálogo (bytes < 0x20).
CONTROL_BR = 0x0D
CONTROL_CAJA = 0x13      # 13 xx: 13 0E = espera / caja nueva
CONTROL_NOMBRE = 0x19    # 19 xx: nombre de personaje xx
CONTROLES_DOBLES = (CONTROL_CAJA, CONTROL_NOMBRE)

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

# Byte de espacio por modo (relleno): D9 en menú, F9 en diálogo.
ESPACIO = {m: _GLIFO_A_TILE[" "] + d for m, d in DESPLAZAMIENTO.items()}
_ETIQUETA = re.compile(r"\{([^{}]*)\}")


def _modo(modo: str) -> None:
    if modo not in FIN:
        raise ValueError(f"modo desconocido: {modo!r} (use 'menu' o 'dialogo')")


def decodificar(datos: bytes, modo: str) -> str:
    _modo(modo)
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
    if contenido in _LIGADURA_A_TILE:
        return bytes([_LIGADURA_A_TILE[contenido] + DESPLAZAMIENTO[modo]])
    if modo == "dialogo":
        if contenido == "BR":
            return bytes([CONTROL_BR])
        if contenido == "ESPERA":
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
    desp = DESPLAZAMIENTO[modo]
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
        if c not in _GLIFO_A_TILE:
            raise ValueError(f"glifo desconocido {c!r} en {texto!r}")
        salida.append(_GLIFO_A_TILE[c] + desp)
        i += 1
    return bytes(salida)
