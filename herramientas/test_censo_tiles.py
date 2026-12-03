import unittest

from censo_tiles import uso_en_texto
from tabla import ACENTOS

HORA = "0x34B981"      # `T. 00{D4}00` del menú Guardar (región `menus`)
DIALOGO = "0x354BA8"   # `Welcome, friends.…` (región `dialogos-1`)
COMBATE = "0x385010"   # región `combate-v12` (modo `palabra`)
ORIGINAL = "0x334E49"  # región `original` (otra fuente)


class TestUsoEnTexto(unittest.TestCase):
    def test_menu_sin_traducir_ocupa_su_tile(self):
        # La base usaba `D4` como `:` de la hora; hoy se decodifica como `ú`.
        menu, _, _ = uso_en_texto([{"off": HORA, "tipo": "menu", "en": "T. 00ú00", "es": ""}])
        self.assertEqual(menu[ACENTOS["ú"]], 1)

    def test_menu_traducido_cuenta_el_es(self):
        menu, _, _ = uso_en_texto([{"off": HORA, "tipo": "menu", "en": "T. 00ú00",
                                    "es": "T. 00:00"}])
        self.assertEqual(menu[ACENTOS["ú"]], 0)

    def test_acento_en_es_no_ocupa(self):
        menu, texto, _ = uso_en_texto([
            {"off": HORA, "tipo": "menu", "en": "Item", "es": "Poción"},
            {"off": DIALOGO, "tipo": "dialogo", "en": "Welcome", "es": "¡Bienvenidos, amigos!"},
        ])
        self.assertEqual(menu[ACENTOS["ó"]], 0)
        self.assertEqual(texto[ACENTOS["¡"]], 0)

    def test_palabra_cuenta_tiles(self):
        menu, _, _ = uso_en_texto([{"off": COMBATE, "tipo": "menu", "en": "Kick", "es": ""}])
        self.assertEqual(menu[0x14], 1)   # `K`

    def test_otra_fuente_se_ignora(self):
        menu, texto, bytecode = uso_en_texto([{"off": ORIGINAL, "tipo": "original",
                                               "en": "©1989", "es": ""}])
        self.assertFalse(menu or texto or bytecode)


if __name__ == "__main__":
    unittest.main()
