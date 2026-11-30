import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pendientes
from extraer import a_json
from pendientes import pendientes as filtrar, plantilla, referencia


def _e(off, tipo, en, es=""):
    return {"off": f"0x{off:06X}", "tipo": tipo, "en": en, "es": es}


ENTRADAS = [
    _e(0x394BE0, "objeto", "Potion", "Poción"),
    _e(0x394BE8, "objeto", "XPotion"),
    _e(0x394BF0, "objeto", "Cruc{6A}ix"),
    _e(0x394BF8, "objeto", "Elixir"),
    _e(0x39729E, "monstruo", "Goblin"),
    _e(0x354BA8, "dialogo", "Welcome,{BR}friends."),
]


class TestPendientes(unittest.TestCase):
    def test_solo_objetos_sin_es(self):
        elegidas = filtrar(ENTRADAS, "objeto")
        self.assertEqual([e["off"] for e in elegidas], ["0x394BE8", "0x394BF0", "0x394BF8"])
        self.assertTrue(all(e["tipo"] == "objeto" and not e["es"] for e in elegidas))

    def test_rango_y_maximo(self):
        elegidas = filtrar(ENTRADAS, "objeto", desde=0x394BF0, hasta=0x394BF8)
        self.assertEqual([e["off"] for e in elegidas], ["0x394BF0"])
        self.assertEqual(len(filtrar(ENTRADAS, "objeto", maximo=2)), 2)

    def test_plantilla_y_referencia(self):
        elegidas = filtrar(ENTRADAS, "objeto", maximo=2)
        self.assertEqual(plantilla(elegidas), {"0x394BE8": "", "0x394BF0": ""})
        self.assertEqual(referencia(elegidas), {"0x394BE8": "XPotion", "0x394BF0": "Cruc{6A}ix"})

    def test_main(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        texto = tmp / "texto.json"
        texto.write_text(a_json(ENTRADAS), encoding="utf-8")
        ref = tmp / "lotes" / "01.ref.json"
        salida = io.StringIO()
        with mock.patch.object(pendientes, "RUTA_TEXTO", texto), \
                contextlib.redirect_stdout(salida), contextlib.redirect_stderr(io.StringIO()):
            codigo = pendientes.main(["--tipo", "objeto", "--max", "1", "--referencia", str(ref)])
        self.assertEqual(codigo, 0)
        self.assertEqual(json.loads(salida.getvalue()), {"0x394BE8": ""})
        self.assertEqual(json.loads(ref.read_text(encoding="utf-8")), {"0x394BE8": "XPotion"})


if __name__ == "__main__":
    unittest.main()
