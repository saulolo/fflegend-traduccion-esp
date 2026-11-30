import unittest

from direcciones import (
    NUM_BANCOS,
    ROM_SIZE,
    banco_a_offset,
    lineal_a_offset,
    offset_a_banco,
)


class TestDirecciones(unittest.TestCase):
    def test_arranque(self):
        self.assertEqual(banco_a_offset(0xFF, 0xFFF0), 0x3FFFF0)

    def test_ida_y_vuelta_todos_los_bancos(self):
        for banco in range(NUM_BANCOS):
            for dir16 in (0x0000, 0x1234, 0xFFFF):
                off = banco_a_offset(banco, dir16)
                self.assertEqual(offset_a_banco(off), (banco, dir16))

    def test_reflejo_bancos_altos(self):
        self.assertEqual(banco_a_offset(0xFF, 0), banco_a_offset(0x3F, 0))
        self.assertEqual(banco_a_offset(0x40, 0), 0)

    def test_offset_conocido(self):
        self.assertEqual(offset_a_banco(0x394C20), (0x39, 0x4C20))

    def test_lineal(self):
        self.assertEqual(lineal_a_offset(0xFFFF0, 0xFF), 0x3FFFF0)
        self.assertEqual(lineal_a_offset(0x40000, 0x03), banco_a_offset(0x34, 0))

    def test_errores(self):
        with self.assertRaises(ValueError):
            offset_a_banco(ROM_SIZE)
        with self.assertRaises(ValueError):
            banco_a_offset(0x100, 0)
        with self.assertRaises(ValueError):
            lineal_a_offset(0x3FFFF, 0)


if __name__ == "__main__":
    unittest.main()
