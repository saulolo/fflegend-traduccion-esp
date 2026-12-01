import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import compilar
from compilar import (
    checksum,
    codificar_es,
    con_checksum,
    espacio_disponible,
    insertar,
    quitar_acentos,
    verificar_insercion,
)
from fuente import BYTES_TILE, escribir_acentos, off_tile
from rom_base import RUTA_IPS, RUTA_JP, cargar_base, crc32
from tabla import ACENTOS, codificar

HAY_ROM = RUTA_JP.is_file() and RUTA_IPS.is_file()

# Offsets reales de cada región, usados sobre una ROM sintética del mismo tamaño.
OFF_OBJETO = 0x394BE0    # Potion (registro de 8 B)
OFF_DIALOGO = 0x354BA8   # Welcome, ...
OFF_MENU = 0x39729E      # Goblin


def _rom_sintetica(entradas: list[dict]) -> bytes:
    """ROM de 4 MB con el `en` de cada entrada codificado en su `off` y su terminador."""
    rom = bytearray(b"\x00" * 0x400000)
    for e in entradas:
        off = int(e["off"], 16)
        modo = "dialogo" if e["tipo"] == "dialogo" else "menu"
        datos = codificar(e["en"], modo)
        if e["tipo"] == "objeto":
            datos = datos.ljust(7, b"\xD9")
        fin = b"\x00" if modo == "dialogo" else b"\xFF"
        rom[off:off + len(datos) + 1] = datos + fin
    return bytes(rom)


def _con_fuente(base: bytes) -> bytes:
    """`base` con los glifos de acentos escritos (lo que hace insertar sin --sin-acentos)."""
    rom = bytearray(base)
    escribir_acentos(rom)
    return bytes(rom)


def _e(off, tipo, en, es=""):
    return {"off": f"0x{off:06X}", "tipo": tipo, "en": en, "es": es}


class TestInsertar(unittest.TestCase):
    def setUp(self):
        self.objeto = _e(OFF_OBJETO, "objeto", "Potion")
        self.dialogo = _e(OFF_DIALOGO, "dialogo", "Welcome,{BR}friends.")
        self.menu = _e(OFF_MENU, "menu", "Goblin  ")
        self.base = _rom_sintetica([self.objeto, self.dialogo, self.menu])

    def test_espacio_disponible(self):
        self.assertEqual(espacio_disponible(self.objeto), 7)
        self.assertEqual(espacio_disponible(self.dialogo), 17)
        self.assertEqual(espacio_disponible(self.menu), 8)

    def test_relleno_objeto(self):
        rom, errores = insertar(self.base, [{**self.objeto, "es": "Pocion"}], False)
        self.assertEqual(errores, [])
        self.assertEqual(rom[OFF_OBJETO:OFF_OBJETO + 8], codificar("Pocion", "menu") + b"\xD9\xFF")

    def test_relleno_dialogo_con_espacio_no_terminador(self):
        rom, errores = insertar(self.base, [{**self.dialogo, "es": "Hola."}], False)
        self.assertEqual(errores, [])
        tramo = rom[OFF_DIALOGO:OFF_DIALOGO + 18]
        self.assertEqual(tramo, codificar("Hola.", "dialogo") + b"\xF9" * 12 + b"\x00")

    def test_relleno_menu(self):
        rom, _ = insertar(self.base, [{**self.menu, "es": "Ogro"}], False)
        self.assertEqual(rom[OFF_MENU:OFF_MENU + 9], codificar("Ogro", "menu") + b"\xD9" * 4 + b"\xFF")

    def test_cabe_justo(self):
        _, errores = insertar(self.base, [{**self.objeto, "es": "Pocion7"}], False)
        self.assertEqual(errores, [])

    def test_no_cabe(self):
        _, errores = insertar(self.base, [{**self.objeto, "es": "Pocion grande"}], False)
        self.assertEqual(len(errores), 1)
        self.assertIn("0x394BE0", errores[0])
        self.assertIn("13 bytes, disponible 7", errores[0])

    def test_glifo_desconocido(self):
        _, errores = insertar(self.base, [{**self.objeto, "es": "Po€ion"}], False)
        self.assertEqual(len(errores), 1)
        self.assertIn("glifo desconocido", errores[0])

    def test_acentos_con_su_tile(self):
        rom, errores = insertar(self.base, [{**self.objeto, "es": "Poción"}], False)
        self.assertEqual(errores, [])
        self.assertEqual(rom[OFF_OBJETO + 4], ACENTOS["ó"])
        dialogo = {**self.dialogo, "es": "¡Hola!"}
        rom, errores = insertar(self.base, [dialogo], False)
        self.assertEqual(errores, [])
        self.assertEqual(rom[OFF_DIALOGO], ACENTOS["¡"] + 0x20)
        self.assertEqual(verificar_insercion(rom, [dialogo], False), [])

    def test_sin_glifo_se_translitera(self):
        rom, errores = insertar(self.base, [{**self.objeto, "es": "Ñu Íd"}], False)
        self.assertEqual(errores, [])
        self.assertEqual(rom[OFF_OBJETO:OFF_OBJETO + 5], codificar("Nu Id", "menu"))

    def test_igual_a_en_es_noop(self):
        rom, errores = insertar(self.base, [{**self.objeto, "es": "Potion"}], False)
        self.assertEqual(errores, [])
        self.assertTrue(rom == _con_fuente(self.base))

    def test_sin_es_no_toca(self):
        rom, errores = insertar(self.base, [self.objeto, self.dialogo], False)
        self.assertEqual(errores, [])
        self.assertTrue(rom == _con_fuente(self.base))
        rom, errores = insertar(self.base, [self.objeto, self.dialogo], True)
        self.assertTrue(rom == self.base)

    def test_no_modifica_la_base(self):
        copia = bytes(self.base)
        insertar(self.base, [{**self.objeto, "es": "Pocion"}], False)
        self.assertEqual(self.base, copia)

    def test_verificacion(self):
        entradas = [{**self.objeto, "es": "Pocion"}, {**self.dialogo, "es": "Hola,{BR}amigos."}]
        rom, _ = insertar(self.base, entradas, False)
        self.assertEqual(verificar_insercion(rom, entradas, False), [])
        errores = verificar_insercion(self.base, entradas, False)
        self.assertEqual(len(errores), 2)


class TestSinAcentos(unittest.TestCase):
    def test_transliteracion(self):
        self.assertEqual(quitar_acentos("¿Año? ¡Pingüino! ÁÉÍÓÚÜÑ"), "Ano? Pinguino! AEIOUUN")

    def test_pocion(self):
        objeto = _e(OFF_OBJETO, "objeto", "Potion", "Poción")
        self.assertEqual(codificar_es(objeto, True), codificar("Pocion", "menu"))
        self.assertEqual(codificar_es(objeto, False)[4], ACENTOS["ó"])
        base = _rom_sintetica([objeto])
        rom, errores = insertar(base, [objeto], True)
        self.assertEqual(errores, [])
        self.assertEqual(verificar_insercion(rom, [objeto], True), [])


class TestChecksum(unittest.TestCase):
    def test_suma_16_bits(self):
        rom = bytes([0xFF] * 0x102) + b"\xAA\xBB"
        self.assertEqual(checksum(rom), (0xFF * 0x102) & 0xFFFF)

    def test_footer_le(self):
        rom = bytes([1, 2, 3, 0x00, 0x00])
        self.assertEqual(con_checksum(rom), bytes([1, 2, 3, 6, 0]))
        rom = bytes([0xFF] * 0x200) + b"\x00\x00"
        self.assertEqual(con_checksum(rom)[-2:], (0xFF * 0x200 & 0xFFFF).to_bytes(2, "little"))


def _crc_originales() -> dict[str, int]:
    return {str(p): crc32(p.read_bytes()) for p in Path("original").rglob("*") if p.is_file()}


@unittest.skipUnless(HAY_ROM, "ROM JP o IPS ausente")
class TestRomReal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = cargar_base()

    def _compilar(self, entradas: list[dict], *args: str) -> tuple[int, Path, str]:
        """Ejecuta main() con un texto.json y una salida temporales."""
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        texto, salida = tmp / "texto.json", tmp / "rom_mod.wsc"
        texto.write_text(json.dumps(entradas, ensure_ascii=False), encoding="utf-8")
        err = io.StringIO()
        with mock.patch.object(compilar, "RUTA_TEXTO", texto), \
                mock.patch.object(compilar, "RUTA_ROM_MOD", salida), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            codigo = compilar.main(list(args))
        return codigo, salida, err.getvalue()

    def test_sin_es_identica_salvo_checksum(self):
        codigo, salida, _ = self._compilar([_e(OFF_OBJETO, "objeto", "Potion")], "--sin-acentos")
        self.assertEqual(codigo, 0)
        rom = salida.read_bytes()
        self.assertTrue(rom[:-2] == self.base[:-2])
        self.assertEqual(int.from_bytes(rom[-2:], "little"), checksum(rom))

    def test_con_acentos_solo_cambia_la_fuente(self):
        codigo, salida, _ = self._compilar([_e(OFF_OBJETO, "objeto", "Potion")])
        self.assertEqual(codigo, 0)
        rom = salida.read_bytes()
        tiles = {off_tile(t) + k for t in ACENTOS.values() for k in range(BYTES_TILE)}
        distintos = {i for i in range(len(rom) - 2) if rom[i] != self.base[i]}
        self.assertTrue(distintos)
        self.assertLessEqual(distintos, tiles)

    def test_elixir_mismos_8_bytes(self):
        codigo, salida, _ = self._compilar([_e(0x394C20, "objeto", "Elixir", "Elixir")])
        self.assertEqual(codigo, 0)
        self.assertEqual(salida.read_bytes()[0x394C20:0x394C28], self.base[0x394C20:0x394C28])

    def test_no_cabe_no_escribe(self):
        codigo, salida, err = self._compilar([_e(0x394C20, "objeto", "Elixir", "Elixir grande")])
        self.assertEqual(codigo, 1)
        self.assertIn("0x394C20", err)
        self.assertFalse(salida.exists())

    def test_glifo_desconocido_no_escribe(self):
        codigo, salida, _ = self._compilar([_e(OFF_OBJETO, "objeto", "Potion", "Po€ion")])
        self.assertEqual(codigo, 1)
        self.assertFalse(salida.exists())

    def test_pocion_con_y_sin_acentos(self):
        entrada = _e(OFF_OBJETO, "objeto", "Potion", "Poción")
        codigo, salida, _ = self._compilar([entrada])
        self.assertEqual(codigo, 0)
        self.assertEqual(salida.read_bytes()[OFF_OBJETO:OFF_OBJETO + 7],
                         codificar("Poción", "menu") + bytes([0xD9]))
        salida.unlink()
        codigo, salida, _ = self._compilar([entrada], "--sin-acentos")
        self.assertEqual(codigo, 0)
        self.assertEqual(salida.read_bytes()[OFF_OBJETO:OFF_OBJETO + 7],
                         codificar("Pocion", "menu") + b"\xD9")

    def test_original_no_cambia(self):
        antes = _crc_originales()
        self._compilar([_e(OFF_OBJETO, "objeto", "Potion", "Pocion")])
        self.assertEqual(_crc_originales(), antes)


if __name__ == "__main__":
    unittest.main()
