"""SPEC 07: capacidad por ranura en `menus-v12` (extraer, compilar, aplicar_lote)."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import compilar
import extraer
from aplicar_lote import validar_lote
from compilar import insertar, verificar_insercion
from extraer import REGIONES, capacidad, largo_original
from rom_base import RUTA_IPS, RUTA_JP, cargar_base
from tabla import codificar

HAY_ROM = RUTA_JP.is_file() and RUTA_IPS.is_file()

# Offsets reales de `menus-v12` (0x34D000-0x34D420).
OFF_ITEM = 0x34D000      # ranura de 16 B
OFF_CONFIG = 0x34D050    # ranura de 16 B
OFF_POSADA = 0x34D110    # ranura de 32 B
OFF_ULTIMA = 0x34D400    # última ranura (32 B), limitada por `fin`
FIN_V12 = 0x34D420
OFF_OBJETO = 0x394BE0    # Potion (región sin ranura, registro de 8 B)


def _e(off, en, es="", tipo="menu"):
    return {"off": f"0x{off:06X}", "tipo": tipo, "en": en, "es": es}


ITEM = _e(OFF_ITEM, "Item")
CONFIG = _e(OFF_CONFIG, "Conf{ig}")
POSADA = _e(OFF_POSADA, "Welcome to the inn!")
ULTIMA = _e(OFF_ULTIMA, "Please come again!      ")
OBJETO = _e(OFF_OBJETO, "Potion", tipo="objeto")


def _rom_sintetica(tras_fin: int = 0x00) -> bytes:
    """ROM de 4 MB con la zona `menus-v12` rellena de FF y las cadenas de prueba en
    el inicio de su ranura; `tras_fin` es el byte que sigue a la región."""
    rom = bytearray(b"\x00" * 0x400000)
    rom[0x34D000:FIN_V12] = b"\xFF" * (FIN_V12 - 0x34D000)
    rom[FIN_V12:FIN_V12 + 0x20] = bytes([tras_fin]) * 0x20
    for e in (ITEM, CONFIG, POSADA, ULTIMA):
        off = int(e["off"], 16)
        datos = codificar(e["en"], "menu")
        rom[off:off + len(datos)] = datos
    # Otra cadena en 0x34D010 (Ability) y 0x34D130 cierran las ranuras de Item y la posada.
    rom[0x34D010:0x34D014] = codificar("Abcd", "menu")
    rom[0x34D130:0x34D134] = codificar("Only", "menu")
    rom[0x34D060:0x34D064] = codificar("Save", "menu")
    datos = codificar(OBJETO["en"], "menu").ljust(7, b"\xD9") + b"\xFF"
    rom[OFF_OBJETO:OFF_OBJETO + 8] = datos
    return bytes(rom)


class _ConBase(unittest.TestCase):
    """Sustituye la base cacheada de `extraer` por la ROM sintética."""

    tras_fin = 0x00

    def setUp(self):
        self.base = _rom_sintetica(self.tras_fin)
        parche = mock.patch.object(extraer, "_BASE", self.base)
        parche.start()
        self.addCleanup(parche.stop)


class TestCapacidad(_ConBase):
    def test_ranura_16(self):
        self.assertEqual(capacidad(ITEM), 15)
        self.assertEqual(capacidad(CONFIG), 15)

    def test_ranura_32(self):
        self.assertEqual(capacidad(POSADA), 31)

    def test_ultima_ranura_limitada_por_fin(self):
        self.assertEqual(capacidad(ULTIMA), FIN_V12 - OFF_ULTIMA - 1)

    def test_base_explicita(self):
        self.assertEqual(capacidad(ITEM, self.base), 15)

    def test_sin_ranura_es_largo_original(self):
        self.assertEqual(capacidad(OBJETO), largo_original(OBJETO))
        self.assertEqual(capacidad(OBJETO), 7)

    def test_sin_ff_tras_el_original(self):
        base = bytearray(self.base)
        base[OFF_ITEM + 4] = 0xD9
        with self.assertRaises(ValueError):
            capacidad(ITEM, bytes(base))


class TestCapacidadFfTrasFin(_ConBase):
    """Si tras `fin` sigue habiendo FF, la última ranura no lo cruza."""

    tras_fin = 0xFF

    def test_ultima_ranura_no_cruza_fin(self):
        self.assertEqual(capacidad(ULTIMA), FIN_V12 - OFF_ULTIMA - 1)


class TestInsertarRanura(_ConBase):
    def test_mas_largo_que_en_dentro_de_ranura(self):
        e = {**CONFIG, "es": "Opciones"}
        rom, errores = insertar(self.base, [e], sin_acentos=False)
        self.assertEqual(errores, [])
        self.assertEqual(verificar_insercion(rom, [e], False), [])
        esperado = codificar("Opciones", "menu") + b"\xFF"
        self.assertEqual(rom[OFF_CONFIG:OFF_CONFIG + 9], esperado)
        # El resto de la ranura queda como en la base (FF).
        self.assertEqual(rom[OFF_CONFIG + 9:OFF_CONFIG + 16], b"\xFF" * 7)

    def test_ocupa_la_ranura_entera(self):
        e = {**ITEM, "es": "Objetos de vida"}   # 15 tiles
        rom, errores = insertar(self.base, [e], sin_acentos=False)
        self.assertEqual(errores, [])
        self.assertEqual(verificar_insercion(rom, [e], False), [])
        self.assertEqual(rom[OFF_ITEM + 15], 0xFF)
        self.assertEqual(rom[0x34D010:0x34D014], codificar("Abcd", "menu"))

    def test_no_cabe(self):
        e = {**ITEM, "es": "Objetos muy largos"}   # 18 tiles
        _, errores = insertar(self.base, [e], sin_acentos=False)
        self.assertEqual(len(errores), 1)
        self.assertIn("0x34D000", errores[0])
        self.assertIn("no cabe", errores[0])

    def test_mas_corto_rellena_d9_y_ff(self):
        e = {**ITEM, "es": "Obj"}
        rom, errores = insertar(self.base, [e], sin_acentos=False)
        self.assertEqual(errores, [])
        self.assertEqual(rom[OFF_ITEM:OFF_ITEM + 5], codificar("Obj", "menu") + b"\xD9\xFF")
        self.assertEqual(rom[OFF_ITEM + 5:OFF_ITEM + 16], b"\xFF" * 11)
        self.assertEqual(verificar_insercion(rom, [e], False), [])

    def test_ranura_32_con_acentos(self):
        e = {**POSADA, "es": "¡Bienvenidos a la posada, señor!"[:31]}
        rom, errores = insertar(self.base, [e], sin_acentos=False)
        self.assertEqual(errores, [])
        self.assertEqual(verificar_insercion(rom, [e], False), [])

    def test_sin_acentos(self):
        e = {**CONFIG, "es": "Opción ¿Sí?"}
        rom, errores = insertar(self.base, [e], sin_acentos=True)
        self.assertEqual(errores, [])
        self.assertEqual(verificar_insercion(rom, [e], True), [])
        esperado = codificar("Opcion Si?", "menu") + b"\xFF"
        self.assertEqual(rom[OFF_CONFIG:OFF_CONFIG + len(esperado)], esperado)

    def test_sin_ranura_sin_cambios(self):
        e = {**OBJETO, "es": "Pocion"}
        rom, errores = insertar(self.base, [e], sin_acentos=False)
        self.assertEqual(errores, [])
        self.assertEqual(rom[OFF_OBJETO:OFF_OBJETO + 8],
                         codificar("Pocion", "menu") + b"\xD9\xFF")
        _, errores = insertar(self.base, [{**OBJETO, "es": "Pocionaz"}], sin_acentos=False)
        self.assertEqual(len(errores), 1)

    def test_main_no_escribe_si_no_cabe(self):
        entradas = [{**ITEM, "es": "Objetos muy largos"}]
        with tempfile.TemporaryDirectory() as tmp:
            salida = Path(tmp) / "rom_mod.wsc"
            with mock.patch.object(compilar, "cargar_base", return_value=self.base), \
                 mock.patch.object(compilar, "leer_json", return_value=entradas), \
                 mock.patch.object(compilar, "RUTA_ROM_MOD", salida), \
                 contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(compilar.main(["--sin-acentos"]), 1)
            self.assertFalse(salida.exists())
            self.assertIn("0x34D000", err.getvalue())


class TestAvisoTiles(_ConBase):
    def _validar(self, entrada, es):
        return validar_lote({entrada["off"]: es}, {entrada["off"]: entrada}, {})

    def test_aviso_si_supera_al_en(self):
        errores, avisos = self._validar(CONFIG, "Opciones")
        self.assertEqual(errores, [])
        self.assertEqual(len(avisos), 1)
        self.assertIn("ocupa 8 tiles, el inglés 5", avisos[0])

    def test_sin_aviso_si_no_supera(self):
        self.assertEqual(self._validar(ITEM, "Obj"), ([], []))

    def test_error_si_no_cabe_en_la_ranura(self):
        errores, _ = self._validar(ITEM, "Objetos muy largos")
        self.assertEqual(len(errores), 1)
        self.assertIn("no cabe", errores[0])


@unittest.skipUnless(HAY_ROM, "ROM JP o IPS ausente")
class TestRomReal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = cargar_base()
        region = next(r for r in REGIONES if r["nombre"] == "menus-v12")
        cls.entradas = {e["off"]: e for e in extraer.extraer_cadenas(cls.base, region)}

    def test_43_cadenas_menu(self):
        self.assertEqual(len(self.entradas), 43)
        self.assertTrue(all(e["tipo"] == "menu" for e in self.entradas.values()))

    def test_capacidades_reales(self):
        cap = {off: capacidad(e, self.base) for off, e in self.entradas.items()}
        self.assertEqual(cap["0x34D000"], 15)    # Item, 16 B
        self.assertEqual(cap["0x34D050"], 15)    # Config, 16 B
        self.assertEqual(cap["0x34D110"], 31)    # Welcome to the inn!, 32 B
        self.assertEqual(cap["0x34D400"], 31)    # Please come again!, última
        self.assertTrue(all(c in (15, 31, 63) for c in cap.values()))

    def test_capacidad_nunca_menor_que_en(self):
        for e in self.entradas.values():
            self.assertGreaterEqual(capacidad(e, self.base), largo_original(e))

    def test_dialogo_corazones(self):
        region = next(r for r in REGIONES if r["nombre"] == "dialogos-2")
        self.assertEqual(region["inicio"], 0x35C100)
        dialogos = {e["off"]: e for e in extraer.extraer_cadenas(self.base, region)}
        self.assertEqual(dialogos["0x35C100"]["tipo"], "dialogo")
        self.assertTrue(dialogos["0x35C100"]["en"].startswith("If you lose all your{BR}hearts"))


if __name__ == "__main__":
    unittest.main()
