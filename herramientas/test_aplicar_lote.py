import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import aplicar_lote
from aplicar_lote import aplicar, leer_lote, resumen, validar_lote
from extraer import a_json

OFF_OBJETO = "0x394BE0"    # Potion (registro de 8 B)
OFF_OBJETO2 = "0x394C20"   # Elixir
OFF_DIALOGO = "0x354BA8"   # Welcome, ...
OFF_MENU = "0x39729E"      # Goblin
OFF_DUDOSO = "0x357A2E"   # bytecode de eventos en dialogos-1


def _e(off, tipo, en, es=""):
    return {"off": off, "tipo": tipo, "en": en, "es": es}


def _entradas():
    return [
        _e(OFF_OBJETO, "objeto", "Potion"),
        _e(OFF_OBJETO2, "objeto", "Elixir"),
        _e(OFF_DIALOGO, "dialogo",
           "{FF}Hi {NOMBRE:03}, go to{BR}the Guild now.{ESPERA}Bye!"),
        _e(OFF_MENU, "menu", "Goblin  "),
        _e(OFF_DUDOSO, "dudoso", "Abcdefgh"),
    ]


def _validar(lote, glosario=None, entradas=None):
    por_off = {e["off"]: e for e in (entradas or _entradas())}
    return validar_lote(lote, por_off, glosario or {})


class TestValidarLote(unittest.TestCase):
    def test_lote_correcto(self):
        errores, avisos = _validar({OFF_OBJETO: "Poción", OFF_MENU: "Goblin"})
        self.assertEqual((errores, avisos), ([], []))

    def test_off_inexistente(self):
        errores, _ = _validar({"0x394BE8": "Poción"})
        self.assertEqual(len(errores), 1)
        self.assertIn("0x394BE8", errores[0])

    def test_no_cabe(self):
        errores, _ = _validar({OFF_OBJETO: "Pocionazo"})
        self.assertEqual(len(errores), 1)
        self.assertIn(OFF_OBJETO, errores[0])
        self.assertIn("no cabe", errores[0])

    def test_glifo_desconocido(self):
        errores, _ = _validar({OFF_OBJETO: "Po#ión"})
        self.assertEqual(len(errores), 1)
        self.assertIn(OFF_OBJETO, errores[0])

    def test_signos_invertidos_cuentan(self):
        errores, _ = _validar({OFF_OBJETO: "¡Poción!"})
        self.assertEqual(len(errores), 1)
        self.assertIn("8 bytes", errores[0])
        self.assertEqual(_validar({OFF_OBJETO: "Poción"})[0], [])
        self.assertEqual(_validar({OFF_OBJETO: "¡Poci!"})[0], [])

    def test_etiqueta_fija_borrada(self):
        for es in (
            "Hola {NOMBRE:03}, ve al{BR}Guild ya.{ESPERA}Chao!",    # sin {FF}
            "{FF}Hola, ve al{BR}Guild ya.{ESPERA}Chao!",           # sin {NOMBRE:03}
            "{FF}Hola {NOMBRE:03}, ve al{BR}Guild ya. Chao!",      # sin {ESPERA}
            "{FF}Hola {NOMBRE:04}, ve al{BR}Guild ya.{ESPERA}Ok",  # NOMBRE cambiado
            "{FF}{ESPERA}Hola {NOMBRE:03}, al Guild.Ok",           # orden cambiado
        ):
            with self.subTest(es=es):
                errores, _ = _validar({OFF_DIALOGO: es})
                self.assertEqual(len(errores), 1)
                self.assertIn("etiquetas", errores[0])

    def test_br_libre(self):
        for es in (
            "{FF}Hola {NOMBRE:03},{BR}ve al{BR}Guild ya.{ESPERA}Chao!",
            "{FF}Hola {NOMBRE:03}, ve al Guild.{ESPERA}Chao!",
        ):
            with self.subTest(es=es):
                self.assertEqual(_validar({OFF_DIALOGO: es})[0], [])

    def test_forma_canonica_de_etiquetas(self):
        es = "{FF}Hola {19 03}, ve al{BR}Guild ya.{13 0E}Chao!"
        self.assertEqual(_validar({OFF_DIALOGO: es})[0], [])

    def test_hex_libre_en_objetos(self):
        entradas = [_e(OFF_OBJETO, "objeto", "Cruc{6A}ix")]
        self.assertEqual(_validar({OFF_OBJETO: "Cruz"}, entradas=entradas)[0], [])

    def test_glosario_avisa(self):
        glosario = {"Guild": "Guild", "Potion": "Poción"}
        es = "{FF}Hola {NOMBRE:03}, ve{BR}al Gremio ya.{ESPERA}Chao!"
        errores, avisos = _validar({OFF_DIALOGO: es, OFF_OBJETO: "Poción"}, glosario)
        self.assertEqual(errores, [])
        self.assertEqual(len(avisos), 1)
        self.assertIn("Guild", avisos[0])

    def test_glosario_palabra_completa(self):
        entradas = [_e(OFF_MENU, "menu", "Kings   ")]
        _, avisos = _validar({OFF_MENU: "Reyes"}, {"King": "Rey"}, entradas)
        self.assertEqual(avisos, [])

    def test_aviso_dudoso(self):
        errores, avisos = _validar({OFF_DUDOSO: "Abc"})
        self.assertEqual(errores, [])
        self.assertTrue(any("dudoso" in a for a in avisos))

    def test_aviso_linea_larga(self):
        es = "{FF}Hola {NOMBRE:03}, al Guild ya!{ESPERA}Ok"
        errores, avisos = _validar({OFF_DIALOGO: es})
        self.assertEqual(errores, [])
        self.assertTrue(any("línea" in a for a in avisos))

    def test_aviso_sobrescribe(self):
        entradas = [_e(OFF_OBJETO, "objeto", "Potion", "Pocion")]
        _, avisos = _validar({OFF_OBJETO: "Poción"}, entradas=entradas)
        self.assertEqual(len(avisos), 1)
        self.assertIn("sobrescribe", avisos[0])
        _, avisos = _validar({OFF_OBJETO: "Pocion"}, entradas=entradas)
        self.assertEqual(avisos, [])

    def test_vacias_se_ignoran(self):
        self.assertEqual(_validar({OFF_OBJETO: "", "0x000000": ""}), ([], []))

    def test_original_etiquetas_fijas(self):
        # Banco 0x33: {NOMBRE:xx} y hex < 0x20 son fijos; {BR} es libre.
        entradas = [_e("0x334E54", "original", "{NOMBRE:03}:You're the{BR}village beauty?!{13}")]
        errores, _ = _validar({"0x334E54": "{NOMBRE:03}:¿Eres la{BR}más bella?{13}"},
                              entradas=entradas)
        self.assertEqual(errores, [])
        for es in ("{NOMBRE:03}:¿Eres la más bella?", "¿Eres la más bella?{13}"):
            with self.subTest(es=es):
                errores, _ = _validar({"0x334E54": es}, entradas=entradas)
                self.assertEqual(len(errores), 1)
                self.assertIn("etiquetas", errores[0])

    def test_menu_mapa_y_titulo_sin_etiquetas_fijas(self):
        entradas = [_e("0x34B9A3", "menu", "{D1}{CF} "),
                    _e("0x28D368", "mapa", "Translation by TowerReversed"),
                    _e("0x2F800C", "titulo", "PUSH ANY BUTTON")]
        lote = {"0x34B9A3": "Ok", "0x28D368": "Inglés: TowerReversed",
                "0x2F800C": "PULSA UN BOTÓN"}
        self.assertEqual(_validar(lote, entradas=entradas), ([], []))

    def test_titulo_glifo_que_falta(self):
        entradas = [_e("0x2F7F08", "titulo", "START")]
        errores, _ = _validar({"0x2F7F08": "EMPEZAR"}, entradas=entradas)
        self.assertEqual(len(errores), 1)
        self.assertIn("glifo desconocido", errores[0])


class TestAplicar(unittest.TestCase):
    def test_aplicar_y_resumen(self):
        entradas = _entradas()
        entradas[1]["es"] = "Elíxir"
        lote = {OFF_OBJETO: "Poción", OFF_OBJETO2: "Elixir", OFF_MENU: ""}
        nuevas = aplicar(lote, entradas)
        self.assertEqual(nuevas[0]["es"], "Poción")
        self.assertEqual(nuevas[1]["es"], "Elixir")
        self.assertEqual(nuevas[3]["es"], "")
        self.assertEqual(entradas[0]["es"], "")  # no muta la lista original
        cuenta = resumen(lote, {e["off"]: e for e in entradas})
        self.assertEqual(cuenta, {"nuevas": 1, "sobrescritas": 1, "sin cambios": 0, "vacías": 1})


class TestLeerLote(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_normaliza_off(self):
        ruta = self.tmp / "01.json"
        ruta.write_text('{"0x394be0": "Poción"}', encoding="utf-8")
        self.assertEqual(leer_lote(ruta), {OFF_OBJETO: "Poción"})

    def test_bom_powershell(self):
        for codif in ("utf-8-sig", "utf-16"):
            with self.subTest(codif=codif):
                ruta = self.tmp / f"{codif}.json"
                ruta.write_text('{"0x394BE0": "Poción"}', encoding=codif)
                self.assertEqual(leer_lote(ruta), {OFF_OBJETO: "Poción"})

    def test_mal_formado(self):
        ruta = self.tmp / "mal.json"
        for contenido in ('["Poción"]', '{"0x394BE0": 1}', "{", '{"0x394BE0": "a", "0x394be0": "b"}'):
            with self.subTest(contenido=contenido):
                ruta.write_text(contenido, encoding="utf-8")
                with self.assertRaises(ValueError):
                    leer_lote(ruta)


class TestMain(unittest.TestCase):
    """Todo o nada e idempotencia sobre un texto.json temporal."""

    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.texto = self.tmp / "texto.json"
        self.texto.write_text(a_json(_entradas()), encoding="utf-8")
        self.glosario = self.tmp / "glosario_es.json"
        self.glosario.write_text(json.dumps({"Elixir": "Elixir"}), encoding="utf-8")
        self.enterContext(mock.patch.object(aplicar_lote, "RUTA_TEXTO", self.texto))
        self.enterContext(mock.patch.object(aplicar_lote, "RUTA_GLOSARIO", self.glosario))

    def _lote(self, nombre, lote):
        ruta = self.tmp / nombre
        ruta.write_text(json.dumps(lote, ensure_ascii=False), encoding="utf-8")
        return ruta

    def _main(self, *rutas):
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            codigo = aplicar_lote.main([str(r) for r in rutas])
        return codigo, err.getvalue()

    def test_todo_o_nada(self):
        antes = self.texto.read_bytes()
        ruta = self._lote("01.json", {OFF_OBJETO: "Poción", "0x394BE8": "X"})
        codigo, err = self._main(ruta)
        self.assertEqual(codigo, 1)
        self.assertIn("0x394BE8", err)
        self.assertEqual(self.texto.read_bytes(), antes)

    def test_aplica_con_aviso_e_idempotente(self):
        ruta = self._lote("01.json", {OFF_OBJETO: "Poción", OFF_OBJETO2: "Ñandú"})
        codigo, err = self._main(ruta)
        self.assertEqual(codigo, 0)
        self.assertIn("glosario", err)
        primera = self.texto.read_bytes()
        datos = {e["off"]: e["es"] for e in json.loads(primera.decode("utf-8"))}
        self.assertEqual(datos[OFF_OBJETO], "Poción")
        self.assertEqual(datos[OFF_OBJETO2], "Ñandú")
        self.assertEqual(self._main(ruta)[0], 0)
        self.assertEqual(self.texto.read_bytes(), primera)

    def test_lotes_en_conflicto(self):
        antes = self.texto.read_bytes()
        a = self._lote("01.json", {OFF_OBJETO: "Poción"})
        b = self._lote("02.json", {OFF_OBJETO: "Brebaje"})
        self.assertEqual(self._main(a, b)[0], 1)
        self.assertEqual(self.texto.read_bytes(), antes)


if __name__ == "__main__":
    unittest.main()
