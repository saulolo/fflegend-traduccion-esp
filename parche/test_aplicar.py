"""Pruebas de parche/aplicar.py (SPEC 10). Ejecutar desde la raíz:
python -m unittest discover parche

Las sintéticas usan un manifiesto y unos .bps de prueba en una carpeta temporal.
Las reales usan las ROMs de original/ y parche/bps/ (python parche/build_patch.py);
se saltan si faltan.
"""
import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import aplicar  # noqa: E402
import bps  # noqa: E402

TAM = 4096


def sha1(datos):
    return hashlib.sha1(datos).hexdigest()


class TestSintetico(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.origen = bytes(range(256)) * (TAM // 256)
        destino = bytearray(self.origen)
        destino[100:120] = "Poción".encode("utf-8").ljust(20, b" ")
        self.destino = bytes(destino)
        (self.dir / "p.bps").write_bytes(bps.crear_bps(self.origen, self.destino))
        manifest = {"version": "1.0", "tamano": TAM, "destino_sha1": sha1(self.destino),
                    "entradas": {sha1(self.origen): {"nombre": "inglesa", "bps": "p.bps"}}}
        (self.dir / "parches.json").write_text(json.dumps(manifest), encoding="utf-8")
        self.entrada = self.dir / "juego.wsc"
        self.entrada.write_bytes(self.origen)
        self.salida = self.dir / "juego (Español).wsc"

    def tearDown(self):
        self.tmp.cleanup()

    def aplicar(self, entrada=None, salida=None, progress=None):
        aplicar.apply_patch(str(entrada or self.entrada), str(salida or self.salida),
                            progress, carpeta=str(self.dir))

    def error(self, texto, **kw):
        with self.assertRaisesRegex(aplicar.PatchError, texto):
            self.aplicar(**kw)
        self.assertFalse(self.salida.exists())

    def test_ok(self):
        pasos = []
        self.aplicar(progress=lambda x, t: pasos.append((x, t)))
        self.assertEqual(self.salida.read_bytes(), self.destino)
        self.assertEqual(self.entrada.read_bytes(), self.origen)
        self.assertEqual(pasos[0], (0.0, "Comprobando la ROM…"))
        self.assertEqual(pasos[-1], (1.0, "¡Listo!"))
        self.assertEqual([x for x, _ in pasos], sorted(x for x, _ in pasos))

    def test_otro_tamano(self):
        self.entrada.write_bytes(self.origen + b"\x00")
        self.error("no es una ROM de WonderSwan Color válida")

    def test_desconocida(self):
        self.entrada.write_bytes(b"\x01" + self.origen[1:])
        self.error("no es una versión reconocida de Makai Toushi SaGa")

    def test_ya_traducida(self):
        self.entrada.write_bytes(self.destino)
        self.error("ya está traducida")

    def test_misma_ruta(self):
        with self.assertRaisesRegex(aplicar.PatchError, "no puede ser la misma"):
            self.aplicar(salida=self.entrada)
        with self.assertRaisesRegex(aplicar.PatchError, "no puede ser la misma"):
            self.aplicar(salida=str(self.entrada).upper())
        self.assertEqual(self.entrada.read_bytes(), self.origen)

    def test_entrada_inexistente(self):
        self.error("No se encuentra la ROM", entrada=self.dir / "no.wsc")

    def test_bps_danado(self):
        roto = bytearray((self.dir / "p.bps").read_bytes())
        roto[20] ^= 0xFF
        (self.dir / "p.bps").write_bytes(bytes(roto))
        self.error("dañado")

    def test_bps_falta(self):
        (self.dir / "p.bps").unlink()
        self.error("dañado o falta")

    def test_manifiesto_falta(self):
        (self.dir / "parches.json").unlink()
        self.error("Faltan los archivos del parche")

    def test_fallo_al_escribir_borra_la_salida(self):
        def progress(x, texto):
            if texto == "¡Listo!":  # el archivo ya está escrito: simula un fallo al final
                raise RuntimeError("fallo simulado")
        with self.assertRaises(RuntimeError):
            self.aplicar(progress=progress)
        self.assertFalse(self.salida.exists())

    def test_no_borra_salida_previa_si_no_se_pudo_abrir(self):
        self.salida.mkdir()  # abrir un directorio para escribir falla
        with self.assertRaises(OSError):
            self.aplicar()
        self.assertTrue(self.salida.is_dir())


RAIZ = Path(HERE).parent
ROMS = {
    "inglesa v1.2": None,  # base en memoria
    "inglesa 2011": RAIZ / "original/eng/Makai Toushi Sa-Ga (J) [T+Eng].wsc",
    "japonesa": RAIZ / "original/jp/Makai Toushi Sa-Ga (J) [!].wsc",
}
HAY_REALES = all(p.is_file() for p in ROMS.values() if p) and (RAIZ / "parche/bps/parches.json").is_file()


@unittest.skipUnless(HAY_REALES, "faltan las ROMs de original/ o parche/bps/ (build_patch.py)")
class TestRomsReales(unittest.TestCase):
    def test_tres_entradas_misma_salida(self):
        sys.path.insert(0, str(RAIZ / "herramientas"))
        from rom_base import RUTA_JP, RUTA_IPS, cargar_base
        cwd = os.getcwd()
        os.chdir(RAIZ)
        try:
            base = cargar_base(RUTA_JP, RUTA_IPS)
        finally:
            os.chdir(cwd)
        manifest = json.loads((RAIZ / "parche/bps/parches.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            for nombre, ruta in ROMS.items():
                entrada = Path(tmp) / f"{nombre}.wsc"
                datos = base if ruta is None else ruta.read_bytes()
                entrada.write_bytes(datos)
                salida = Path(tmp) / f"{nombre} (Español).wsc"
                aplicar.apply_patch(str(entrada), str(salida))
                self.assertEqual(sha1(salida.read_bytes()), manifest["destino_sha1"], nombre)
                self.assertEqual(sha1(entrada.read_bytes()), sha1(datos), nombre)
                with self.assertRaisesRegex(aplicar.PatchError, "ya está traducida"):
                    aplicar.apply_patch(str(salida), str(Path(tmp) / "otra.wsc"))


if __name__ == "__main__":
    unittest.main()
