"""SPEC 09: clave `hasta` de una región (capacidad ampliada sobre bytes muertos)."""

import unittest

from aplicar_lote import validar_lote
from compilar import insertar, tramo_a_escribir, verificar_insercion
from extraer import REGIONES, capacidad, crece, extraer_cadenas, largo_original
from rom_base import RUTA_IPS, RUTA_JP, cargar_base
from tabla import codificar

HAY_ROM = RUTA_JP.is_file() and RUTA_IPS.is_file()

# Región sintética fuera de todas las reales: "Item list full!" seguido de una cadena
# muerta ("Discard?") que se puede pisar hasta `HASTA`.
OFF = 0x3A0000
FIN = OFF + 13            # 12 tiles + FF
HASTA = OFF + 21          # 20 tiles + FF
REGION = {"nombre": "prueba-hasta", "tipo": "menu", "modo": "menu",
          "inicio": OFF, "fin": FIN, "sin_dudoso": True, "hasta": HASTA}
EN = "Item {li}{st} fu{ll}!"
ENTRADA = {"off": f"0x{OFF:06X}", "tipo": "menu", "en": EN, "es": ""}
MUERTA = codificar("D{is}card?", "menu") + b"\xFF"
TRAS = b"\x36\xA0\x27\xC8"      # código tras la cadena muerta


def _rom() -> bytes:
    rom = bytearray(b"\x00" * 0x400000)
    datos = codificar(EN, "menu") + b"\xFF"
    rom[OFF:OFF + len(datos)] = datos
    rom[FIN:FIN + len(MUERTA)] = MUERTA
    rom[HASTA:HASTA + len(TRAS)] = TRAS
    return bytes(rom)


class _ConRegion(unittest.TestCase):
    def setUp(self):
        REGIONES.append(REGION)
        self.addCleanup(REGIONES.remove, REGION)
        self.base = _rom()


class TestCapacidad(_ConRegion):
    def test_crece(self):
        self.assertTrue(crece(REGION))
        self.assertTrue(crece({"ranura": True}))
        self.assertFalse(crece({"nombre": "x"}))

    def test_capacidad_hasta(self):
        self.assertEqual(largo_original(ENTRADA), 12)
        self.assertEqual(capacidad(ENTRADA), 20)

    def test_tramo_mas_largo_que_en(self):
        datos = codificar("¡Inventario lleno!", "menu")
        self.assertEqual(tramo_a_escribir(ENTRADA, datos), datos + b"\xFF")

    def test_tramo_mas_corto_rellena_hasta_en(self):
        datos = codificar("¡Lleno!", "menu")
        self.assertEqual(tramo_a_escribir(ENTRADA, datos), datos + b"\xD9" * 5 + b"\xFF")


class TestInsertar(_ConRegion):
    def test_inserta_sobre_la_cadena_muerta(self):
        e = {**ENTRADA, "es": "Inventario lleno!!"}     # 18 tiles (sin ¡ por --sin-acentos)
        rom, errores = insertar(self.base, [e], sin_acentos=True)
        self.assertEqual(errores, [])
        self.assertEqual(verificar_insercion(rom, [e], True), [])
        self.assertEqual(rom[OFF + 18], 0xFF)
        # Lo que sigue al FF nuevo queda como en la base, y el código tras `hasta` intacto.
        self.assertEqual(rom[OFF + 19:HASTA], self.base[OFF + 19:HASTA])
        self.assertEqual(rom[HASTA:HASTA + len(TRAS)], TRAS)

    def test_ocupa_hasta_el_limite(self):
        e = {**ENTRADA, "es": "Inventario completo"[:20].ljust(20, "!")}
        rom, errores = insertar(self.base, [e], sin_acentos=True)
        self.assertEqual(errores, [])
        self.assertEqual(rom[HASTA - 1], 0xFF)
        self.assertEqual(rom[HASTA:HASTA + len(TRAS)], TRAS)

    def test_no_cabe(self):
        e = {**ENTRADA, "es": "Inventario completo!!"}   # 21 tiles
        _, errores = insertar(self.base, [e], sin_acentos=True)
        self.assertEqual(len(errores), 1)
        self.assertIn("no cabe", errores[0])

    def test_aviso_tiles(self):
        errores, avisos = validar_lote({ENTRADA["off"]: "¡Inventario lleno!"},
                                       {ENTRADA["off"]: ENTRADA}, {})
        self.assertEqual(errores, [])
        self.assertTrue(any("ocupa 18 tiles, el inglés 12" in a for a in avisos))


@unittest.skipUnless(HAY_ROM, "ROM JP o IPS ausente")
class TestRegionesReales(unittest.TestCase):
    """Regiones de la SPEC 09 sobre la base JP + v1.2."""

    @classmethod
    def setUpClass(cls):
        cls.base = cargar_base()
        cls.entradas = {}
        for nombre in ("cofre-lleno", "cofre-v12", "carne"):
            region = next(r for r in REGIONES if r["nombre"] == nombre)
            for e in extraer_cadenas(cls.base, region):
                cls.entradas[e["off"]] = e

    def test_entradas(self):
        self.assertEqual(len(self.entradas), 12)
        self.assertEqual(self.entradas["0x358269"]["en"], "Item {li}{st} fu{ll}!")
        self.assertEqual(self.entradas["0x35C080"]["en"], "D{is}card wh{ic}h?")
        self.assertEqual(self.entradas["0x35C090"]["en"], " acquired.")
        self.assertEqual(self.entradas["0x381A47"]["en"], "Eat")
        self.assertEqual(self.entradas["0x381A55"]["en"], "Now:")
        self.assertTrue(all(e["tipo"] == "menu" for e in self.entradas.values()))

    def test_capacidades(self):
        cap = {off: capacidad(e, self.base) for off, e in self.entradas.items()}
        self.assertEqual(cap["0x358269"], 20)
        self.assertEqual(cap["0x35C080"], 15)
        self.assertEqual(cap["0x35C090"], 15)
        self.assertEqual(cap["0x381A4B"], 4)     # Don't

    def test_bytes_muertos_en_la_base(self):
        # ` acquired` muerto antes, `Discard?` muerto después, código tras 0x35827E.
        self.assertEqual(self.base[0x358260:0x358269], codificar(" acqu{ir}ed", "menu") + b"\xFF")
        self.assertEqual(self.base[0x358276:0x35827E], codificar("D{is}card?", "menu") + b"\xFF")


if __name__ == "__main__":
    unittest.main()
