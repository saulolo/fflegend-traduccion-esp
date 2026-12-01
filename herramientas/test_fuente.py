import tempfile
import unittest
from pathlib import Path

from fuente import (
    BYTES_TILE,
    FUENTE,
    FUENTE_PROLOGO,
    N_TILES_PROLOGO,
    RUTA_ACENTOS,
    SOMBRA,
    TINTA,
    con_sombra,
    desempaquetar,
    dibujar_tile,
    empaquetar,
    escribir_acentos,
    escribir_acentos_prologo,
    leer_glifos,
    off_tile,
)
from rom_base import RUTA_IPS, RUTA_JP, cargar_base
from tabla import ACENTOS, ACENTOS_MAPA, ESPACIO, GLIFOS

HAY_ROM = RUTA_JP.is_file() and RUTA_IPS.is_file()
FONDO = [[9 + (x + y) % 3 for x in range(8)] for y in range(8)]   # textura sintética
CUADRO = ["##......", "##......"] + ["........"] * 6


class TestFormato(unittest.TestCase):
    def _leer(self, texto: str) -> dict:
        ruta = Path(self.enterContext(tempfile.TemporaryDirectory())) / "a.txt"
        ruta.write_text(texto, encoding="utf-8")
        return leer_glifos(ruta)

    def test_lee_bloques_y_comentarios(self):
        glifos = self._leer("; comentario\n\ná\n" + "\n".join(["........"] * 8) + "\n")
        self.assertEqual(list(glifos), ["á"])
        self.assertEqual(len(glifos["á"]), 8)

    def test_errores_de_formato(self):
        for texto in ("á\n" + "\n".join(["........"] * 7),            # 7 filas
                      "á\n" + "\n".join(["....x..."] * 8),              # carácter raro
                      "........\n",                                     # fila sin glifo
                      "á\n" + "\n".join(["........"] * 8) + "\ná\n"):   # repetido
            with self.subTest(texto=texto[:12]), self.assertRaises(ValueError):
                self._leer(texto)

    def test_archivo_del_repo_completo(self):
        self.assertEqual(set(leer_glifos(RUTA_ACENTOS)), set(ACENTOS))


class TestDibujo(unittest.TestCase):
    def test_empaquetado_reversible(self):
        self.assertEqual(desempaquetar(empaquetar(FONDO)), FONDO)

    def test_sombra_derecha_y_abajo(self):
        g = con_sombra(CUADRO)
        self.assertEqual(g[0][:3], [TINTA, TINTA, SOMBRA])
        self.assertEqual(g[2][:3], [SOMBRA, SOMBRA, None])
        self.assertIsNone(g[2][2])     # sin sombra en diagonal

    def test_conserva_fondo_y_borra_glifo_viejo(self):
        viejo = [fila[:] for fila in FONDO]
        viejo[5][5] = TINTA            # tinta del glifo anterior
        liso = [[0xA] * 8 for _ in range(8)]
        nuevo = desempaquetar(dibujar_tile(empaquetar(viejo), empaquetar(liso), CUADRO))
        self.assertEqual(nuevo[0][0], TINTA)
        self.assertEqual(nuevo[0][2], SOMBRA)
        self.assertEqual(nuevo[7][7], FONDO[7][7])   # textura del tile original
        self.assertEqual(nuevo[5][5], 0xA)            # tinta vieja -> fondo del espacio

    def test_off_tile(self):
        self.assertEqual(off_tile(0x0A), 0x3901C0)
        with self.assertRaises(ValueError):
            off_tile(0x100)


class TestEscribir(unittest.TestCase):
    def setUp(self):
        self.rom = bytearray(FUENTE + 256 * BYTES_TILE)
        for t in range(256):
            self.rom[off_tile(t):off_tile(t) + BYTES_TILE] = empaquetar(FONDO)

    def test_solo_tiles_de_acentos(self):
        antes = bytes(self.rom)
        escritos = escribir_acentos(self.rom)
        self.assertEqual(sorted(escritos), sorted(ACENTOS.values()))
        distintos = {i // BYTES_TILE - FUENTE // BYTES_TILE
                     for i in range(FUENTE, len(self.rom)) if self.rom[i] != antes[i]}
        self.assertEqual(distintos, set(ACENTOS.values()))

    def test_glifo_dibujado(self):
        escribir_acentos(self.rom, {**{c: ["........"] * 8 for c in ACENTOS}, "á": CUADRO})
        t = ACENTOS["á"]
        px = desempaquetar(self.rom[off_tile(t):off_tile(t) + BYTES_TILE])
        self.assertEqual(px[0][:3], [TINTA, TINTA, SOMBRA])

    def test_falta_o_sobra_glifo(self):
        glifos = {c: ["........"] * 8 for c in ACENTOS}
        for prueba in ({k: v for k, v in glifos.items() if k != "á"}, {**glifos, "ü": glifos["á"]}):
            with self.subTest(n=len(prueba)), self.assertRaises(ValueError):
                escribir_acentos(bytearray(self.rom), prueba)


class TestPrologo(unittest.TestCase):
    """Acentos en la fuente del prólogo (fondo 0, tiles vacíos)."""

    def test_solo_tiles_de_acentos_mapa(self):
        rom = bytearray(0x400000)
        escritos = escribir_acentos_prologo(rom)
        self.assertEqual(sorted(escritos), sorted(ACENTOS_MAPA.values()))
        tiles = {FUENTE_PROLOGO + t * BYTES_TILE + k for t in escritos for k in range(BYTES_TILE)}
        distintos = {i for i, b in enumerate(rom) if b}
        self.assertTrue(distintos)
        self.assertLessEqual(distintos, tiles)
        # Fondo 0, tinta y sombra como la fuente del prólogo.
        colores = {v for t in escritos for fila in desempaquetar(
            rom[FUENTE_PROLOGO + t * BYTES_TILE:FUENTE_PROLOGO + (t + 1) * BYTES_TILE]) for v in fila}
        self.assertEqual(colores, {0, SOMBRA, TINTA})

    def test_tile_ocupado(self):
        rom = bytearray(0x400000)
        rom[FUENTE_PROLOGO + ACENTOS_MAPA["é"] * BYTES_TILE] = 0x22
        with self.assertRaises(ValueError):
            escribir_acentos_prologo(rom)

    @unittest.skipUnless(HAY_ROM, "falta original/ (ROM JP + parche v1.2)")
    def test_tiles_libres_en_la_rom(self):
        base = cargar_base()
        for t in ACENTOS_MAPA.values():
            off = FUENTE_PROLOGO + t * BYTES_TILE
            self.assertEqual(base[off:off + BYTES_TILE], bytes(BYTES_TILE), hex(t))
        self.assertLess(max(ACENTOS_MAPA.values()), N_TILES_PROLOGO)


@unittest.skipUnless(HAY_ROM, "falta original/ (ROM JP + parche v1.2)")
class TestRomReal(unittest.TestCase):
    def test_glifos_originales_intactos(self):
        base = cargar_base()
        rom = bytearray(base)
        escribir_acentos(rom)
        libres = set(ACENTOS.values())
        for t in list(GLIFOS) + [ESPACIO["menu"]]:
            if t not in libres:
                self.assertEqual(rom[off_tile(t):off_tile(t) + 32], base[off_tile(t):off_tile(t) + 32])

    def test_fondo_conservado(self):
        base = cargar_base()
        rom = bytearray(base)
        escribir_acentos(rom)
        for t in ACENTOS.values():
            viejo = desempaquetar(base[off_tile(t):off_tile(t) + 32])
            nuevo = desempaquetar(bytes(rom[off_tile(t):off_tile(t) + 32]))
            for y in range(8):
                for x in range(8):
                    if nuevo[y][x] not in (TINTA, SOMBRA) and viejo[y][x] not in (TINTA, SOMBRA):
                        self.assertEqual(nuevo[y][x], viejo[y][x])


if __name__ == "__main__":
    unittest.main()
