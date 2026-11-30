"""Carga la base de trabajo: JP [!] + tsaga12.ips (v1.2) aplicado en memoria.

Solo lee archivos de `original/`; nunca escribe en disco.
"""

import zlib
from pathlib import Path

RUTA_JP = Path("original/jp/Makai Toushi Sa-Ga (J) [!].wsc")
RUTA_IPS = Path("original/parche_ing/tsaga12.ips")
CRC_JP = 0x1B6F5F30
CRC_BASE = 0xA4308378


class RomError(Exception):
    """ROM o parche ausentes, corruptos o con CRC32 inesperado."""


def crc32(datos: bytes) -> int:
    return zlib.crc32(datos) & 0xFFFFFFFF


def aplicar_ips(rom: bytes, ips: bytes) -> bytes:
    """Aplica un parche IPS (con RLE y truncado opcional) y devuelve la ROM nueva."""
    if ips[:5] != b"PATCH":
        raise RomError("el parche no es IPS (falta cabecera 'PATCH')")
    salida = bytearray(rom)
    pos = 5
    while True:
        if pos + 3 > len(ips):
            raise RomError("IPS truncado: falta 'EOF'")
        if ips[pos:pos + 3] == b"EOF":
            pos += 3
            break
        if pos + 5 > len(ips):
            raise RomError(f"IPS truncado en el registro de 0x{pos:X}")
        destino = int.from_bytes(ips[pos:pos + 3], "big")
        tam = int.from_bytes(ips[pos + 3:pos + 5], "big")
        pos += 5
        if tam == 0:  # RLE
            if pos + 3 > len(ips):
                raise RomError(f"IPS truncado en el RLE de 0x{pos:X}")
            tam = int.from_bytes(ips[pos:pos + 2], "big")
            datos = ips[pos + 2:pos + 3] * tam
            pos += 3
        else:
            datos = ips[pos:pos + tam]
            if len(datos) != tam:
                raise RomError(f"IPS truncado en los datos de 0x{pos:X}")
            pos += tam
        fin = destino + tam
        if fin > len(salida):
            salida.extend(b"\x00" * (fin - len(salida)))
        salida[destino:fin] = datos
    if pos + 3 <= len(ips):  # extensión: truncado
        del salida[int.from_bytes(ips[pos:pos + 3], "big"):]
    return bytes(salida)


def cargar_base(ruta_jp: Path = RUTA_JP, ruta_ips: Path = RUTA_IPS) -> bytes:
    """Devuelve la base JP + v1.2 verificada. Lanza RomError si algo no cuadra."""
    for ruta in (ruta_jp, ruta_ips):
        if not Path(ruta).is_file():
            raise RomError(f"no se encuentra {ruta}")
    jp = Path(ruta_jp).read_bytes()
    crc = crc32(jp)
    if crc != CRC_JP:
        raise RomError(
            f"{ruta_jp}: CRC32 {crc:08X}, se esperaba {CRC_JP:08X} (JP [!] limpia)"
        )
    base = aplicar_ips(jp, Path(ruta_ips).read_bytes())
    crc = crc32(base)
    if crc != CRC_BASE:
        raise RomError(
            f"base JP + {ruta_ips}: CRC32 {crc:08X}, se esperaba {CRC_BASE:08X} (v1.2)"
        )
    return base
