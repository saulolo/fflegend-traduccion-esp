import struct
import tempfile
import unittest
import zlib
from pathlib import Path

from vram import (
    OFF_FIRMA,
    StateError,
    buscar_en_rom,
    leer_state,
    modo_video,
    registro,
    tile_a_pixeles,
    tiles_a_png,
    tiles_en_pantalla,
)

RAM = bytes(range(256)) * 256


def _mednafen(ram: bytes = RAM, modo: int = 0xE0, fgbg: int = 0x32) -> bytes:
    """Estado Mednafen mínimo: cabecera, sección MEMR con `RAM` y registros de vídeo."""
    def entrada(nombre: bytes, datos: bytes) -> bytes:
        return bytes([len(nombre)]) + nombre + struct.pack("<I", len(datos)) + datos
    return (b"MDFNSVST" + b"\0" * 24 + b"MEMR".ljust(32, b"\0") + b"\0" * 4
            + entrada(b"RAM", ram)
            + entrada(b"FGBGLoc", bytes([fgbg])) + entrada(b"VideoMode", bytes([modo])))


def _rastate(datos: bytes) -> bytes:
    relleno = b"\0" * ((8 - len(datos) % 8) % 8)
    return (b"RASTATE\x01" + b"MEM " + struct.pack("<I", len(datos)) + datos + relleno
            + b"END " + b"\0" * 4)


def _rzip(datos: bytes, bloque: int = 0x8000) -> bytes:
    cuerpo = b""
    for i in range(0, len(datos), bloque):
        c = zlib.compress(datos[i:i + bloque])
        cuerpo += struct.pack("<I", len(c)) + c
    return b"#RZIPv\x01#" + struct.pack("<I", bloque) + struct.pack("<Q", len(datos)) + cuerpo


class TestState(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def _escribir(self, nombre: str, datos: bytes) -> Path:
        ruta = self.tmp / nombre
        ruta.write_bytes(datos)
        return ruta

    def test_tres_capas(self):
        for nombre, datos in (("plano", _mednafen()), ("ra", _rastate(_mednafen())),
                              ("rz", _rzip(_rastate(_mednafen())))):
            with self.subTest(nombre=nombre):
                self.assertEqual(leer_state(self._escribir(nombre, datos)), RAM)

    def test_registros(self):
        ruta = self._escribir("s", _rzip(_rastate(_mednafen(modo=0xE0, fgbg=0x32))))
        self.assertEqual(modo_video(ruta), 0xE0)
        self.assertEqual(registro(ruta, "FGBGLoc"), 0x32)
        self.assertIsNone(registro(ruta, "NoExiste"))

    def test_sin_ram(self):
        with self.assertRaises(StateError):
            leer_state(self._escribir("s", b"MDFNSVST" + b"\0" * 100))

    def test_firma(self):
        ram = bytearray(0x10000)
        ram[OFF_FIRMA:OFF_FIRMA + 16] = b"TILES-CONOCIDOS!"
        ruta = self._escribir("s", b"\0" * 0x40 + bytes(ram) + b"\0" * 0x40)
        self.assertEqual(leer_state(ruta, firma=b"TILES-CONOCIDOS!"), bytes(ram))
        ram2 = bytearray(0x10000)
        ram2[0x4000:0x4010] = b"TILES-CONOCIDOS!"
        ruta = self._escribir("s2", b"\0" * 0x40 + bytes(ram2))
        self.assertEqual(leer_state(ruta, firma=b"TILES-CONOCIDOS!", off_firma=0x4000), bytes(ram2))
        with self.assertRaises(StateError):    # la RAM empezaría antes del archivo
            leer_state(self._escribir("s3", bytes(ram2)), firma=b"TILES-CONOCIDOS!")

    def test_rzip_corrupto(self):
        datos = bytearray(_rzip(_mednafen()))
        datos[24:28] = b"\xff\xff\xff\xff"
        with self.assertRaises(StateError):
            leer_state(self._escribir("s", bytes(datos)))


class TestTiles(unittest.TestCase):
    def test_packed(self):
        datos = bytes([0x12, 0x34, 0x56, 0x78]) + b"\0" * 28
        self.assertEqual(tile_a_pixeles(datos, 4, packed=True)[0], [1, 2, 3, 4, 5, 6, 7, 8])

    def test_planar_2bpp(self):
        datos = bytes([0b10000000, 0b10000001]) + b"\0" * 14
        self.assertEqual(tile_a_pixeles(datos, 2)[0], [3, 0, 0, 0, 0, 0, 0, 2])

    def test_png_valido(self):
        ruta = Path(self.enterContext(tempfile.TemporaryDirectory())) / "t.png"
        tiles_a_png(RAM, 0x4000, 20, ruta, 4, packed=True)
        png = ruta.read_bytes()
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        ancho, alto = struct.unpack(">II", png[16:24])
        self.assertEqual((ancho, alto), (16 * 17 + 1, 2 * 17 + 1))
        pos = 8
        while pos < len(png):
            tam = struct.unpack(">I", png[pos:pos + 4])[0]
            tipo, cuerpo = png[pos + 4:pos + 8], png[pos + 8:pos + 8 + tam]
            crc = struct.unpack(">I", png[pos + 8 + tam:pos + 12 + tam])[0]
            self.assertEqual(zlib.crc32(tipo + cuerpo) & 0xFFFFFFFF, crc)
            if tipo == b"IDAT":
                self.assertEqual(len(zlib.decompress(cuerpo)), alto * (ancho + 1))
            pos += 12 + tam
        self.assertEqual(tipo, b"IEND")

    def test_bpp_invalido(self):
        with self.assertRaises(ValueError):
            tiles_a_png(RAM, 0, 1, Path("x.png"), 3)

    def test_buscar_en_rom(self):
        self.assertEqual(buscar_en_rom(b"xxABxAB", b"AB"), [2, 5])
        self.assertEqual(buscar_en_rom(b"xx", b""), [])

    def test_tiles_en_pantalla(self):
        ram = bytearray(0x10000)
        ram[0x1000:0x1002] = (0x10A).to_bytes(2, "little")          # BG: tile 0x10A
        ram[0x1802:0x1804] = (0x2000 | 0x005).to_bytes(2, "little")  # FG: banco 1, tile 0x205
        ram[0x2004:0x2006] = (0x1C5).to_bytes(2, "little")          # mapa extra
        sin_extra = tiles_en_pantalla(bytes(ram), 0x32)
        self.assertIn(0x10A, sin_extra)
        self.assertIn(0x205, sin_extra)
        self.assertNotIn(0x1C5, sin_extra)
        self.assertIn(0x1C5, tiles_en_pantalla(bytes(ram), 0x32, mapas_extra=(0x2000,)))


if __name__ == "__main__":
    unittest.main()
