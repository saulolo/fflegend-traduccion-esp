import unittest

from extraer import (
    a_json,
    bytes_de_entrada,
    es_dudoso,
    extraer,
    extraer_cadenas,
    extraer_registros,
    fusionar,
    recortar_dialogo,
    region_de_off,
    verificar,
)
from rom_base import RUTA_IPS, RUTA_JP, cargar_base
from tabla import codificar

HAY_ROM = RUTA_JP.is_file() and RUTA_IPS.is_file()


class TestObjetos(unittest.TestCase):
    def test_registros_sinteticos(self):
        base = bytes.fromhex(
            "0e 39 36 45 36 3f d9 ff"   # Elixir
            "d9 d9 d9 d9 d9 d9 d9 ff"   # vacío
            "0c 3f 42 30 6a 36 45 ff"   # Cruc{6A}ix
        )
        region = {"tipo": "objeto", "modo": "menu", "inicio": 0, "fin": len(base), "registro": 8}
        entradas = extraer_registros(base, region)
        self.assertEqual(entradas, [
            {"off": "0x000000", "tipo": "objeto", "en": "Elixir", "es": ""},
            {"off": "0x000010", "tipo": "objeto", "en": "Cruc{6A}ix", "es": ""},
        ])
        verificar(base, entradas, [region])
        self.assertEqual(bytes_de_entrada(entradas[0], [region]), base[:7])

    def test_registro_sin_ff(self):
        region = {"tipo": "objeto", "modo": "menu", "inicio": 0, "fin": 8, "registro": 8}
        with self.assertRaises(ValueError):
            extraer_registros(bytes(8), region)

    def test_es_dudoso(self):
        self.assertFalse(es_dudoso("Goblin  "))
        self.assertFalse(es_dudoso("Ogre"))
        self.assertFalse(es_dudoso("Welcome, friends.{BR}{13 15}"))
        self.assertTrue(es_dudoso("HP"))
        self.assertTrue(es_dudoso("{11}G{E1}{1A}"))
        self.assertTrue(es_dudoso("Abcd{01}{02}{03 04 05}"))  # 5 hex > 4 letras
        self.assertTrue(es_dudoso("M{C6}{06}{NOMBRE:DC}"))     # letras de etiquetas no cuentan
        self.assertTrue(es_dudoso("ab{BR}cd"))                 # la etiqueta corta la racha

    def test_cadenas_menu(self):
        base = bytes.fromhex(
            "10 3c 2f 39 36 3b d9 d9 ff"   # Goblin + relleno
            "d9 d9 ff"                      # solo espacios: se omite
            "ff"                            # vacía: se omite
            "11 19 ff"                      # HP: dudoso
            "0a 0b"                         # cola sin FF: se omite
        )
        region = {"tipo": "menu", "modo": "menu", "inicio": 0, "fin": len(base)}
        entradas = extraer_cadenas(base, region)
        self.assertEqual(entradas, [
            {"off": "0x000000", "tipo": "menu", "en": "Goblin  ", "es": ""},
            {"off": "0x00000D", "tipo": "dudoso", "en": "HP", "es": ""},
        ])
        verificar(base, entradas, [region])

    def test_cadenas_dialogo(self):
        base = bytes.fromhex(
            "40 52 59 50 5c 5a 52 47 0d 13 0e 00"   # Welcome,{BR}{ESPERA}
            "31 07 00"                               # código: dudoso (sin el {07} de borde)
            "00"                                     # vacía: se omite
        )
        region = {"tipo": "dialogo", "modo": "dialogo", "inicio": 0, "fin": len(base)}
        entradas = extraer_cadenas(base, region)
        self.assertEqual(entradas, [
            {"off": "0x000000", "tipo": "dialogo", "en": "Welcome,{BR}{ESPERA}", "es": ""},
            {"off": "0x00000C", "tipo": "dudoso", "en": "H", "es": ""},
        ])
        verificar(base, entradas, [region])

    def test_a_json(self):
        self.assertEqual(a_json([]), "[]\n")
        self.assertIn('"en": "Ñ"', a_json([{"off": "0x000000", "tipo": "objeto", "en": "Ñ", "es": ""}]))


def _e(off, en, es=""):
    return {"off": off, "tipo": "menu", "en": en, "es": es}


class TestFusion(unittest.TestCase):
    def test_conserva_es(self):
        nuevas = [_e("0x000001", "Goblin"), _e("0x000002", "Ogre")]
        previas = [_e("0x000001", "Goblin", "Goblin"), _e("0x000002", "Ogre")]
        entradas, huerfanas, nuevas_h, _ = fusionar(nuevas, previas, [])
        self.assertEqual(entradas[0]["es"], "Goblin")
        self.assertEqual(entradas[1]["es"], "")
        self.assertEqual((huerfanas, nuevas_h), ([], []))

    def test_huerfanas(self):
        nuevas = [_e("0x000001", "Goblin")]
        previas = [_e("0x000001", "Goblin"), _e("0x000009", "Viejo", "Antiguo"), _e("0x00000A", "X")]
        vieja = _e("0x000005", "Otra", "Otra es")
        entradas, huerfanas, nuevas_h, _ = fusionar(nuevas, previas, [vieja])
        self.assertEqual(entradas, nuevas)
        self.assertEqual([h["off"] for h in huerfanas], ["0x000005", "0x000009"])
        self.assertEqual([h["off"] for h in nuevas_h], ["0x000009"])

    def test_huerfana_recuperada(self):
        nuevas = [_e("0x000005", "Otra")]
        vieja = _e("0x000005", "Otra", "Otra es")
        entradas, huerfanas, _, _ = fusionar(nuevas, [], [vieja])
        self.assertEqual(entradas[0]["es"], "Otra es")
        self.assertEqual(huerfanas, [])


def _registro(texto, tam):
    """Registro fijo de `tam` bytes: texto en codificación menú, relleno D9 y FF."""
    return codificar(texto, "menu").ljust(tam - 1, b"\xd9") + b"\xff"


class TestRegistros(unittest.TestCase):
    def test_descripciones_27(self):
        base = _registro("Recover HP", 27) + _registro("", 27) + _registro("Revive", 27)
        region = {"tipo": "descripcion", "modo": "menu", "inicio": 0, "fin": len(base),
                  "registro": 27}
        entradas = extraer_registros(base, region)
        self.assertEqual(entradas, [
            {"off": "0x000000", "tipo": "descripcion", "en": "Recover HP", "es": ""},
            {"off": "0x000036", "tipo": "descripcion", "en": "Revive", "es": ""},
        ])
        verificar(base, entradas, [region])
        self.assertEqual(len(bytes_de_entrada(entradas[0], [region])), 26)

    def test_monstruos_9(self):
        base = _registro("BeeWoman", 9) + _registro("God", 9)
        region = {"tipo": "monstruo", "modo": "menu", "inicio": 0, "fin": len(base), "registro": 9}
        entradas = extraer_registros(base, region)
        self.assertEqual([(e["off"], e["en"]) for e in entradas],
                         [("0x000000", "BeeWoman"), ("0x000009", "God")])
        verificar(base, entradas, [region])
        self.assertEqual(bytes_de_entrada(entradas[1], [region]), base[9:17])

    def test_registro_sin_ff(self):
        for tipo, tam in (("descripcion", 27), ("monstruo", 9)):
            with self.subTest(tipo=tipo):
                base = _registro("Abc", tam) + _registro("Def", tam)[:-1] + b"\xd9"
                region = {"tipo": tipo, "modo": "menu", "inicio": 0, "fin": len(base),
                          "registro": tam}
                with self.assertRaisesRegex(ValueError, f"{tipo} sin FF en 0x{tam:06X}"):
                    extraer_registros(base, region)


def _d(texto):
    return codificar(texto, "dialogo")


class TestRecorte(unittest.TestCase):
    def test_prefijo(self):
        datos = b"\x01\x09\xff" + _d("Hi{BR}there")
        self.assertEqual(recortar_dialogo(datos), (3, len(datos)))

    def test_sufijo(self):
        datos = _d("Bye.") + b"\x01\x09\xe0"
        self.assertEqual(recortar_dialogo(datos), (0, 4))

    def test_sin_texto(self):
        for datos in (b"\x01\x09\xe0\xff", _d(" {BR}{ESPERA} "), b""):
            with self.subTest(datos=datos.hex()):
                self.assertEqual(recortar_dialogo(datos), (0, 0))

    def test_controles_conocidos_conservados(self):
        texto = _d("{ESPERA}{NOMBRE:02}: Hi {BR}")
        datos = b"\xff" + texto + b"\x13\x15"
        self.assertEqual(recortar_dialogo(datos), (1, 1 + len(texto)))

    def test_control_desconocido_recortado(self):
        datos = b"\x13\x15" + _d("Hi") + b"\x19"   # 13 15 desconocido; 19 sin argumento
        self.assertEqual(recortar_dialogo(datos), (2, 4))

    def test_extraer_cadenas_recorta(self):
        base = b"\xff\xff" + _d("Hello there") + b"\x01\x00" + b"\x01\x09\x00"
        region = {"tipo": "dialogo", "modo": "dialogo", "inicio": 0, "fin": len(base)}
        entradas = extraer_cadenas(base, region)
        self.assertEqual(entradas, [
            {"off": "0x000002", "tipo": "dialogo", "en": "Hello there", "es": ""},
        ])
        verificar(base, entradas, [region])


def _dlg(off, en, es=""):
    return {"off": off, "tipo": "dialogo", "en": en, "es": es}


class TestMigracion(unittest.TestCase):
    NUEVAS = [_dlg("0x000002", "Hello there")]

    def test_prefijo_coincide(self):
        previa = _dlg("0x000000", "{FF}{FF}Hello there", "{FF}{FF}Hola, tú")
        entradas, huerfanas, nuevas_h, migradas = fusionar(self.NUEVAS, [previa], [])
        self.assertEqual(entradas[0]["es"], "Hola, tú")
        self.assertEqual((huerfanas, nuevas_h), ([], []))
        self.assertEqual(migradas, [("0x000000", "0x000002")])

    def test_prefijo_distinto(self):
        for es in ("Hola, tú", "{FF}Hola, tú", "{FE}{FF}Hola, tú"):
            with self.subTest(es=es):
                previa = _dlg("0x000000", "{FF}{FF}Hello there", es)
                entradas, huerfanas, nuevas_h, migradas = fusionar(self.NUEVAS, [previa], [])
                self.assertEqual(entradas[0]["es"], "")
                self.assertEqual([h["off"] for h in huerfanas], ["0x000000"])
                self.assertEqual(nuevas_h, [previa])
                self.assertEqual(migradas, [])

    def test_texto_distinto(self):
        previa = _dlg("0x000000", "{FF}{FF}Goodbye", "{FF}{FF}Adiós")
        _, huerfanas, _, migradas = fusionar(self.NUEVAS, [previa], [])
        self.assertEqual(([h["off"] for h in huerfanas], migradas), (["0x000000"], []))

    def test_desde_huerfana_previa(self):
        vieja = _dlg("0x000000", "{FF}{FF}Hello there", "{FF}{FF}Hola")
        entradas, huerfanas, _, migradas = fusionar(self.NUEVAS, [], [vieja])
        self.assertEqual(entradas[0]["es"], "Hola")
        self.assertEqual((huerfanas, migradas), ([], [("0x000000", "0x000002")]))

    def test_no_pisa_es_existente(self):
        actual = _dlg("0x000002", "Hello there", "Buenas")
        previa = _dlg("0x000000", "{FF}{FF}Hello there", "{FF}{FF}Hola")
        entradas, huerfanas, _, migradas = fusionar(self.NUEVAS, [actual, previa], [])
        self.assertEqual(entradas[0]["es"], "Buenas")
        self.assertEqual(([h["off"] for h in huerfanas], migradas), (["0x000000"], []))


@unittest.skipUnless(HAY_ROM, "ROM JP o IPS ausente")
class TestRomReal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = cargar_base()
        cls.entradas = extraer(cls.base)
        cls.por_off = {e["off"]: e for e in cls.entradas}

    def test_elixir(self):
        self.assertEqual(self.por_off["0x394C20"], {"off": "0x394C20", "tipo": "objeto", "en": "Elixir", "es": ""})

    def test_monstruos(self):
        for off, nombre in (("0x39729E", "Goblin"), ("0x39725F", "Basilisk")):
            e = self.por_off[off]
            self.assertEqual(e["tipo"], "monstruo")
            self.assertEqual(e["en"], nombre)

    def test_welcome(self):
        e = self.por_off["0x354BA8"]
        self.assertEqual(e["tipo"], "dialogo")
        self.assertTrue(e["en"].startswith("Welcome, friends."))

    def test_regiones_sin_solape(self):
        from extraer import REGIONES
        tramos = sorted((r["inicio"], r["fin"]) for r in REGIONES)
        for (_, fin), (ini, _) in zip(tramos, tramos[1:]):
            self.assertLessEqual(fin, ini)

    def test_reversible(self):
        verificar(self.base, self.entradas)

    def test_codificar_reproduce_cada_off(self):
        for e in self.entradas:
            datos = bytes_de_entrada(e)
            off = int(e["off"], 16)
            self.assertEqual(self.base[off:off + len(datos)], datos, e["off"])

    def _de_tipo(self, tipo):
        return [e for e in self.entradas if e["tipo"] == tipo]

    def test_monstruos_tabla(self):
        monstruos = self._de_tipo("monstruo")
        self.assertEqual(len(monstruos), 198)
        self.assertEqual((monstruos[0]["off"], monstruos[0]["en"]), ("0x396FF2", "BeeWoman"))
        self.assertEqual(monstruos[-1]["en"], "God")

    def test_descripciones_tabla(self):
        descripciones = self._de_tipo("descripcion")
        self.assertEqual(len(descripciones), 252)
        self.assertEqual((descripciones[0]["off"], descripciones[0]["en"]),
                         ("0x3953E0", "Recover HP"))

    def test_objetos(self):
        self.assertEqual(len(self._de_tipo("objeto")), 252)

    def test_solo_regiones_nuevas(self):
        for e in self.entradas:
            region_de_off(int(e["off"], 16))   # ValueError si cae fuera
        self.assertEqual({e["tipo"] for e in self.entradas},
                         {"objeto", "descripcion", "monstruo", "dialogo", "dudoso"})

    def test_dialogo_sin_bytes_de_borde(self):
        for e in self._de_tipo("dialogo"):
            datos = bytes_de_entrada(e)
            self.assertEqual(recortar_dialogo(datos), (0, len(datos)), e["off"])

    def test_pocos_dudoso(self):
        self.assertLess(len(self._de_tipo("dudoso")), 1000)

    def test_bienvenida_migrable(self):
        e = self.por_off["0x35C170"]
        self.assertEqual(e["tipo"], "dialogo")
        self.assertTrue(e["en"].startswith("You're leaving? Then"))


if __name__ == "__main__":
    unittest.main()
