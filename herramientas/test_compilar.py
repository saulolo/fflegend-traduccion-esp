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
from fuente import (BYTES_TILE, FUENTE_PROLOGO, escribir_acentos, escribir_acentos_prologo,
                    off_tile)
from graficos import RUTA_GRAFICOS, a_tiles, escribir_graficos, leer_grafico
from rom_base import RUTA_IPS, RUTA_JP, cargar_base, crc32
from tabla import ACENTOS, ACENTOS_MAPA, codificar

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
    escribir_acentos_prologo(rom)
    escribir_graficos(rom)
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


OFF_ORIGINAL = 0x339379   # Suzaku doesn't go... (banco 0x33)
OFF_PROLOGO = 0x28D368    # fila "Translation by TowerReversed"
OFF_TITULO = 0x2F800C     # tira "PUSH ANY BUTTON"


def _mapa(rom: bytearray, off: int, tiles: bytes, ancho: int, relleno: int, alto: int) -> None:
    """Escribe una fila de mapa (byte bajo = tile, byte alto = `alto`)."""
    for i, t in enumerate(tiles.ljust(ancho, bytes([relleno]))):
        rom[off + 2 * i:off + 2 * i + 2] = bytes([t, alto])


class TestInsertarSpec06(unittest.TestCase):
    def setUp(self):
        self.original = _e(OFF_ORIGINAL, "original", "Suzaku doesn't go{BR}underground.")
        self.prologo = _e(OFF_PROLOGO, "mapa", "Translation by TowerReversed")
        self.titulo = _e(OFF_TITULO, "titulo", "PUSH ANY BUTTON")
        rom = bytearray(0x400000)
        datos = codificar(self.original["en"], "original")
        rom[OFF_ORIGINAL:OFF_ORIGINAL + len(datos) + 1] = datos + b"\x00"
        _mapa(rom, OFF_PROLOGO, codificar(self.prologo["en"], "mapa"), 28, 0x00, 0x28)
        _mapa(rom, OFF_TITULO, codificar(self.titulo["en"], "titulo"), 26, 0x05, 0x20)
        self.base = bytes(rom)
        self.largo = len(datos)

    def _insertar(self, entrada, es, sin_acentos=False):
        e = {**entrada, "es": es}
        rom, errores = insertar(self.base, [e], sin_acentos)
        self.assertEqual(errores, [])
        self.assertEqual(verificar_insercion(rom, [e], sin_acentos), [])
        return rom

    def test_original_relleno_ff_y_conserva_fin(self):
        rom = self._insertar(self.original, "Suzaku no baja{BR}al subsuelo.")
        tramo = rom[OFF_ORIGINAL:OFF_ORIGINAL + self.largo + 1]
        nuevo = codificar("Suzaku no baja{BR}al subsuelo.", "original")
        self.assertEqual(tramo, nuevo + b"\xFF" * (self.largo - len(nuevo)) + b"\x00")

    def test_original_translitera_siempre(self):
        rom = self._insertar(self.original, "¡Está aquí!")
        self.assertEqual(rom[OFF_ORIGINAL:OFF_ORIGINAL + 9], codificar("Esta aqui", "original"))

    def test_mapa_solo_bytes_bajos(self):
        for sin_acentos in (False, True):
            with self.subTest(sin_acentos=sin_acentos):
                rom = self._insertar(self.prologo, "  Inglés por TowerReversed", sin_acentos)
                fila = slice(OFF_PROLOGO, OFF_PROLOGO + 56)
                self.assertEqual(rom[fila][1::2], self.base[fila][1::2])       # atributos 0x28
                e = 0x01 if not sin_acentos else codificar("e", "mapa")[0]
                self.assertEqual(rom[OFF_PROLOGO + 2 * 6], e)                 # "Ingl[é]s"

    def test_titulo(self):
        rom = self._insertar(self.titulo, "PULSA UN BOTÓN")
        tira = rom[OFF_TITULO:OFF_TITULO + 52]
        self.assertEqual(tira[0::2], codificar("PULSA UN BOTÓN", "titulo").ljust(26, b"\x05"))
        self.assertEqual(set(tira[1::2]), {0x20})
        rom = self._insertar(self.titulo, "PULSA UN BOTÓN", sin_acentos=True)
        self.assertEqual(rom[OFF_TITULO + 2 * 12], 0x14)                      # Ó -> O

    def test_titulo_sin_glifo(self):
        _, errores = insertar(self.base, [{**self.titulo, "es": "EMPEZAR"}], False)
        self.assertEqual(len(errores), 1)
        self.assertIn("glifo desconocido", errores[0])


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
        tiles |= {FUENTE_PROLOGO + t * BYTES_TILE + k
                  for t in ACENTOS_MAPA.values() for k in range(BYTES_TILE)}
        for ruta in RUTA_GRAFICOS.glob("*.txt"):
            grafico = leer_grafico(ruta)
            tiles |= set(range(grafico["offset"], grafico["offset"] + len(a_tiles(grafico))))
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
