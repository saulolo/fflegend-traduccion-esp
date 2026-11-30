"""Única conversión offset de archivo <-> banco:dirección de la ROM.

Ningún otro módulo debe calcular `banco * 0x10000` ni equivalentes.

Mapa (V30, 20 bits):
- 0x20000-0x2FFFF: banco ROM del puerto 0xC2.
- 0x30000-0x3FFFF: banco ROM del puerto 0xC3.
- 0x40000-0xFFFFF: ROM lineal; el puerto 0xC0 aporta los bits altos.
Offset de archivo = (banco * 0x10000 + dir16) & (ROM_SIZE - 1).
"""

ROM_SIZE = 0x400000
TAM_BANCO = 0x10000
NUM_BANCOS = ROM_SIZE // TAM_BANCO  # 64


def offset_a_banco(off: int) -> tuple[int, int]:
    """Offset de archivo -> (banco, dir16). Banco en 0..NUM_BANCOS-1."""
    if not 0 <= off < ROM_SIZE:
        raise ValueError(f"offset fuera de la ROM: 0x{off:X}")
    return off // TAM_BANCO, off % TAM_BANCO


def banco_a_offset(banco: int, dir16: int) -> int:
    """(banco, dir16) -> offset de archivo. Bancos > 0x3F se reflejan (0xFF -> 0x3F)."""
    if not 0 <= banco <= 0xFF:
        raise ValueError(f"banco fuera de rango: 0x{banco:X}")
    if not 0 <= dir16 <= 0xFFFF:
        raise ValueError(f"dir16 fuera de rango: 0x{dir16:X}")
    return (banco * TAM_BANCO + dir16) & (ROM_SIZE - 1)


def lineal_a_offset(dir20: int, puerto_c0: int) -> int:
    """Dirección V30 de 20 bits en la ROM lineal (0x40000-0xFFFFF) -> offset de archivo."""
    if not 0x40000 <= dir20 <= 0xFFFFF:
        raise ValueError(f"dirección fuera de la ROM lineal: 0x{dir20:X}")
    if not 0 <= puerto_c0 <= 0xFF:
        raise ValueError(f"puerto 0xC0 fuera de rango: 0x{puerto_c0:X}")
    banco = ((puerto_c0 & 0x0F) << 4) | (dir20 >> 16)
    return banco_a_offset(banco, dir20 & 0xFFFF)
