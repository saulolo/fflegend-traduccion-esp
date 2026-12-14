"""Pruebas de parche/bps.py (SPEC 10). Ejecutar desde la raíz:
python -m unittest discover parche
"""
import os
import random
import struct
import sys
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bps  # noqa: E402

RUTA_JP = Path("original/jp/Makai Toushi Sa-Ga (J) [!].wsc")
RUTA_ENG = Path("original/eng/Makai Toushi Sa-Ga (J) [T+Eng].wsc")


def parche_a_mano(origen: bytes, destino: bytes, acciones: bytes) -> bytes:
    """Arma un BPS con acciones ya codificadas (para probar SourceCopy / TargetCopy)."""
    out = bytearray(bps.MAGIA)
    out += bps._varint(len(origen)) + bps._varint(len(destino)) + bps._varint(0)
    out += acciones
    out += struct.pack("<II", bps.crc32(origen), bps.crc32(destino))
    out += struct.pack("<I", bps.crc32(out))
    return bytes(out)


class TestVarint(unittest.TestCase):
    def test_ida_y_vuelta(self):
        for n in (0, 1, 127, 128, 129, 16383, 16384, 16511, 16512, 2**32, 2**40 + 7):
            datos = bps._varint(n)
            self.assertEqual(bps._leer_varint(datos, 0), (n, len(datos)), n)


class TestCrearAplicar(unittest.TestCase):
    def comprobar(self, origen, destino, meta=""):
        parche = bps.crear_bps(origen, destino, meta)
        self.assertEqual(bps.aplicar_bps(origen, parche), destino)
        cab = bps.leer_cabecera(parche)
        self.assertEqual(cab["metadatos"], meta)
        self.assertEqual(cab["crc_destino"], bps.crc32(destino))
        return parche

    def test_iguales(self):
        datos = bytes(range(256)) * 100
        parche = self.comprobar(datos, datos)
        self.assertLess(len(parche), 40)

    def test_todo_distinto(self):
        rnd = random.Random(1)
        a = bytes(rnd.randrange(256) for _ in range(5000))
        b = bytes(x ^ 0xFF for x in a)
        self.comprobar(a, b)

    def test_cambios_sueltos(self):
        rnd = random.Random(2)
        a = bytearray(rnd.randrange(256) for _ in range(100_000))
        b = bytearray(a)
        for _ in range(300):
            p = rnd.randrange(len(b))
            b[p] = (b[p] + 1) & 0xFF
        parche = self.comprobar(bytes(a), bytes(b), "Traducción al español")
        self.assertLess(len(parche), 3000)

    def test_ultimo_y_primer_byte(self):
        a = bytes(1000)
        b = b"\x01" + bytes(998) + b"\x02"
        self.comprobar(a, b)

    def test_tamanos_distintos(self):
        a = b"abcdefghij" * 50
        self.comprobar(a, a[:123])
        self.comprobar(a, a + b"cola nueva")
        self.comprobar(b"", b"desde cero")
        self.comprobar(a, b"")


class TestErrores(unittest.TestCase):
    def setUp(self):
        self.a = bytes(range(256)) * 10
        self.b = bytearray(self.a)
        self.b[100:110] = b"0123456789"
        self.b = bytes(self.b)
        self.parche = bps.crear_bps(self.a, self.b)

    def test_origen_distinto(self):
        otro = b"\xAA" + self.a[1:]
        with self.assertRaisesRegex(bps.BpsError, "origen"):
            bps.aplicar_bps(otro, self.parche)

    def test_origen_otro_tamano(self):
        with self.assertRaisesRegex(bps.BpsError, "origen"):
            bps.aplicar_bps(self.a + b"x", self.parche)

    def test_parche_danado(self):
        roto = bytearray(self.parche)
        roto[12] ^= 0x55
        with self.assertRaisesRegex(bps.BpsError, "dañado"):
            bps.aplicar_bps(self.a, bytes(roto))

    def test_no_es_bps(self):
        with self.assertRaisesRegex(bps.BpsError, "no es un parche BPS"):
            bps.aplicar_bps(self.a, b"PATCH" + bytes(20))

    def test_destino_incorrecto(self):
        # Parche con CRC propio válido pero que declara otro CRC de destino.
        malo = bytearray(self.parche[:-8]) + struct.pack("<I", 0x12345678)
        malo += struct.pack("<I", bps.crc32(malo))
        with self.assertRaisesRegex(bps.BpsError, "destino"):
            bps.aplicar_bps(self.a, bytes(malo))


class TestAccionesDeOtrosProgramas(unittest.TestCase):
    def test_source_copy_y_target_copy(self):
        origen = b"HOLA MUNDO"
        destino = b"MUNDO HOLA" + b"ab" * 4
        acc = bytearray()
        acc += bps._varint(((5 - 1) << 2) | bps.SOURCE_COPY) + bps._varint(5 << 1)  # +5: «MUNDO»
        acc += bps._varint(((1 - 1) << 2) | bps.TARGET_READ) + b" "
        acc += bps._varint(((4 - 1) << 2) | bps.SOURCE_COPY) + bps._varint((10 << 1) | 1)  # -10: «HOLA»
        acc += bps._varint(((2 - 1) << 2) | bps.TARGET_READ) + b"ab"
        acc += bps._varint(((6 - 1) << 2) | bps.TARGET_COPY) + bps._varint(10 << 1)  # +10, solapado
        self.assertEqual(bps.aplicar_bps(origen, parche_a_mano(origen, destino, bytes(acc))), destino)


@unittest.skipUnless(RUTA_JP.is_file() and RUTA_ENG.is_file(), "faltan las ROMs de original/")
class TestRomsReales(unittest.TestCase):
    def test_jp_a_ingles_2011(self):
        jp, eng = RUTA_JP.read_bytes(), RUTA_ENG.read_bytes()
        parche = bps.crear_bps(jp, eng)
        self.assertEqual(bps.aplicar_bps(jp, parche), eng)
        self.assertLess(len(parche), 1 << 20)


if __name__ == "__main__":
    unittest.main()
