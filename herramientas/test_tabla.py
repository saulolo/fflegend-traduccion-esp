import random
import unittest

from rom_base import RUTA_IPS, RUTA_JP, cargar_base
from tabla import codificar, decodificar

ELIXIR = bytes.fromhex("0e 39 36 45 36 3f")  # 0x394C20, sin relleno D9 ni FF
WELCOME = bytes.fromhex("40 52 59 50 5c 5a 52 47 f9 53 5f 56 52 5b 51 60 4a 0d 39")


class TestTabla(unittest.TestCase):
    def test_elixir(self):
        self.assertEqual(decodificar(ELIXIR, "menu"), "Elixir")
        self.assertEqual(codificar("Elixir", "menu"), ELIXIR)

    def test_relleno_espacios(self):
        self.assertEqual(decodificar(ELIXIR + b"\xd9", "menu"), "Elixir ")

    def test_dialogo(self):
        self.assertEqual(decodificar(WELCOME, "dialogo"), "Welcome, friends.{BR}P")

    def test_controles(self):
        datos = bytes([0x13, 0x0E, 0x19, 0x03, 0x13, 0x15, 0x11, 0x0D])
        texto = decodificar(datos, "dialogo")
        self.assertEqual(texto, "{ESPERA}{NOMBRE:03}{13 15}{11}{BR}")
        self.assertEqual(codificar(texto, "dialogo"), datos)

    def test_control_doble_al_final(self):
        self.assertEqual(decodificar(b"\x13", "dialogo"), "{13}")
        self.assertEqual(codificar("{13}", "dialogo"), b"\x13")

    def test_desconocidos_en_hex(self):
        # 0x51 + 0x7E = "and" con la "n" partida entre los dos tiles: sin ligadura.
        self.assertEqual(decodificar(bytes.fromhex("11 32 2e 31 2f 51 7e"), "menu"), "Headb{51}{7E}")

    def test_ligadura_como_etiqueta(self):
        datos = bytes.fromhex("0c 3f 42 30 6a 36 45")
        self.assertEqual(decodificar(datos, "menu"), "Cruc{if}ix")
        self.assertEqual(codificar("Cruc{if}ix", "menu"), datos)
        self.assertEqual(codificar("{if}", "dialogo"), bytes([0x8A]))
        self.assertEqual(codificar("if", "menu"), bytes.fromhex("36 33"))   # dos tiles

    def test_ligadura_distingue_mayusculas(self):
        self.assertEqual(codificar("{ff}", "menu"), bytes([0x5F]))
        self.assertEqual(codificar("{FF}", "menu"), bytes([0xFF]))

    def test_ida_y_vuelta_todos_los_bytes(self):
        for modo in ("menu", "dialogo"):
            for b in range(256):
                with self.subTest(modo=modo, b=b):
                    self.assertEqual(codificar(decodificar(bytes([b]), modo), modo), bytes([b]))

    def test_ida_y_vuelta_aleatorio(self):
        rnd = random.Random(1234)
        for modo in ("menu", "dialogo"):
            for _ in range(2000):
                datos = bytes(rnd.randrange(256) for _ in range(rnd.randrange(1, 24)))
                self.assertEqual(codificar(decodificar(datos, modo), modo), datos)

    def test_errores(self):
        with self.assertRaises(ValueError):
            codificar("ü", "menu")     # sin glifo: lo translitera compilar.py
        with self.assertRaises(ValueError):
            codificar("{BR}", "menu")
        with self.assertRaises(ValueError):
            codificar("{XYZ}", "dialogo")
        with self.assertRaises(ValueError):
            codificar("{13", "dialogo")
        with self.assertRaises(ValueError):
            decodificar(b"", "otro")

    @unittest.skipUnless(RUTA_JP.is_file() and RUTA_IPS.is_file(), "ROM JP o IPS ausente")
    def test_rom_real(self):
        base = cargar_base()
        self.assertEqual(decodificar(base[0x394C20:0x394C26], "menu"), "Elixir")
        fin = base.index(0, 0x354BA8)
        self.assertTrue(decodificar(base[0x354BA8:fin], "dialogo").startswith("Welcome, friends."))


if __name__ == "__main__":
    unittest.main()
