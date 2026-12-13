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

    def test_modos_nuevos_ida_y_vuelta(self):
        rnd = random.Random(99)
        for modo in ("original", "mapa", "titulo"):
            for b in range(256):
                with self.subTest(modo=modo, b=b):
                    self.assertEqual(codificar(decodificar(bytes([b]), modo), modo), bytes([b]))
            for _ in range(2000):
                datos = bytes(rnd.randrange(256) for _ in range(rnd.randrange(1, 24)))
                self.assertEqual(codificar(decodificar(datos, modo), modo), datos)

    @unittest.skipUnless(RUTA_JP.is_file() and RUTA_IPS.is_file(), "ROM JP o IPS ausente")
    def test_rom_real(self):
        base = cargar_base()
        self.assertEqual(decodificar(base[0x394C20:0x394C26], "menu"), "Elixir")
        fin = base.index(0, 0x354BA8)
        self.assertTrue(decodificar(base[0x354BA8:fin], "dialogo").startswith("Welcome, friends."))


class TestOriginal(unittest.TestCase):
    """Banco 0x33 (modo ORIGINAL, juego de Game Boy)."""

    def test_glifos(self):
        datos = codificar("Hey! Who are you?", "original")
        self.assertEqual(datos[:4], bytes([0x91, 0xAC, 0xC0, 0xCA]))
        self.assertEqual(datos[4], 0xFF)                       # espacio
        self.assertEqual(codificar("0-9:.,'", "original"), bytes.fromhex("80 c7 89 cb c6 c3 c4"))

    def test_controles(self):
        datos = bytes([0x19, 0x03, 0xCB, 0x13, 0x0D, 0x0A, 0x00])
        texto = decodificar(datos, "original")
        self.assertEqual(texto, "{NOMBRE:03}:{13}{BR}{0A}{00}")   # 13 no se agrupa
        self.assertEqual(codificar(texto, "original"), datos)

    def test_sin_ligaduras_ni_acentos(self):
        with self.assertRaises(ValueError):
            codificar("{if}", "original")
        with self.assertRaises(ValueError):
            codificar("á", "original")
        with self.assertRaises(ValueError):
            codificar("{ESPERA}", "original")

    @unittest.skipUnless(RUTA_JP.is_file() and RUTA_IPS.is_file(), "ROM JP o IPS ausente")
    def test_banco_33_reversible(self):
        base = cargar_base()
        datos = base[0x334000:0x3393AA]
        self.assertEqual(codificar(decodificar(datos, "original"), "original"), datos)
        fin = base.index(0, 0x339379)
        self.assertEqual(decodificar(base[0x339379:fin], "original"),
                         "Suzaku doesn't go{BR}underground or{BR}into buildings.")


class TestMapa(unittest.TestCase):
    """Prólogo: byte bajo del mapa de tiles, espacio = tile 00."""

    def test_espacio_y_letras(self):
        self.assertEqual(codificar("La torre", "mapa"), bytes.fromhex("15 2e 00 41 3c 3f 3f 32"))
        self.assertEqual(decodificar(bytes.fromhex("00 15 2e"), "mapa"), " La")

    def test_acentos_del_prologo(self):
        self.assertEqual(codificar("¿Sí? ñ Ú", "mapa"), bytes.fromhex("24 1c 04 4c 00 06 00 29"))
        self.assertEqual(decodificar(bytes([0x01, 0x02, 0x03]), "mapa"), "éáó")

    def test_tiles_de_menu_en_hex(self):
        # D9 (espacio de menú) y los acentos de menú no son glifos en la fuente del prólogo.
        self.assertEqual(decodificar(bytes([0xD9, 0xB8]), "mapa"), "{D9}{B8}")
        with self.assertRaises(ValueError):
            codificar("{if}", "mapa")          # sin ligaduras

    @unittest.skipUnless(RUTA_JP.is_file() and RUTA_IPS.is_file(), "ROM JP o IPS ausente")
    def test_prologo_real(self):
        base = cargar_base()
        fila = bytes(base[0x28D368:0x28D368 + 56:2])
        self.assertEqual(decodificar(fila, "mapa"), "Translation by TowerReversed")


class TestTitulo(unittest.TestCase):
    def test_glifos(self):
        self.assertEqual(codificar("PULSA UN BOTÓN", "titulo"),
                         bytes.fromhex("25 17 1e 15 18 05 17 22 05 23 14 1f 00 22"))
        self.assertEqual(decodificar(bytes.fromhex("1b 14 22 1f 21 22 17 1a"), "titulo"),
                         "CONTINUE")

    def test_letras_que_faltan(self):
        for texto in ("EMPEZAR", "Inicio", "á"):
            with self.subTest(texto=texto), self.assertRaises(ValueError):
                codificar(texto, "titulo")

    @unittest.skipUnless(RUTA_JP.is_file() and RUTA_IPS.is_file(), "ROM JP o IPS ausente")
    def test_titulo_real(self):
        base = cargar_base()
        tira = bytes(base[0x2F800C:0x2F800C + 52:2])
        self.assertEqual(decodificar(tira, "titulo").rstrip(), "PUSH ANY BUTTON")


class TestPalabra(unittest.TestCase):
    """Modo `palabra` (mensajes de combate de v1.2): palabra LE = tile de menú × 2."""

    ATACA = bytes.fromhex("b2015c00820082005c00600070008000b201")   # ' attacks '

    def test_decodifica(self):
        self.assertEqual(decodificar(self.ATACA, "palabra"), " attacks ")

    def test_reversible_con_hex_acentos_y_ligaduras(self):
        for texto in (" ataca a ", "¡sin daño!", "Ag{il}.", "{350C}{8251}x", "{2C}todos"):
            self.assertEqual(decodificar(codificar(texto, "palabra"), "palabra"), texto)

    def test_hex_de_4_cifras(self):
        self.assertEqual(codificar("{FFFE}", "palabra"), bytes.fromhex("feff"))
        self.assertEqual(decodificar(bytes.fromhex("0100"), "palabra"), "{0001}")

    def test_largo_impar(self):
        with self.assertRaises(ValueError):
            decodificar(bytes.fromhex("5c"), "palabra")

    def test_relleno_y_terminador(self):
        from tabla import buscar_fin, relleno, terminador
        self.assertEqual(relleno("palabra"), bytes.fromhex("b201"))
        self.assertEqual(terminador("palabra"), bytes.fromhex("ffff"))
        self.assertEqual(terminador("menu"), bytes.fromhex("ff"))
        # `5C FF FF 00`: el FF FF en posición impar no es terminador.
        datos = bytes.fromhex("5cff ff00 ffff")
        self.assertEqual(buscar_fin(datos, 0, len(datos), "palabra"), 4)



class TestGaleria(unittest.TestCase):
    def test_ida_y_vuelta(self):
        texto = "  Tu galería, aquí. Ya Lo'"
        self.assertEqual(decodificar(codificar(texto, "galeria"), "galeria"), texto)

    def test_indices(self):
        self.assertEqual(codificar("a zYTL,.'áí", "galeria"),
                         bytes([0x01, 0x00, 0x1A, 0x1B, 0x1C, 0x1D, 0x1E, 0x1F, 0x20, 0x21, 0x22]))

    def test_mayuscula_sin_glifo(self):
        with self.assertRaises(ValueError):
            codificar("Aqui", "galeria")

    def test_hex_sin_glifo(self):
        self.assertEqual(decodificar(b"\x28", "galeria"), "{28}")


if __name__ == "__main__":
    unittest.main()
