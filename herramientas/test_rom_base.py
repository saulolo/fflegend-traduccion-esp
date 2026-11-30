import tempfile
import unittest
from pathlib import Path

from rom_base import CRC_BASE, RUTA_IPS, RUTA_JP, RomError, aplicar_ips, cargar_base, crc32


class TestIps(unittest.TestCase):
    def test_registro_normal_y_rle(self):
        ips = (
            b"PATCH"
            + b"\x00\x00\x01" + b"\x00\x02" + b"AB"
            + b"\x00\x00\x04" + b"\x00\x00" + b"\x00\x03" + b"Z"
            + b"EOF"
        )
        self.assertEqual(aplicar_ips(b"\x00" * 8, ips), b"\x00AB\x00ZZZ\x00")

    def test_extiende_y_trunca(self):
        ext = b"PATCH" + b"\x00\x00\x04" + b"\x00\x02" + b"XY" + b"EOF"
        self.assertEqual(aplicar_ips(b"abcd", ext), b"abcdXY")
        trunc = b"PATCH" + b"EOF" + b"\x00\x00\x02"
        self.assertEqual(aplicar_ips(b"abcd", trunc), b"ab")

    def test_cabecera_invalida(self):
        with self.assertRaises(RomError):
            aplicar_ips(b"abcd", b"NOPE!EOF")

    def test_sin_eof(self):
        with self.assertRaises(RomError):
            aplicar_ips(b"abcd", b"PATCH\x00\x00\x00\x00\x01A")


class TestCargarBase(unittest.TestCase):
    def test_crc_jp_incorrecto(self):
        with tempfile.TemporaryDirectory() as tmp:
            rom = Path(tmp) / "mala.wsc"
            ips = Path(tmp) / "p.ips"
            rom.write_bytes(b"\x00" * 16)
            ips.write_bytes(b"PATCHEOF")
            with self.assertRaisesRegex(RomError, "1B6F5F30"):
                cargar_base(rom, ips)

    def test_archivo_ausente(self):
        with self.assertRaisesRegex(RomError, "no se encuentra"):
            cargar_base(Path("no/existe.wsc"), Path("no/existe.ips"))

    @unittest.skipUnless(RUTA_JP.is_file() and RUTA_IPS.is_file(), "ROM JP o IPS ausente")
    def test_base_real(self):
        base = cargar_base()
        self.assertEqual(len(base), 0x400000)
        self.assertEqual(crc32(base), CRC_BASE)


if __name__ == "__main__":
    unittest.main()
