"""Parches BPS en Python puro: crear y aplicar (SPEC 10).

Formato (beat, «BPS1»):
    "BPS1"
    varint tamaño origen, varint tamaño destino, varint tamaño metadatos, metadatos UTF-8
    acciones: varint ((largo - 1) << 2 | acción)
        0 SourceRead   copia origen[pos_salida : +largo]
        1 TargetRead   siguen `largo` bytes literales
        2 SourceCopy   varint desplazamiento con signo, copia del origen desde un cursor propio
        3 TargetCopy   varint desplazamiento con signo, copia de la salida ya escrita
    pie: CRC32 LE del origen, del destino y del parche (todo lo anterior)

`crear_bps` solo emite SourceRead y TargetRead (cambios in situ); `aplicar_bps`
acepta las cuatro acciones, así que también lee parches hechos con otros programas.

Uso: python parche/bps.py <origen> <destino> <salida.bps>
"""
import struct
import sys
import zlib

MAGIA = b"BPS1"
SOURCE_READ, TARGET_READ, SOURCE_COPY, TARGET_COPY = range(4)
MIN_SOURCE_READ = 4  # tramos iguales más cortos van como literal (un SourceRead cuesta 1-2 B)


class BpsError(ValueError):
    """Parche BPS dañado o que no corresponde al origen."""


def crc32(datos: bytes) -> int:
    return zlib.crc32(datos) & 0xFFFFFFFF


def _varint(n: int) -> bytes:
    out = bytearray()
    while True:
        x = n & 0x7F
        n >>= 7
        if n == 0:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        n -= 1


def _leer_varint(datos: bytes, pos: int) -> tuple[int, int]:
    valor, shift = 0, 1
    while True:
        if pos >= len(datos):
            raise BpsError("parche BPS truncado")
        x = datos[pos]
        pos += 1
        valor += (x & 0x7F) * shift
        if x & 0x80:
            return valor, pos
        shift <<= 7
        valor += shift


def _accion(salida: bytearray, tipo: int, largo: int) -> None:
    salida += _varint(((largo - 1) << 2) | tipo)


def crear_bps(origen: bytes, destino: bytes, metadatos: str = "") -> bytes:
    """Parche BPS que convierte `origen` en `destino` (SourceRead / TargetRead)."""
    meta = metadatos.encode("utf-8")
    out = bytearray(MAGIA)
    out += _varint(len(origen)) + _varint(len(destino)) + _varint(len(meta)) + meta
    n, comun = len(destino), min(len(origen), len(destino))
    i = literal = 0  # `literal`: inicio del tramo distinto pendiente
    while i < n:
        j = i
        while j < comun and origen[j] == destino[j]:
            j += 1
        if j - i >= MIN_SOURCE_READ:
            if i > literal:
                _accion(out, TARGET_READ, i - literal)
                out += destino[literal:i]
            _accion(out, SOURCE_READ, j - i)
            i = literal = j
        else:
            i = max(j, i + 1)
    if n > literal:
        _accion(out, TARGET_READ, n - literal)
        out += destino[literal:]
    out += struct.pack("<II", crc32(origen), crc32(destino))
    out += struct.pack("<I", crc32(out))
    return bytes(out)


def leer_cabecera(parche: bytes) -> dict:
    """Tamaños, metadatos y CRC32 del parche (sin aplicarlo)."""
    if len(parche) < 4 + 3 + 12 or parche[:4] != MAGIA:
        raise BpsError("el archivo no es un parche BPS")
    tam_origen, pos = _leer_varint(parche, 4)
    tam_destino, pos = _leer_varint(parche, pos)
    tam_meta, pos = _leer_varint(parche, pos)
    meta = parche[pos:pos + tam_meta].decode("utf-8", errors="replace")
    crc_origen, crc_destino, crc_parche = struct.unpack_from("<III", parche, len(parche) - 12)
    return {"tam_origen": tam_origen, "tam_destino": tam_destino, "metadatos": meta,
            "inicio": pos + tam_meta, "crc_origen": crc_origen,
            "crc_destino": crc_destino, "crc_parche": crc_parche}


def aplicar_bps(origen: bytes, parche: bytes) -> bytes:
    """Aplica `parche` a `origen`. Lanza BpsError si algo no cuadra."""
    cab = leer_cabecera(parche)
    if crc32(parche[:-4]) != cab["crc_parche"]:
        raise BpsError("el parche BPS está dañado (CRC32 del parche)")
    if len(origen) != cab["tam_origen"] or crc32(origen) != cab["crc_origen"]:
        raise BpsError("el archivo de origen no corresponde a este parche")
    salida = bytearray()
    fin = len(parche) - 12
    pos = cab["inicio"]
    cursor_origen = cursor_destino = 0
    while pos < fin:
        dato, pos = _leer_varint(parche, pos)
        tipo, largo = dato & 3, (dato >> 2) + 1
        if tipo == SOURCE_READ:
            inicio = len(salida)
            if inicio + largo > len(origen):
                raise BpsError("parche BPS dañado: SourceRead fuera del origen")
            salida += origen[inicio:inicio + largo]
        elif tipo == TARGET_READ:
            if pos + largo > fin:
                raise BpsError("parche BPS truncado")
            salida += parche[pos:pos + largo]
            pos += largo
        else:
            rel, pos = _leer_varint(parche, pos)
            rel = -(rel >> 1) if rel & 1 else rel >> 1
            if tipo == SOURCE_COPY:
                cursor_origen += rel
                if cursor_origen < 0 or cursor_origen + largo > len(origen):
                    raise BpsError("parche BPS dañado: SourceCopy fuera del origen")
                salida += origen[cursor_origen:cursor_origen + largo]
                cursor_origen += largo
            else:
                cursor_destino += rel
                if cursor_destino < 0 or cursor_destino >= len(salida):
                    raise BpsError("parche BPS dañado: TargetCopy fuera de la salida")
                for _ in range(largo):  # byte a byte: puede solaparse con lo que escribe
                    salida.append(salida[cursor_destino])
                    cursor_destino += 1
        if len(salida) > cab["tam_destino"]:
            raise BpsError("parche BPS dañado: la salida supera el tamaño declarado")
    if len(salida) != cab["tam_destino"] or crc32(salida) != cab["crc_destino"]:
        raise BpsError("el resultado no coincide con el esperado (CRC32 del destino)")
    return bytes(salida)


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print("Uso: python parche/bps.py <origen> <destino> <salida.bps>")
        return 2
    origen = open(argv[1], "rb").read()
    destino = open(argv[2], "rb").read()
    parche = crear_bps(origen, destino)
    ok = aplicar_bps(origen, parche) == destino
    with open(argv[3], "wb") as f:
        f.write(parche)
    print(f"{argv[3]}: {len(parche):,} B -> {'OK' if ok else 'FALLO'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
