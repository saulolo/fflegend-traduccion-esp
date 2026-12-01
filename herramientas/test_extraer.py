import unittest

from extraer import (
    INICIOS_TEXTO,
    a_json,
    bytes_de_entrada,
    es_dudoso,
    escribir_tramo,
    extraer_mapa,
    leer_tramo,
    extraer,
    extraer_cadenas,
    extraer_registros,
    fmt_off,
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
            {"off": "0x000010", "tipo": "objeto", "en": "Cruc{if}ix", "es": ""},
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
        datos = _d("Bye.") + b"\x01\x09\xfe"
        self.assertEqual(recortar_dialogo(datos), (0, 4))

    def test_sin_texto(self):
        for datos in (b"\x01\x09\xfe\xff", _d(" {BR}{ESPERA} "), b""):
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


class TestRecorteComandos(unittest.TestCase):
    """Reglas de SPEC 08: comandos con largo, regla del `14` e `INICIOS_TEXTO`."""

    def test_sufijo_11_30_xx(self):
        datos = _d("in seawater.") + bytes([0x11, 0x30, 0xB1])   # `{11}G` + B1
        self.assertEqual(recortar_dialogo(datos), (0, len(datos) - 3))

    def test_sufijos_de_comandos(self):
        for cola in (bytes([0x02, 0x09, 0x0D]), bytes([0x01, 0x09, 0x16]),
                     bytes([0x13, 0x11, 0x30, 0x35]), bytes([0x13, 0x01, 0x08, 0x52]),
                     bytes([0x16, 0x30, 0x1A])):
            with self.subTest(cola=cola.hex()):
                datos = _d("a rock") + cola
                self.assertEqual(recortar_dialogo(datos), (0, 6))

    def test_solo_comandos_sin_texto(self):
        # `11 31 D1` y `11 30 B4`: sus argumentos (`H`, `G`) no cuentan como glifos.
        for datos in (bytes([0x11, 0x31, 0xD1, 0x1A, 0x15]), bytes([0xFF, 0x11, 0x30, 0xB4])):
            with self.subTest(datos=datos.hex()):
                self.assertEqual(recortar_dialogo(datos), (0, 0))

    def test_texto_tras_14(self):
        # `Gd{1A}{14}Seiry…`: letras sueltas antes del `14` (sin palabra) se recortan.
        prefijo = bytes([0x01, 0x0F, 0x01]) + _d("Gd") + bytes([0x1A, 0x14])
        datos = prefijo + _d("Seiryu: Who?")
        self.assertEqual(recortar_dialogo(datos), (len(prefijo), len(datos)))

    def test_14_tras_la_primera_palabra(self):
        # Un `14` después de texto real no mueve el inicio.
        datos = _d("Hey!") + bytes([0x13, 0x15, 0x14]) + _d("Boss: No.")
        self.assertEqual(recortar_dialogo(datos), (0, len(datos)))

    def test_14_y_nombre(self):
        datos = _d("Xq") + bytes([0x14]) + _d("{NOMBRE:01}: Go")
        self.assertEqual(recortar_dialogo(datos), (3, len(datos)))

    def test_inicios_texto(self):
        off, primero = 0x355535, INICIOS_TEXTO[0x355535]
        datos = bytes([0x22, 0x26]) + _d("OImmerse it")
        self.assertEqual(primero - off, 3)
        self.assertEqual(recortar_dialogo(datos, "dialogo", off), (3, len(datos)))
        self.assertEqual(recortar_dialogo(datos), (2, len(datos)))     # sin `off`

    def test_inicios_texto_solo_dialogo(self):
        datos = bytes([0xFF, 0xFF, 0xFF]) + codificar("Immerse", "original")
        self.assertEqual(recortar_dialogo(datos, "original", 0x355535), (0, len(datos)))

    def test_original_sin_reglas(self):
        # En modo `original` `11` no agrupa: el recorte es el de siempre.
        datos = codificar("Hi", "original") + bytes([0x11, 0x8A])
        self.assertEqual(recortar_dialogo(datos, "original"), (0, len(datos)))

    def test_extraer_cadenas_usa_inicios(self):
        off = 0x355535
        base = bytes(off) + bytes([0x22, 0x26]) + _d("OImmerse it") + bytes([0x00])
        region = {"tipo": "dialogo", "modo": "dialogo", "inicio": off, "fin": len(base)}
        entradas = extraer_cadenas(base, region)
        self.assertEqual([(e["off"], e["en"]) for e in entradas],
                         [("0x355538", "Immerse it")])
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


class TestMigracionSufijo(unittest.TestCase):
    """SPEC 08: el recorte también quita sufijo; el `es` migra sin él."""

    def test_solo_sufijo_mismo_off(self):
        nuevas = [_dlg("0x000000", "Bye.")]
        previa = _dlg("0x000000", "Bye.{11}G", "Adiós.{11}G")
        entradas, huerfanas, _, migradas = fusionar(nuevas, [previa], [])
        self.assertEqual(entradas[0]["es"], "Adiós.")
        self.assertEqual((huerfanas, migradas), ([], [("0x000000", "0x000000")]))

    def test_prefijo_y_sufijo(self):
        nuevas = [_dlg("0x000002", "Hello there")]
        previa = _dlg("0x000000", "{FF}{FF}Hello there{01}{09}5", "{FF}{FF}Hola{01}{09}5")
        entradas, huerfanas, _, migradas = fusionar(nuevas, [previa], [])
        self.assertEqual(entradas[0]["es"], "Hola")
        self.assertEqual((huerfanas, migradas), ([], [("0x000000", "0x000002")]))

    def test_sufijo_distinto_mismo_off(self):
        # El `es` no acaba con lo recortado: se conserva tal cual (no se pierde).
        nuevas = [_dlg("0x000000", "Bye.")]
        previa = _dlg("0x000000", "Bye.{11}G", "Adiós.")
        entradas, huerfanas, _, migradas = fusionar(nuevas, [previa], [])
        self.assertEqual(entradas[0]["es"], "Adiós.")
        self.assertEqual((huerfanas, migradas), ([], []))

    def test_sufijo_distinto_off_nuevo(self):
        nuevas = [_dlg("0x000002", "Hello there")]
        previa = _dlg("0x000000", "{FF}{FF}Hello there{11}G", "{FF}{FF}Hola")
        entradas, huerfanas, _, migradas = fusionar(nuevas, [previa], [])
        self.assertEqual(entradas[0]["es"], "")
        self.assertEqual(([h["off"] for h in huerfanas], migradas), (["0x000000"], []))


class TestMapas(unittest.TestCase):
    """Regiones de mapa de tiles (prólogo, título): palabras de 16 bits, `paso` 2."""

    REGION = {"tipo": "mapa", "modo": "mapa", "inicio": 0, "fin": 12, "ancho": 3, "paso": 2}

    def test_leer_y_escribir_tramo(self):
        rom = bytearray(bytes.fromhex("15 28 2e 28 00 28"))
        self.assertEqual(leer_tramo(rom, 0, 3, self.REGION), bytes.fromhex("15 2e 00"))
        escribir_tramo(rom, 0, bytes.fromhex("0a 0b 0c"), self.REGION)
        self.assertEqual(rom, bytearray(bytes.fromhex("0a 28 0b 28 0c 28")))   # atributos intactos
        self.assertEqual(leer_tramo(rom, 0, 2, {}), rom[:2])                   # paso 1 por defecto

    def test_extraer_mapa(self):
        # Fila 0: " La" (conserva el espacio inicial); fila 1 vacía: no se extrae.
        base = bytes.fromhex("00 28 15 28 2e 28" "00 28 00 28 00 28")
        entradas = extraer_mapa(base, self.REGION)
        self.assertEqual(entradas, [{"off": "0x000000", "tipo": "mapa", "en": " La", "es": ""}])

    def test_recorte_original(self):
        # Bordes con controles desconocidos; dentro, {NOMBRE:03} y {BR} se conservan.
        datos = bytes([0x11, 0x30]) + codificar("{NOMBRE:03}:Hi.{BR}Bye", "original") + b"\x15"
        ini, fin = recortar_dialogo(datos, "original")
        self.assertEqual(datos[ini:fin], codificar("{NOMBRE:03}:Hi.{BR}Bye", "original"))
        self.assertEqual(recortar_dialogo(bytes([0x11, 0x30, 0x15]), "original"), (0, 0))


@unittest.skipUnless(HAY_ROM, "ROM JP o IPS ausente")
class TestRegionesSpec06(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = cargar_base()
        cls.entradas = extraer(cls.base)

    def _region(self, nombre):
        from extraer import REGIONES
        r = next(r for r in REGIONES if r["nombre"] == nombre)
        return [e for e in self.entradas if r["inicio"] <= int(e["off"], 16) < r["fin"]]

    def test_menus(self):
        menus = self._region("menus")
        self.assertEqual(len(menus), 175)
        self.assertEqual({e["tipo"] for e in menus}, {"menu"})      # sin dudoso
        self.assertEqual((menus[0]["off"], menus[0]["en"]), ("0x34B940", "Item"))
        self.assertEqual(menus[-1]["en"], "Keep that rar{it}y!")

    def test_original(self):
        original = self._region("original")
        self.assertEqual({e["tipo"] for e in original}, {"original", "dudoso"})
        self.assertEqual(original[-1]["en"], "Suzaku doesn't go{BR}underground or{BR}into buildings.")
        self.assertTrue(any(e["en"].startswith("This is the Hero'sTown.") for e in original))

    def test_prologo(self):
        prologo = self._region("prologo")
        self.assertEqual(len(prologo), 10)
        self.assertEqual((prologo[0]["off"], prologo[0]["en"]),
                         ("0x28D368", "Translation by TowerReversed"))
        self.assertEqual(prologo[-1]["en"], " And now, there is another{26}.")

    def test_titulo(self):
        self.assertEqual([e["en"] for e in self._region("titulo")],
                         ["START", "CONTINUE", "ORIGINAL", "©1989,2OO2 SQUARE CO.{1D}LTD.",
                          "LICENSED BY BANDAI", "PUSH ANY BUTTON"])


@unittest.skipUnless(HAY_ROM, "ROM JP o IPS ausente")
class TestRomReal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = cargar_base()
        cls.entradas = extraer(cls.base)
        cls.por_off = {e["off"]: e for e in cls.entradas}

    def test_combate_v12_palabras(self):
        """SPEC 08: mensajes de combate de v1.2 en modo `palabra`, en ranuras."""
        from extraer import capacidad
        from compilar import tramo_a_escribir
        for off, en in (("0x385CA0", " attacks "), ("0x385CC0", "with "),
                        ("0x385200", " damage"), ("0x3851A0", "Missed!")):
            self.assertEqual(self.por_off[off]["en"], en)
        con = self.por_off["0x385CC0"]
        self.assertEqual(capacidad(con, self.base), 14)       # ranura de 8 palabras
        # El sobrante va con terminadores: el nombre del arma sigue sin doble espacio.
        tramo = tramo_a_escribir({**con, "es": "con "}, codificar("con ", "palabra"))
        self.assertEqual(tramo, codificar("con ", "palabra") + bytes.fromhex("ffff") * 2)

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

    def test_recorte_mundos_1_y_2(self):
        casos = {
            "0x354B70": ("There's another town", "of here."),
            "0x354E00": ("Thank you so much.", "my happiness."),
            "0x3552A0": ("God made this paradise", "for us."),
            "0x355390": ("Few ships will travel", "pirates."),
            "0x355423": ("The AirSeed", "seawater."),
            "0x355470": ("Seiry{6B} is living", "Palace."),
            "0x355538": ("Immerse it", "emerges!"),
            "0x3557EC": ("Seiry{6B}: Who stole", "orb?"),
            "0x35D64F": ("Genbu: So, another fool", "you've won!"),
            "0x35D9D0": ("What costs as much", "potions?"),
            "0x35DBB1": ("This isn't the right", "replica!!"),
        }
        for off, (inicio, fin) in casos.items():
            with self.subTest(off=off):
                en = self.por_off[off]["en"]
                self.assertTrue(en.startswith(inicio), en)
                self.assertTrue(en.endswith(fin), en)

    def test_inicios_texto_en_cadena(self):
        # Cada clave es un inicio de cadena (tras un `00`) y su valor cae dentro.
        for off, primero in INICIOS_TEXTO.items():
            with self.subTest(off=hex(off)):
                self.assertEqual(self.base[off - 1], 0x00)
                fin = self.base.index(bytes([0x00]), off)
                self.assertLess(off, primero)
                self.assertLess(primero, fin)
                self.assertIn(fmt_off(primero), self.por_off)

    def test_reversible(self):
        verificar(self.base, self.entradas)

    def test_codificar_reproduce_cada_off(self):
        for e in self.entradas:
            datos = bytes_de_entrada(e)
            off = int(e["off"], 16)
            leidos = leer_tramo(self.base, off, len(datos), region_de_off(off))
            self.assertEqual(leidos, datos, e["off"])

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
                         {"objeto", "descripcion", "monstruo", "dialogo", "dudoso",
                          "menu", "original", "mapa", "titulo"})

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
