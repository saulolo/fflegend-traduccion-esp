import unittest

from extraer import (
    a_json,
    bytes_de_entrada,
    es_dudoso,
    extraer,
    extraer_cadenas,
    extraer_objetos,
    fusionar,
    verificar,
)
from rom_base import RUTA_IPS, RUTA_JP, cargar_base

HAY_ROM = RUTA_JP.is_file() and RUTA_IPS.is_file()


class TestObjetos(unittest.TestCase):
    def test_registros_sinteticos(self):
        base = bytes.fromhex(
            "0e 39 36 45 36 3f d9 ff"   # Elixir
            "d9 d9 d9 d9 d9 d9 d9 ff"   # vacío
            "0c 3f 42 30 6a 36 45 ff"   # Cruc{6A}ix
        )
        region = {"tipo": "objeto", "modo": "menu", "inicio": 0, "fin": len(base), "registro": 8}
        entradas = extraer_objetos(base, region)
        self.assertEqual(entradas, [
            {"off": "0x000000", "tipo": "objeto", "en": "Elixir", "es": ""},
            {"off": "0x000010", "tipo": "objeto", "en": "Cruc{6A}ix", "es": ""},
        ])
        verificar(base, entradas, [region])
        self.assertEqual(bytes_de_entrada(entradas[0], [region]), base[:7])

    def test_registro_sin_ff(self):
        region = {"tipo": "objeto", "modo": "menu", "inicio": 0, "fin": 8, "registro": 8}
        with self.assertRaises(ValueError):
            extraer_objetos(bytes(8), region)

    def test_es_dudoso(self):
        self.assertFalse(es_dudoso("Goblin  "))
        self.assertFalse(es_dudoso("Ogre"))
        self.assertFalse(es_dudoso("Welcome, friends.{BR}{13 15}"))
        self.assertTrue(es_dudoso("HP"))
        self.assertTrue(es_dudoso("{11}G{E1}{1A}"))
        self.assertTrue(es_dudoso("Abcd{01}{02}{03 04 05}"))  # 5 hex > 4 letras
        self.assertTrue(es_dudoso("M{C6}{06}{NOMBRE:DC}"))     # letras de etiquetas no cuentan
        self.assertTrue(es_dudoso("ab{BR}cd"))                 # la etiqueta corta la racha

    def test_cadenas_menu(self):
        base = bytes.fromhex(
            "10 3c 2f 39 36 3b d9 d9 ff"   # Goblin + relleno
            "d9 d9 ff"                      # solo espacios: se omite
            "ff"                            # vacía: se omite
            "11 19 ff"                      # HP: dudoso
            "0a 0b"                         # cola sin FF: se omite
        )
        region = {"tipo": "menu", "modo": "menu", "inicio": 0, "fin": len(base)}
        entradas = extraer_cadenas(base, region)
        self.assertEqual(entradas, [
            {"off": "0x000000", "tipo": "menu", "en": "Goblin  ", "es": ""},
            {"off": "0x00000D", "tipo": "dudoso", "en": "HP", "es": ""},
        ])
        verificar(base, entradas, [region])

    def test_cadenas_dialogo(self):
        base = bytes.fromhex(
            "40 52 59 50 5c 5a 52 47 0d 13 0e 00"   # Welcome,{BR}{ESPERA}
            "31 07 00"                               # código: dudoso
            "00"                                     # vacía: se omite
        )
        region = {"tipo": "dialogo", "modo": "dialogo", "inicio": 0, "fin": len(base)}
        entradas = extraer_cadenas(base, region)
        self.assertEqual(entradas, [
            {"off": "0x000000", "tipo": "dialogo", "en": "Welcome,{BR}{ESPERA}", "es": ""},
            {"off": "0x00000C", "tipo": "dudoso", "en": "H{07}", "es": ""},
        ])
        verificar(base, entradas, [region])

    def test_a_json(self):
        self.assertEqual(a_json([]), "[]\n")
        self.assertIn('"en": "Ñ"', a_json([{"off": "0x000000", "tipo": "objeto", "en": "Ñ", "es": ""}]))


def _e(off, en, es=""):
    return {"off": off, "tipo": "menu", "en": en, "es": es}


class TestFusion(unittest.TestCase):
    def test_conserva_es(self):
        nuevas = [_e("0x000001", "Goblin"), _e("0x000002", "Ogre")]
        previas = [_e("0x000001", "Goblin", "Goblin"), _e("0x000002", "Ogre")]
        entradas, huerfanas, nuevas_h = fusionar(nuevas, previas, [])
        self.assertEqual(entradas[0]["es"], "Goblin")
        self.assertEqual(entradas[1]["es"], "")
        self.assertEqual((huerfanas, nuevas_h), ([], []))

    def test_huerfanas(self):
        nuevas = [_e("0x000001", "Goblin")]
        previas = [_e("0x000001", "Goblin"), _e("0x000009", "Viejo", "Antiguo"), _e("0x00000A", "X")]
        vieja = _e("0x000005", "Otra", "Otra es")
        entradas, huerfanas, nuevas_h = fusionar(nuevas, previas, [vieja])
        self.assertEqual(entradas, nuevas)
        self.assertEqual([h["off"] for h in huerfanas], ["0x000005", "0x000009"])
        self.assertEqual([h["off"] for h in nuevas_h], ["0x000009"])

    def test_huerfana_recuperada(self):
        nuevas = [_e("0x000005", "Otra")]
        vieja = _e("0x000005", "Otra", "Otra es")
        entradas, huerfanas, _ = fusionar(nuevas, [], [vieja])
        self.assertEqual(entradas[0]["es"], "Otra es")
        self.assertEqual(huerfanas, [])


@unittest.skipUnless(HAY_ROM, "ROM JP o IPS ausente")
class TestRomReal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = cargar_base()
        cls.entradas = extraer(cls.base)
        cls.por_off = {e["off"]: e for e in cls.entradas}

    def test_elixir(self):
        self.assertEqual(self.por_off["0x394C20"], {"off": "0x394C20", "tipo": "objeto", "en": "Elixir", "es": ""})

    def test_monstruos(self):
        for off, nombre in (("0x39729E", "Goblin"), ("0x39725F", "Basilisk")):
            e = self.por_off[off]
            self.assertEqual(e["tipo"], "menu")
            self.assertEqual(e["en"].rstrip(" "), nombre)

    def test_welcome(self):
        e = self.por_off["0x354BA8"]
        self.assertEqual(e["tipo"], "dialogo")
        self.assertTrue(e["en"].startswith("Welcome, friends."))

    def test_regiones_sin_solape(self):
        from extraer import REGIONES
        tramos = sorted((r["inicio"], r["fin"]) for r in REGIONES)
        for (_, fin), (ini, _) in zip(tramos, tramos[1:]):
            self.assertLessEqual(fin, ini)

    def test_reversible(self):
        verificar(self.base, self.entradas)


if __name__ == "__main__":
    unittest.main()
