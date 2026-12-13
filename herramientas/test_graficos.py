import tempfile
import unittest
from pathlib import Path

from fuente import desempaquetar
from graficos import RUTA_GRAFICOS, a_tiles, escribir_graficos, leer_grafico
from rom_base import RUTA_IPS, RUTA_JP, cargar_base

HAY_ROM = RUTA_JP.is_file() and RUTA_IPS.is_file()


def _texto(filas: list[str], offset=0x100, celda=16, color=1) -> str:
    return (f"; prueba\noffset: 0x{offset:X}\nancho: {len(filas[0])}\nalto: {len(filas)}\n"
            f"celda: {celda}\ncolor: {color}\n" + "\n".join(filas) + "\n")


class TestFormato(unittest.TestCase):
    def _leer(self, texto: str) -> dict:
        ruta = Path(self.enterContext(tempfile.TemporaryDirectory())) / "g.txt"
        ruta.write_text(texto, encoding="utf-8")
        return leer_grafico(ruta)

    def test_lee_cabecera_y_filas(self):
        g = self._leer(_texto(["." * 16] * 16, offset=0x27CE20, color=15))
        self.assertEqual((g["offset"], g["ancho"], g["alto"], g["celda"], g["color"]),
                         (0x27CE20, 16, 16, 16, 15))

    def test_errores(self):
        bien = ["." * 16] * 16
        for texto in (_texto(["." * 16] * 15),                       # filas de menos
                      _texto(["." * 15] * 16),                       # ancho no múltiplo
                      _texto(["x" * 16] + bien[1:]),                 # carácter raro
                      _texto(bien, color=0),                         # color fuera de rango
                      _texto(bien, celda=4),                         # celda inválida
                      _texto(bien).replace("color: 1\n", ""),        # falta clave
                      _texto(bien).replace("celda", "celdas")):      # clave desconocida
            with self.subTest(texto=texto[:60]), self.assertRaises(ValueError):
                self._leer(texto)


class TestTiles(unittest.TestCase):
    def test_orden_de_celda_16(self):
        # Un píxel en la esquina de cada cuadrante de una celda de 16×16.
        filas = [["."] * 16 for _ in range(16)]
        for x, y in ((0, 0), (8, 0), (0, 8), (8, 8)):
            filas[y][x] = "#"
        filas[1][9] = "#"                                   # marca extra en TR
        g = {"ancho": 16, "alto": 16, "celda": 16, "color": 3,
             "filas": ["".join(f) for f in filas]}
        datos = a_tiles(g)
        self.assertEqual(len(datos), 4 * 32)
        tiles = [desempaquetar(datos[i * 32:(i + 1) * 32]) for i in range(4)]
        self.assertEqual([t[0][0] for t in tiles], [3, 3, 3, 3])     # TL, TR, BL, BR
        self.assertEqual(tiles[1][1][1], 3)                          # la marca está en TR
        self.assertEqual(tiles[2][1][1], 0)

    def test_celda_8(self):
        g = {"ancho": 16, "alto": 8, "celda": 8, "color": 5, "filas": ["#" + "." * 15] * 8}
        datos = a_tiles(g)
        self.assertEqual(len(datos), 2 * 32)
        self.assertEqual(desempaquetar(datos[:32])[0][0], 5)
        self.assertEqual(set(datos[32:]), {0})

    def test_escribir_solo_su_tramo(self):
        carpeta = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (carpeta / "a.txt").write_text(_texto(["#" * 16] * 16, offset=0x40), encoding="utf-8")
        rom = bytearray(b"\xAA" * 0x200)
        self.assertEqual(escribir_graficos(rom, carpeta), [carpeta / "a.txt"])
        self.assertEqual(rom[:0x40], b"\xAA" * 0x40)
        self.assertEqual(rom[0x40:0xC0], b"\x11" * 0x80)
        self.assertEqual(rom[0xC0:], b"\xAA" * 0x140)

    def test_fuera_de_la_rom(self):
        carpeta = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (carpeta / "a.txt").write_text(_texto(["#" * 16] * 16, offset=0x1F0), encoding="utf-8")
        with self.assertRaises(ValueError):
            escribir_graficos(bytearray(0x200), carpeta)


class TestSombra(unittest.TestCase):
    def test_sombra_a_la_derecha_y_debajo(self):
        g = {"filas": ["#" + "." * 7] + ["." * 8] * 7, "color": 2, "sombra": 1, "celda": 8,
             "ancho": 8, "alto": 8}
        pixeles = desempaquetar(a_tiles(g))
        self.assertEqual(pixeles[0][:3], [2, 1, 0])
        self.assertEqual(pixeles[1][:2], [1, 0])

    def test_sin_sombra_solo_tinta(self):
        g = {"filas": ["#" + "." * 7] + ["." * 8] * 7, "color": 2, "celda": 8,
             "ancho": 8, "alto": 8}
        self.assertEqual(desempaquetar(a_tiles(g))[0][:2], [2, 0])


class TestGraficosDelRepo(unittest.TestCase):
    def setUp(self):
        self.graficos = {r.name: leer_grafico(r) for r in sorted(RUTA_GRAFICOS.glob("*.txt"))}

    def test_archivos(self):
        self.assertEqual(sorted(self.graficos),
                         ["galeria_a.txt", "galeria_i.txt"]
                         + [f"intro{n}.txt" for n in range(1, 9)] + ["titulo_O.txt"])

    def test_sin_solape(self):
        tramos = sorted((g["offset"], g["offset"] + len(a_tiles(g))) for g in self.graficos.values())
        for (_, fin), (ini, _) in zip(tramos, tramos[1:]):
            self.assertLessEqual(fin, ini)

    @unittest.skipUnless(HAY_ROM, "ROM JP o IPS ausente")
    def test_mismo_tamano_y_color_que_el_original(self):
        """Cada gráfico ocupa los tiles del original y usa sus mismos colores de tinta y sombra."""
        base = cargar_base()
        for nombre, g in self.graficos.items():
            with self.subTest(nombre=nombre):
                n = len(a_tiles(g))
                original = base[g["offset"]:g["offset"] + n]
                colores = {v for i in range(0, n, 32)
                           for fila in desempaquetar(original[i:i + 32]) for v in fila} - {0}
                self.assertEqual(colores, {g["color"], g.get("sombra", g["color"])})
                if nombre.startswith("intro"):
                    # Tras los tiles va su mapa de 2 filas (`00 08 01 08 04 08…` o desde 0x40).
                    mapa = base[g["offset"] + n:g["offset"] + n + 4]
                    self.assertEqual(mapa[1::2], b"\x08\x08")


if __name__ == "__main__":
    unittest.main()
