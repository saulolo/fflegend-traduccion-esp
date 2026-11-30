"""Tabla de caracteres: una fuente, dos codificaciones de 1 byte.

- menu:    byte = índice de tile.          Fin de cadena `FF`.
- dialogo: byte = índice de tile + 0x20.   Fin de cadena `00`.
           Bytes < 0x20 son códigos de control.

Formato del texto decodificado:
- Glifos conocidos: su carácter.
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
GLIFOS.update({0x00 + i: chr(ord("0") + i) for i in range(10)})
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

# Ligaduras de 2 letras de v1.2 (tile -> par). Solo las confirmadas con la fuente.
# Vacío hasta localizar la fuente: mapear un par rompería la reversibilidad si el
# mismo par también aparece escrito con dos tiles.
LIGADURAS: dict[int, str] = {}

# Controles de diálogo (bytes < 0x20).
CONTROL_BR = 0x0D
CONTROL_CAJA = 0x13      # 13 xx: 13 0E = espera / caja nueva
CONTROL_NOMBRE = 0x19    # 19 xx: nombre de personaje xx
CONTROLES_DOBLES = (CONTROL_CAJA, CONTROL_NOMBRE)

_GLIFO_A_TILE = {c: t for t, c in GLIFOS.items()}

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
                partes.append(LIGADURAS[tile])
            elif tile in GLIFOS:
                partes.append(GLIFOS[tile])
            else:
                partes.append(f"{{{b:02X}}}")
        i += 1
    return "".join(partes)


def _etiqueta_a_bytes(contenido: str, modo: str) -> bytes:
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
