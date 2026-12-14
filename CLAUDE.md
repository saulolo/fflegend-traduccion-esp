# Makai Toushi SaGa (WonderSwan Color) — traducción al español latino

Traducción fan al español latino partiendo de la traducción inglesa de Tower Reversed (v1.2).

## Reglas fijas

- Alcance: solo el juego de WonderSwan. El modo `ORIGINAL` (guion del juego de Game Boy, banco `0x33`, región `original`) **no** se traduce; su combate (`combate`, `combate-menu`) ya se tradujo en el lote 05 y se deja así.
- Español latino ("ustedes", nunca "vosotros"). Nombres propios (personajes, lugares, monstruos, música, moneda) **no** se traducen: quedan como en inglés.
- Python 3 sin dependencias externas. Scripts en `herramientas/`, se ejecutan desde la raíz con rutas relativas.
  Excepción: el parcheador vive en `parche/` (como el de FF II); Pillow y PyInstaller solo se usan al empaquetar, en `.venv`.
- **Nunca se modifica la ROM original.** Todo parte de ella y escribe una ROM nueva (`rom_mod.wsc`).
- Fuente de verdad: `texto.json` (lista de `{off, tipo, en, es}`; `es` vacío = sin traducir). Re-extraer conserva `es`.
- Traducción por lotes `lotes/NN.json` (`{off: es}`) + glosario `lotes/glosario_es.json`.
- Toda conversión offset ↔ banco:dirección pasa por `herramientas/direcciones.py`. Nada calcula direcciones por su cuenta.
- Distribución: solo parches (BPS preferido; también IPS/xdelta). Nunca la ROM.
- ROMs, `.7z`, `.ips` y `original/` están en `.gitignore`.

## ROM base

La base de trabajo es **JP `[!]` + `tsaga12.ips` (v1.2)**, aplicada en memoria. El archivo `[T+Eng]` de 2011 es una versión anterior del inglés y **no** se usa (difiere de v1.2 en 157 zonas, ~26 KB).

| ROM | Ruta | CRC32 | SHA-1 |
|---|---|---|---|
| JP limpia (la que pide el parche) | `original/jp/Makai Toushi Sa-Ga (J) [!].wsc` | `1B6F5F30` | `6b7a9b810c932974cbda4de7178cf0ea5a90e628` |
| Parche inglés v1.2 | `original/parche_ing/tsaga12.ips` | — | — |
| JP + v1.2 (base de trabajo) | en memoria | `A4308378` | `f800e5305292a81be738f15426269329a8d139b1` |
| `[T+Eng]` 2011 (no usar) | `original/eng/…[T+Eng].wsc` | `2F43F929` | `92c06eebbe04765d6babf371a8154b21502156b0` |

- Tamaño: 4 MB (0x400000), 64 bancos de 64 KB. El inglés **no** expandió la ROM.
- Footer (últimos 10 bytes): `28 01 08 00 06 02 04 00 F1 94` → Square, Color, ROM 32 Mbit, SRAM 256 Kbit, checksum LE `0x94F1`.
- Checksum = suma de 16 bits de todos los bytes salvo los 2 últimos (verificado: JP da `0x94F1`). El parche inglés no lo recalcula: la base JP + v1.2 suma `0x00DB` pero conserva `F1 94`. Los emuladores lo ignoran; `compilar.py` lo recalcula siempre.

## Mapa de memoria (V30, 20 bits) — verificar con emulador

- `0x20000-0x2FFFF`: banco ROM del puerto `0xC2`. `0x30000-0x3FFFF`: puerto `0xC3`.
- `0x40000-0xFFFFF`: ROM lineal; puerto `0xC0` aporta los bits altos.
- Offset de archivo = `(banco * 0x10000 + dir16) & 0x3FFFFF`. El banco `0xFF` es el último 64 KB (`0x3F0000`).
- Arranque en `0xFFFF0` → offset `0x3FFFF0`.

## Codificación de texto

Una sola fuente, **dos codificaciones** de 1 byte. Sin DTE ni compresión observada en el texto.

| Glifo | Menús/nombres (índice de tile) | Diálogo (tile + 0x20) |
|---|---|---|
| `0`-`9` | `BB`-`C4` | `DB`-`E4` |
| `A`-`Z` | `0A`-`23` | `2A`-`43` |
| `a`-`z` | `2E`-`47` | `4E`-`67` |
| espacio | `D9` | `F9` |
| fin | `FF` | `00` |

- Puntuación de diálogo vista: `47` `,` · `48` `'` · `4A` `.` · `4B` `-` · `46` `…`(?) · `6C` `?` · `6D` `!` · `6E` `:`.
- Diálogo: `0D` salto de línea. Bytes `< 0x20` = códigos de control (p. ej. `13 0E` espera/caja nueva, `13 15`, `19 03` nombre de personaje). Tabla completa pendiente.
- Tiles `0x48`-`0xD8` (menú) son kana/kanji/símbolos; algunos se usan como iconos en nombres (p. ej. `74 81 49`). v1.2 reutiliza parte de ellos como **ligaduras de 2 letras** (p. ej. `6A` ≈ `if`, `7F` ≈ `ro` en `Crucifix`, `Eyedrops`) para que los nombres quepan en 7 tiles. Las ligaduras confirmadas están en `LIGADURAS` de `tabla.py` (61, como etiquetas `{if}`); las que parten una letra entre dos tiles (`{51}{7E}` = `and`) siguen en hex.
- **Acentos** (`ACENTOS` en `tabla.py`, censo con `python herramientas/censo_tiles.py`, 12 glifos; `ü`, `Ñ`, `Í` se escriben `u`, `N`, `I`):

| Glifo | Tile (menú) | Diálogo | Glifo | Tile (menú) | Diálogo |
|---|---|---|---|---|---|
| `á` | `C5` | `E5` | `Á` | `D3` | `F3` |
| `é` | `B8` | `D8` | `É` | `CC` | `EC` |
| `í` | `CD` | `ED` | `Ó` | `25` | `45` |
| `ó` | `C7` | `E7` | `Ú` | `CB` | `EB` |
| `ú` | `D4` | `F4` | `¿` | `24` | `44` |
| `ñ` | `BA` | `DA` | `¡` | `7D` | `9D` |

- **Otras codificaciones** (SPEC 06, `tabla.py`):
  - `original` (banco `0x33`, juego de Game Boy): `A`-`Z` `8A`-`A3`, `a`-`z` `A8`-`C1`, `0`-`9` `80`-`89`, espacio `FF`, fin `00`; `C6` `.` `C3` `,` `C4` `'` `C7` `-` `C9` `?` `CA` `!` `CB` `:`. `0D` = `{BR}`, `19 xx` = `{NOMBRE:xx}`, el resto en hex (`13` no se agrupa). Sin confirmar: `C2` (¿`‥`?), `C5`, `E5`, `DA`/`DB`/`E3`/`E4`, `0A`. Sin ligaduras ni acentos (se translitera siempre).
  - `mapa` (prólogo): byte bajo de un mapa de tiles, índices de menú pero espacio = tile `00`, sin ligaduras; acentos en `ACENTOS_MAPA` (`é` 01 `á` 02 `ó` 03 `í` 04 `ú` 05 `ñ` 06 `¡` 07 `É` 08 `Á` 09 `Ú` 29 `¿` 24 `Ó` 25). El `-` está vacío en esa fuente.
  - `galeria` (pantalla final de guardar la galería): índice en su fuente de 41 tiles (`GLIFOS_GALERIA`): `00` espacio, `01`-`1A` `a`-`z`, `1B` `Y`, `1C` `T`, `1D` `L`, `1E` `,`, `1F` `.`, `20` `'`; `21`-`28` kana libres. Sin más mayúsculas. Acentos en `ACENTOS_GALERIA` (`á` 21, `í` 22, `graficos/galeria_*.txt`).
  - `titulo`: índice en el juego de glifos del título (`GLIFOS_TITULO`): `05` espacio, `A B C D E G H I L N O P Q R S T U Y`, `1 2 8 9 © , .` (`14` = `O` y `0`; `1D` otra coma en hex). `Ó` en el kana libre `00` (`ACENTOS_TITULO`). No hay `F J K M V W X Z`.
- Censo de tiles libres (`censo_tiles.py` cuenta todas las regiones de la fuente de menú/diálogo, también `menus` y `combate-v12`; pasar solo los states con la fuente cargada: `intro*`, `prologo` y `titulo*` la tapan): sin uso en objetos/descripciones/monstruos, en diálogo solo como bytecode, fuera de pantalla en los states de `original/states/` (título, diálogo, objetos, combate, estado) y tile ≤ `0xDD` (bytes de diálogo `FE`/`FF` reservados). La caja de diálogo es un mapa en RAM `0x2000` al que el juego cambia a mitad de pantalla; `FGBGLoc` no lo muestra.

## Direcciones conocidas (base JP+v1.2)

| Qué | Offset | Formato |
|---|---|---|
| Nombres de objetos | `0x394BE0`-`0x3953E0` (`Potion` primero, `Elixir` en `0x394C20`) | 256 registros fijos de 8 B (7 tiles + `FF`, relleno `D9`), codificación menú; al final hay nombres de habilidades (`Warning`, `Surprise`) |
| Descripciones (objetos/habilidades) | `0x3953E0`-`0x396E74` (`Recover HP` primero) | 252 registros fijos de 27 B (26 tiles + `FF`, relleno `D9`), codificación menú |
| Nombres de monstruos | `0x396FF2`-`0x3976E8` (`BeeWoman` primero, `God` último; `Basilisk` `0x39725F`, `Goblin` `0x39729E`) | 198 registros fijos de 9 B (8 tiles + `FF`, relleno `D9`), codificación menú |
| Diálogos (`Welcome, friends.` en `0x354BA8`) | `0x354AAD`-`0x357B61` y `0x35C100`-`0x360000` | intercalados con bytecode de eventos, `00`-terminados |
| Menús (`Item` primero, `Keep that rarity!` último) | `0x34B940`-`0x34C0E7` | 175 cadenas `FF`-terminadas de largo variable, codificación menú; campos de ancho fijo rellenos con `D9`; algunos tienen huecos donde el juego pinta números (`Str.    points up!`, `To   F `) |
| Menús de v1.2 (menú Start, `Config`, cabecera de `Gallery`, posada, castillo, tienda, gremio) | `0x34D000`-`0x34D420` | 43 cadenas `FF`-terminadas en **ranuras** de 16 B (`0x34D000`-`0x34D10F`) y de 16/32/64 B (`0x34D110`-`0x34D41F`) rellenas con `FF`; el juego lee desde el inicio de la ranura hasta el `FF`. Punteros: tabla `0x3476B5` (menú Start) y `mov si, 0xD0A0`… en `0x347327`-`0x34736D` (`Config`). Solo en v1.2 |
| Banco `0x33` (modo `ORIGINAL`: guion y nombres del juego de Game Boy) | `0x334000`-`0x3393AA` (antes, gráficos 2bpp) | `00`-terminados, codificación `original`, con bytecode de eventos |
| Combate del juego (v1.2: `Saul` + ` attacks ` + `Goblin` / `with ` + arma + `!`) | `0x385010`-`0x385D60` | modo `palabra`: palabras de 16 bits LE = tile de menú × 2 (`a` = `5C 00`, espacio `B2 01`), fin `FF FF`; ranuras alineadas a 16 B rellenas con `FF FF` (el juego une las piezas a nombres y cifras). `{49}` = ligadura `'s`. Con acentos. La tabla abreviada de `0x383010` (`atk.`, `dmg.`, empaquetada) no se vio en pantalla: sin extraer |
| Combate del modo ORIGINAL (mensajes, `Fight`/`Run`) | `0x32B503`-`0x32B85F`, `0x32EC8C`-`0x32EC9A` | `00`-terminados, codificación `original` (se pinta con la fuente de menú; conversión a tiles sin localizar → sin tildes). Huecos `{2D}` actor, `{2E}` objetivo, `{2F}` arma, `{31}` cifra; `{3B}` fin de mensaje. `EMPTY` y avisos de objetos en combate: `0x381961`-`0x3819CE`, codificación menú |
| Textos de v1.2 dentro del código (SPEC 09): cofres y pantalla de comer carne | `0x358269` (`Item list full!`), `0x35C080` (`Discard which?`), `0x35C090` (` acquired.`), `0x381A30`-`0x381A5A` (`HP`, `Str.`… `Eat`, `Don't`, `Ch.:`, `Now:`) | `FF`-terminados, codificación menú. El cofre copia a RAM `0xD6FE` el nombre del objeto (hasta `D9`/`FF`) + el sufijo de `0x35C090`. Punteros `mov si` en `0x357F0C`/`0x3581CD` (`0x8269`), `0x357F1C` (`0xC080`), `0x35822D` (`0xC090`). Copias muertas (v1.2 movió sus punteros): ` acquired` `0x358260` y `Discard?` `0x358276` |
| Prólogo (`Translation by TowerReversed` …) | mapa `0x28D330`-`0x28D720`; fuente `0x28C830`-`0x28D330` | mapa 28×18 de palabras de 16 bits (byte bajo = tile, alto `0x28`: banco 1, paleta 4); fuente propia de 88 tiles 4bpp packed sin comprimir (fondo `0`, sombra `1`, tinta `2`; mismas letras que la de menú salvo `- ? ! :`; vacíos `01`-`09` `24` `25` `29` `2B`-`2D`), en VRAM tiles `0x200`-`0x257` |
| Intro sobre nubes (8 bloques, 7 frases) | `0x27CE20`-`0x27FA50` | sin comprimir; por bloque: tiles 4bpp de 1 color (`1`; `15` en el último) + mapa de 2 filas (`tile | 0x0800`) en celdas de 16×16 (TL, TR, BL, BR); paletas de 32 B en `0x27CE00` y `0x27F1B0`. Bloques (tiles, ancho): `0x27CE20` 192, `0x27D480` 192, `0x27DAE0` 176, `0x27E0B8` 128 + `0x27E4F8` 208 (VRAM `0x40`, misma pantalla), `0x27EBE0` 160 + `0x27F1D0` 96 (VRAM `0x40`), `0x27F500` 160 (blanco sobre negro). Fuente de 7 filas sin descendentes; mapa FG en `0x1800` |
| Pantalla final de guardar la galería (`You can save your monster gallery data here.`…) | mapa `0x2F320A`-`0x2F35FA`; fuente `0x2F2CEA`-`0x2F320A` | mapa 28×18 de palabras (byte alto `00`); fuente propia de 41 tiles 4bpp packed (fondo `0`, sombra `1`, tinta `2`). Cargador en `0x3C3913` (`mov cx, 0x29` / `mov si, 0x2CEA`; paleta `0x2C6A`; mapa `mov si, 0x320A`, 28×18), banco `0xEF` en el puerto `0xC2` |
| Título (`PUSH ANY BUTTON`, `START`/`CONTINUE`/`ORIGINAL`, ©) | tiras `0x2F7F08`-`0x2F8040`; glifos `0x2F7A28` | 6 tiras de 26 palabras (`índice | 0x2000`) sin comprimir; juego de 39 glifos 8×8 4bpp (color `5`), en VRAM `0x200`+; `00`-`04` `06`-`0A` `0C` `0D` son kana del título japonés sin uso. El logo es otro gráfico (no se toca) |

- El diálogo real está en dos bloques del banco `0x35`: `0x354AAD`-`0x357B61` y `0x35C100`-`0x360000` (censo de SPEC 04, `python herramientas/censo.py`; la SPEC 07 adelantó el inicio de `0x35C133` a `0x35C100` para incluir `If you lose all your{BR}hearts…`). Los bancos `0x34`, `0x358000`-`0x35C000` y `0x36`-`0x38` son código V30 y tablas.
- Diálogos por mundo (SPEC 08, por contenido; el orden de las cadenas sigue al del juego): mundo 1 (continente, Genbu) `0x354AAD`-`0x355418` y `0x35C100`-`0x35D750`; mundo 2 (océano, Seiryu) `0x355418`-`0x355817` y `0x35D750`-`0x35DC38`; mundo 3 en adelante desde `0x355817` y `0x35DC38`.
- Punteros: **sin localizar**. Los diálogos se alcanzan desde el intérprete de scripts de eventos.
- Fuente (diálogo/menús): `0x390080`-`0x392080` (banco `0x39`, dir `0x0080`), **sin comprimir**. 256 tiles de 8×8 en **4bpp packed** (32 B, 2 píxeles por byte, nibble alto = izquierda); tile `n` = byte de menú `n` (`A` = `0x0A` en `0x3901C0`). Colores: `2` tinta, `1` sombra, `9`/`A`/`B` fondo (textura de ventana pintada en cada tile; varía tile a tile). En VRAM se carga en RAM `0x6000` (tile `0x100`), modo de vídeo `0xE0` (color, 4bpp, packed). Verificado con `herramientas/vram.py` (256/256 tiles idénticos). Solo existe en la base v1.2, no en la JP.
- `0x00`-`0x09` de la fuente son ligaduras, no dígitos (los dígitos están en `0xBB`-`0xC4`). `0x2C` = `/`, `0x26` = `‥`, `0x4A`/`0x4B` = `ō`/`ū`, `0xD5`-`0xDE` = bordes de ventana.
- Otra fuente 1bpp (orden ASCII: `0` en `0x32F101`, `A` en `0x32F151`): uso desconocido (no es la de título, intro ni prólogo).

## Extracción (`texto.json`)

`python herramientas/extraer.py` desde la raíz. Tabla de caracteres en `herramientas/tabla.py`; regiones en la constante `REGIONES` de `herramientas/extraer.py`.

Etiquetas en `en`/`es` (reversibles: `codificar(en)` reproduce los bytes de la ROM):

| Etiqueta | Bytes | Significado |
|---|---|---|
| `{BR}` | `0D` | salto de línea (solo diálogo) |
| `{ESPERA}` | `13 0E` | espera / caja nueva (solo diálogo) |
| `{NOMBRE:xx}` | `19 xx` | nombre de personaje `xx` (solo diálogo) |
| `{13 xx}` | `13 xx` | control `13` con subcódigo desconocido |
| `{par}` | ligadura | ligadura confirmada de v1.2 (`{if}` = `6A`; distingue mayúsculas: `{ff}` ≠ `{FF}`) |
| `{XX}` | `XX` | byte sin glifo conocido (control, kana/icono, ligadura sin confirmar) |

- Glifos mapeados: `0-9 A-Z a-z`, espacio, `, ' . - ? ! :` y los 12 acentos de `ACENTOS`. Ligaduras confirmadas como `{par}`; `0x26` (`‥`) y las ligaduras que parten letras siguen en hex. Las ligaduras **no** cuentan como glifo al recortar el borde de los diálogos.
- Registros fijos (objetos, descripciones, monstruos): `en` sin el relleno final `D9`; al codificar se rellena a `registro - 1` tiles (7, 26, 8). Un registro vacío no se extrae; uno sin `FF` es error con su `off`.
- Diálogos: `recortar_dialogo` quita el bytecode de **borde**. La entrada empieza y termina en un glifo, espacio, `{BR}`, `{ESPERA}` o `{NOMBRE:xx}`; `off` apunta a ese primer byte. Lo recortado (hex, `{FF}`, `{13 15}`…) queda intacto en la ROM y fuera del alcance de los lotes. Cadenas sin glifos no se extraen. El bytecode **interno** (entre dos trozos de texto) sigue dentro de la entrada como hex.
- Recorte en modo `dialogo` (SPEC 08; el modo `original` no cambia), en este orden:
  1. `INICIOS_TEXTO` (`extraer.py`): inicio de cadena (tras el `00`) → primer byte del texto, para restos de kana del japonés que ningún comando separa (`OJ{ee}P There's…`, `CSeiry{6B}`) y excepciones de la regla 2. 22 cadenas (mundos 1 y 2). `recortar_dialogo(datos, modo, off)` la consulta con `off`.
  2. Comandos con largo (`COMANDOS_DIALOGO` en `tabla.py`: `01`, `02`, `11` = 3 B; `13`, `16`, `19` = 2 B; `14`, `1A` = 1 B; `COMANDOS_13`: `13 01`, `13 11` = 4 B): sus argumentos no cuentan como glifos. Quita colas como `{11}G` (`11 30 xx`) o `{02}{09}{BR}`.
  3. `14` abre el texto con hablante: si hay un `14` antes de la primera palabra (3 letras seguidas o `{NOMBRE:xx}`), el texto empieza tras el último.
  4. El recorte de borde de siempre.
- `python herramientas/censo_bytecode.py [--desde --hasta] [--detalle]`: prefijos y sufijos alrededor del texto real de cada cadena de diálogo, agrupados por patrón, y largo estimado de cada comando. Sirve para revisar el recorte y añadir casos a `INICIOS_TEXTO`.
- `19 00` (`{NOMBRE:00}`): su `00` corta la cadena; la entrada siguiente empieza por `: …`. Se traduce cada trozo por separado.
- `dudoso`: menos de 4 letras seguidas o más bytes hex que letras (las etiquetas no cuentan como letras).
- Re-extraer conserva `es` por `off`. Si un `off` se movió a `off + k` por el recorte y su `es` empieza exactamente con los `k` bytes recortados (en etiquetas), el `es` migra sin ese prefijo (aviso `MIGRADA`). Igual con el sufijo (SPEC 08): si el texto nuevo es un tramo del viejo y el `es` empieza y acaba con lo recortado, migra sin ambos, también con el mismo `off` (`MIGRADA: … recortado`). Si no, va a `texto_huerfanos.json` (se recupera si el `off` reaparece).

| Región (`REGIONES`) | Rango | Tipo | Fin |
|---|---|---|---|
| `objetos` | `0x394BE0`-`0x3953E0` | `objeto` (registros 8 B) | `FF` |
| `descripciones` | `0x3953E0`-`0x396E74` | `descripcion` (registros 27 B) | `FF` |
| `monstruos` | `0x396FF2`-`0x3976E8` | `monstruo` (registros 9 B) | `FF` |
| `dialogos-1` | `0x354AAD`-`0x357B61` | `dialogo` / `dudoso` | `00` |
| `dialogos-2` | `0x35C100`-`0x360000` | `dialogo` / `dudoso` | `00` |
| `menus` | `0x34B940`-`0x34C0E7` | `menu` (`sin_dudoso`: nunca `dudoso`) | `FF` |
| `menus-v12` | `0x34D000`-`0x34D420` | `menu` (`sin_dudoso`, `ranura`) | `FF` |
| `original` | `0x334000`-`0x3393AA` | `original` / `dudoso` (recorte de bordes como diálogo) | `00` |
| `prologo` | `0x28D330`-`0x28D720` | `mapa` (una entrada por fila de 28 tiles con texto, `paso` 2) | — |
| `galeria` | `0x2F320A`-`0x2F35FA` | `mapa`, modo `galeria` (una entrada por fila de 28 tiles con texto, `paso` 2) | — |
| `titulo` | `0x2F7F08`-`0x2F8040` | `titulo` (una entrada por tira de 26, `paso` 2) | — |
| `combate` | `0x32B503`-`0x32B85F` | `original` / `dudoso` (mensajes de batalla) | `00` |
| `combate-menu` | `0x32EC8C`-`0x32EC9A` | `original` (`Fight`/`Run`) | `00` |
| `combate-objetos` | `0x381961`-`0x3819CE` | `menu` (`sin_dudoso`: `EMPTY`, avisos de objetos) | `FF` |
| `combate-v12` | `0x385010`-`0x385D60` | `menu`, modo `palabra` (`sin_dudoso`, `ranura`, `relleno_fin`) | `FF FF` |
| `cofre-lleno` | `0x358269`-`0x358276` | `menu` (`sin_dudoso`, `hasta` `0x35827E`: pisa la copia muerta de `Discard?`) | `FF` |
| `cofre-v12` | `0x35C080`-`0x35C0A0` | `menu` (`sin_dudoso`, `ranura`) | `FF` |
| `carne` | `0x381A30`-`0x381A5A` | `menu` (`sin_dudoso`, pantalla de comer carne) | `FF` |

Resultado actual: 1 765 entradas (252 `objeto`, 252 `descripcion`, 198 `monstruo`, 257 `dialogo`, 139 `dudoso`, 335 `menu`, 307 `original`, 19 `mapa`, 6 `titulo`); 1 125 con `es` (lotes 01-12 + 3 de prueba). El recorte de SPEC 08 dejó fuera 41 cadenas que eran solo bytecode. Los `dudoso` son bytecode de eventos entre diálogos.

- Modo `palabra` (`tabla.py`): `codificar`/`decodificar` como el menú, pero cada tile es una palabra `tile × 2`; las palabras que no son un tile par (< `0x200`) van como hex de 4 cifras (`{FFFE}`). `terminador`/`relleno`/`buscar_fin` dan el fin (`FF FF`, alineado), el espacio (`B2 01`) y la búsqueda por modo. Con `relleno_fin`, el sobrante hasta el largo del `en` se rellena con `FF FF` y no con espacios (las piezas se unen a nombres: `con ` + `Estoque`).
- Regiones con `paso` 2 (mapas): `en` son los bytes bajos; se leen y escriben con `leer_tramo`/`escribir_tramo` (`extraer.py`), que nunca tocan los atributos. `en` conserva los espacios iniciales (centrado) y va sin los finales; al codificar se rellena a `ancho` con el espacio del modo (`00` mapa, `05` título).

- Los límites de los diálogos salen de `python herramientas/censo.py` (conteo por tipo y proporción de letras por bloque de 4 KB y de 256 B; lista los bloques fuera de `REGIONES` con ≥ 25 % de letras). Código ≈ 5-20 % de letras, texto ≈ 45-75 %.
- Fuera de `REGIONES` (código o tablas): `0x394000`-`0x394BE0`, `0x396E74`-`0x396FF2`, `0x3976E8`-`0x398000`, resto de los bancos `0x34`-`0x39`. La intro es gráfica: no está en `texto.json`, va en `graficos/`.

## Compilación (`rom_mod.wsc`)

`python herramientas/compilar.py [--sin-acentos]` desde la raíz. Lee la base (JP + v1.2 en memoria) y `texto.json`, inserta cada `es` no vacío **in situ** en su `off` y escribe `rom_mod.wsc` (en `.gitignore`).

- Espacio: el `es` codificado no puede superar los bytes del `en` original (objetos: 7 tiles). Sin punteros no hay reubicación.
- **Capacidad por ranura** (SPEC 07, regiones con `ranura`: `menus-v12`): el límite lo da `capacidad(entrada)` de `extraer.py` (única fuente; `compilar` y `aplicar_lote` la usan): desde `off` hasta el siguiente byte no-`FF` de la base tras el terminador del `en` (o `fin`), menos 1 para el `FF` (15 en ranuras de 16 B, 31 en las de 32 B). Escritura: `es` + relleno `D9` hasta el largo del `en` + `FF`; si supera al `en`, ocupa el relleno `FF` de la ranura. El resto de la ranura queda como en la base. Sin `ranura`, `capacidad` = largo del `en`.
- **Capacidad con `hasta`** (SPEC 09, `cofre-lleno`): la región fija a mano el offset (exclusivo) hasta el que la cadena puede crecer sobre bytes muertos (sin punteros); `capacidad` = `hasta - off - 1`. Escritura como en una ranura. `crece(region)` (`extraer.py`) es verdadero con `ranura` o `hasta`; lo usan `compilar` y `aplicar_lote` (aviso `ocupa N tiles, el inglés M`).
- Relleno: el sobrante va con espacio (`D9` menú, `F9` diálogo), **nunca** con terminadores (`FF`/`00`), para no desfasar cadenas.
- `es` igual a `en`: no-op. Entradas `dudoso` con `es`: se insertan con aviso (pueden ser código).
- Acentos (por defecto): dibuja los 12 glifos de `fuente/acentos.txt` en sus tiles de la fuente (`herramientas/fuente.py`; conserva la textura de fondo y calcula la sombra) y codifica con `ACENTOS`. También los dibuja en la fuente del prólogo (`escribir_acentos_prologo`, fondo `0`, tiles de `ACENTOS_MAPA`; error si el tile no está vacío) y escribe los gráficos de `graficos/` (`herramientas/graficos.py`). `ü`, `Ü`, `Ñ` e `Í` no tienen glifo: se transliteran siempre (`u`, `U`, `N`, `I`). La ROM solo cambia en esos tiles y gráficos además del texto.
- `--sin-acentos`: no toca ninguna fuente ni gráfico (la intro queda en inglés); `áéíóúüñÁÉÍÓÚÜÑ` → sin tilde y elimina `¿¡`.
- `MODOS_SIN_ACENTOS = {"original"}`: el banco `0x33` se translitera siempre (su fuente no está localizada).
- Relleno de mapas: tile `00` (prólogo) o `05` (título), solo en los bytes bajos.

### Gráficos (`graficos/*.txt`)

Cabecera `clave: valor` + dibujo `#` (tinta) / `.` (fondo `0`), como `fuente/acentos.txt`:

```
offset: 0x27CE20    primer tile en la ROM
ancho: 192          píxeles (múltiplo de celda)
alto: 16
celda: 16           16 = celdas de 2×2 tiles (TL, TR, BL, BR); 8 = tiles sueltos
color: 1            índice de paleta de la tinta
sombra: 1           opcional: color de la sombra (sin tinta, con tinta a la izquierda o encima)
```

- `intro1.txt`-`intro8.txt`: las 8 frases de la intro en español, centradas en el ancho original (mismo número de tiles; el mapa y la paleta no cambian). Las letras salen de la fuente de las frases inglesas (2 px de trazo, 7 filas, sin descendentes, 1 px entre letras y 4 entre palabras); `L S Y q z j ñ á é í ó` se dibujaron en ese estilo.
- `titulo_O.txt`: glifo `Ó` del título (kana `00`, color `5`).
- `galeria_a.txt`, `galeria_i.txt`: `á` e `í` de la pantalla final de la galería (kana `21`/`22`, tinta `2`, sombra `1`).
- Para retocar una frase se edita su `.txt` (el mismo ancho y alto) y se recompila.
- Todo o nada: si un `es` no cabe, tiene glifo desconocido o la verificación posterior (re-decodificar cada `off`) no coincide, lista los errores (`off`, bytes) y sale con código 1 sin escribir.
- Recalcula el checksum del footer. Con `texto.json` sin `es` y `--sin-acentos`, `rom_mod.wsc` = base salvo los 2 últimos bytes (`DB 00`).
- Pruebas: `python -m unittest discover herramientas` (las que usan la ROM real se saltan si falta `original/`).

Probar en RetroArch:

1. Poner `es` en entradas visibles al inicio, p. ej. un objeto (`0x394BE0` `Potion`) y `0x354BA8` (`Welcome, friends.{BR}…`; conservar los `{BR}` y no pasar del largo).
2. `python herramientas/compilar.py`.
3. RetroArch → Cargar contenido → `rom_mod.wsc` con el core **Beetle Cygne** (`mednafen_wswan`).
4. Ver el texto nuevo en el mensaje de bienvenida (`¡Bienvenidos!`), al salir (`¿Te vas?`) y en el inventario/tienda (`Poción`).
5. Arranque completo: intro (8 frases en español) → título (`PULSA UN BOTÓN`, `INICIAR`/`CONTINUAR`/`ORIGINAL`) → prólogo → `Personajes` (`Humano`, `ESPer H`…) → primer diálogo; y los menús (objetos, tienda, posada, guardar, configuración).

## Lotes y glosario (flujo de traducción)

No se edita `texto.json` a mano: se traduce por lotes `lotes/NN.json` (`{off: es}`) y se aplican con validación.

1. `python herramientas/pendientes.py --tipo objeto [--desde 0x… --hasta 0x…] [--max N] [--referencia lotes/NN.ref.json] > lotes/NN.json` → plantilla `{off: ""}` con entradas sin `es` (`--tipo`: `objeto`/`descripcion`/`monstruo`/`dialogo`/`dudoso`/`menu`/`original`/`mapa`/`titulo`; `--desde` inclusivo, `--hasta` exclusivo). `--referencia` escribe aparte `{off: en}`.
2. Traducir rellenando los `es` del lote (los vacíos se ignoran al aplicar).
3. `python herramientas/aplicar_lote.py lotes/NN.json [lotes/MM.json …]` → valida y escribe en `texto.json` (con `a_json`). Informe por `off` y resumen (aplicadas, sobrescritas, sin cambios, vacías).
4. `python herramientas/compilar.py` → `rom_mod.wsc`.
5. Probar en RetroArch (arriba).

Validación de `aplicar_lote.py` (todo o nada: con un error sale con código 1 y no escribe):

| Comprobación | Resultado |
|---|---|
| `off` no existe en `texto.json` | error |
| No codifica / no cabe, con acentos **y** con `--sin-acentos` | error (usa `compilar.validar_entrada`) |
| Etiquetas fijas distintas de `en` o en otro orden. Fijas (diálogo y `original`): `{ESPERA}`, `{NOMBRE:xx}`, `{13 xx}`, hex `< 0x20`, `{FF}`. Libres: `{BR}` y el resto de hex | error |
| Entrada `dudoso` | aviso |
| Línea de diálogo (entre `{BR}`/`{ESPERA}`) más larga que la más larga del `en` | aviso |
| Término del glosario en `en` (palabra completa) cuyo `es` no está en el `es` del lote | aviso |
| Sobrescribe un `es` previo distinto | aviso |
| Región con `ranura` y el `es` ocupa más tiles que el `en` (`ocupa N tiles, el inglés M`) | aviso (comprobar la ventana en el emulador) |

- `lotes/glosario_es.json`: `{en: es}`. Nombres propios con `es` igual a `en`. Solo avisa; no traduce.
- Aplicar el mismo lote dos veces deja `texto.json` igual. Dos lotes con distinto `es` para el mismo `off` en la misma llamada: error.
- Los lotes se leen con o sin BOM (`>` de PowerShell escribe BOM).
- Hechos: `lotes/01.json` (diálogos del primer mundo, `0x354AAD`-`0x355400` y `0x35C133`-`0x35D600`; 50 traducidos, 2 sin inglés legible). Al traducir diálogos con bytecode interno, los controles (`{13 xx}`, hex `< 0x20`) deben quedar en el **mismo offset de byte** que en el `en`: se rellena con espacios antes de cada control.
- Hechos: `lotes/02.json` (116 menús de `0x34`, 3 tiras del título y las 16 razas de `Chara. Select`: `Humano`/`Humana`/`ESPer H`/`ESPer M`) y `lotes/03.json` (prólogo, 10 filas centradas en 28 tiles). En los menús con huecos para números (`Str.    points up!` → `Fue.    puntos más.`) los huecos quedan en la misma posición. Sin traducir a propósito: marcadores/cifras, ligaduras dudosas (`{ei}{hi}{le}{at}`), `Gen`/`{49} history`, `B`/`S`/`E`, familias de monstruos (`Fish`…), `Inn` (no cabe `Posada`), `Stereo`, `Chateau`, `ORIGINAL`, el aviso legal del título (familias, `Stereo`, `Chateau` y `{49} history` entran en el lote 04).
- Hechos: `lotes/04.json` (SPEC 07, 72 entradas): toda la tabla `menus-v12` salvo `      K{er}o`, las 24 familias de monstruos de `Gallery` (`0x34BD4A`-`0x34BE0A`, máx. 7 tiles: `H.Insec`, `Cangr.`, `Esquel.`, `Lamia`…), restos de `menus` (`Opc.`, `E{st}é{re}o{2C} Mono`, `{49} h{is}toria`, `Castillo`), el diálogo de los corazones (`0x35C100`) y el de Genbu (`0x35FCC0`, bytecode final `{11}G` en el mismo byte). `Config` → `Opc.` (menú Start y tabla vieja). El recuadro del menú Start admite 5 tiles: `Equip` → `Equi.` (`Equipo` y `Opcion{es}` se salían). `Time00:00` → `Tpo.00:00` (4 letras: las cifras no se mueven). Las cadenas repetidas entre las dos tablas usan la misma traducción. Motivos de lo no traducido: `specs/07-menus-v12-galeria.md`.
- Hechos: `lotes/05.json` (SPEC 08, 64 entradas, referencia `lotes/05.ref.json`): resto del mundo 1 y todo el mundo 2 (`0x355418`-`0x355817`, `0x35D600`-`0x35DC38`), 41 traducidas (39 `dialogo` + `, you` y `: Aah!`); 23 vacías (restos de kana / bytecode). Mensajes de objeto obtenido abreviados justo al tamaño: `SemAire`, `OrbeAzul`, `OrbRojo`, `XPoción`. Si a una entrada la sigue texto en la ROM (`‥‥`, `ō`), el `es` mide exactamente lo mismo que el `en` (el relleno se vería). Acertijo: `, you` → `, con` + `una roca.` / `el arma Seiry{6B}t` / `una aguja de oro.` / `las manos vacías.…`. Ampliación: tienda del mundo 1 (`Fuerza`, `Ag{il}{id}ad`, `Espadón`, `Segur`, `Estoque`, sus descripciones y `B`/`S`/`E` → `C`/`V`/`S`) y el sello de la torre (`  Negro` + ` es el sello{BR}del portal.`, relleno delante). Combate del juego (`combate-v12`, modo `palabra`, 91 piezas con acentos: ` ataca a `, `con `, ` daño`, `¡Falló!`, `¡Golpe crítico!`; `{49}`/`'s` → ` y cía.`, ` tiene`…), `EMPTY` → `Vacío` (`combate-objetos`) y el combate del modo ORIGINAL (`combate`, `combate-menu`, banco `0x32`: 55 mensajes sin tildes, `Fight`/`Run` → `Pega`/`Huir`). Motivos y decisiones: `specs/08-dialogos-mundos-1-2.md`.
- Hechos: `lotes/06.json` (2 menús de `0x34` que usaban en la base tiles hoy ocupados por acentos): `0x34B981` hora de `Guardar` (`T. 00{D4}00`, `D4` era un `:` pequeño, ahora `ú`) → `T. 00:00` con el `:` normal; `0x34BD01` `Family:` de `Gallery` (`F{51}{B9}{BA}`, `BA` era parte de la ligadura, ahora `ñ`) → `Tipo:`. Un `en` de menú que se decodifica con acentos indica este caso.
- Hechos: `lotes/07.json` (246 entradas): todas las descripciones de objetos, equipo, técnicas y habilidades de monstruos (`0x3953E0`-`0x396E74`), máx. 26 tiles, sin ligaduras. Abreviaturas como en los menús: `Fue.`, `Agil.`, `Def.`, `{2C}` entre campos (`Casco de bronce{2C}Def.3`), `Ven`/`Sue` (`Res.arma{2C}est.exc.Ven{2C}Sue`). `Dragon Palace` queda como nombre propio.
- Hechos: `lotes/08.json` (229 entradas): nombres de objetos, equipo y técnicas/habilidades (`0x394BE0`-`0x3953E0`, máx. 7 tiles). Prefijos abreviados: `Esp`/`Esc`/`Casc`/`Arm`/`Gua`/`Zap`/`Lib`/`Bác`/`Llv` + material (`EscBron`, `GuaOro`, `LibFueg`…); ligaduras solo donde no cabe (`EspM{it}r{il}`; `Hammer` → `Mazo`, sin ligadura). Iconos `{D0}`/`{CF}` delante se conservan (`{D0}Fuego`). Mismos nombres que los diálogos (`SemAire`, `OrbRojo`, `XPoción`; `OrbAzul` aquí por los 7 tiles). Sin traducir a propósito: `Elixir`, `HP200`-`HP600`, objetos `King`, `ROM`, `Katana`, `Excalibur`, `Masamune`, `Derringer`, `Magnum`, `Bazooka`, el cañón `V…Gun`, la armadura de Guan Yu y `Harite`.
- Hechos: `lotes/09.json` (43 entradas): mundo 3 (cielo de Byakko, `0x355817`-`0x356232` y `0x35DC38`-`0x35E420`). Tramos entre bloques de bytecode rellenados con espacios hasta el largo inglés (bytecode en su byte); restos de kana delante del texto intactos. Líneas visibles ≤ 24 tiles. Sin traducir: `Betray m` / `ou'll{BR}be sorry.` (`0x3559C0`, `0x3559D0`: trozos sueltos, no se sabe cómo se unen) y los `dudoso`. `Prisoner` → `Preso`, `Elite` → `Élite`, `Guard` → `Guardia`, `C.O.` → `Jefe`, `Statue` → `Estatua`.
- Hechos: `lotes/10.json` (99 entradas): mundo 4 (ciudad de Suzaku, `0x356232`-`0x356E87` y `0x35E420`-`0x35F240`) y el final (God, Ashura, epílogos, `0x356E87`-`0x357B61` y `0x35F240`-`0x360000`). Con esto el diálogo del modo normal está completo; quedan 16 `dialogo` que son restos de kana, los registros `Arthur{46}{46}11F 19-3-21`… y `Betray m`. `{ESPERA}` es etiqueta fija (mismo número y orden). Bytes de texto sueltos entre dos bloques de bytecode (`{fl}`, `V`) se conservan como tramo propio. `Gang Member` → `Pandillero`, `Boss` → `Jefe`, `Old Man` → `Anciano`, `Master` → `Dueño`, `Passenger` → `Viajero`; `God`, `King Armor` y `Lord Ashura` quedan en inglés.
- Hechos: `lotes/11.json` (SPEC 09, 12 entradas): cofres (`¡Inventario lleno!`, `¿Cuál desechas?`, sufijo ` a la bolsa.`, sin género: `Poción a la bolsa.`) y pantalla de comer carne (`Fue.`, `Agi.`, `Maná`, `Eat`/`Don't` → `Sí`/`No`, que antes se veía `Doné`; `Now:`/`Ch.:` → `Act:`/`Nvo:`, monstruo actual / nuevo). `HP` y `Def.` iguales. Motivos: `specs/09-cofres-y-carne-v12.md`.
- Hechos: `lotes/12.json` (9 filas): pantalla final de guardar la galería (`Tu galería de monstruos{BR}se puede guardar aquí.` / `Tus datos actuales se sobrescribirán.` / `Tras cargar los datos guardados, podrás jugar de nuevo desde el principio conservando la galería que has reunido.`), centradas en 28 tiles. Su fuente solo tiene las mayúsculas `Y T L`: cada frase empieza por `T`.

## Espacio libre (candidatos, verificar)

Bloques `FF` ≥ 16 KB: `0x2DB900` (0x14700), `0x385D4E` (0xA2B2, en banco de texto), `0x3C4F57` (0xB0A9), `0x2F8040` (0x7FC0), `0x1D60E0` (0x9F20). Ojo: `0x397FFD` cruza el límite de banco `0x39`/`0x3A`.

## Emulador

- Pruebas de juego: **RetroArch** (lo usa el usuario) con el core **Beetle Cygne** (`mednafen_wswan`).
- Ingeniería inversa (VRAM, breakpoints, trazar punteros): RetroArch no tiene debugger → Mednafen standalone (debugger WS) o ares.
- Volcado de VRAM sin debugger: `python herramientas/vram.py <state> [--salida volcados/X] [--firma HEX --off-firma 0x6140]` → `ram.bin` + PNG de tiles (2bpp y 4bpp). Lee save states de Beetle Cygne (RZIP/RASTATE/Mednafen, entrada `RAM` de `MEMR`). States de referencia en `original/states/` (gitignored).

## Distribución (parcheador, SPEC 10)

Copiado del parcheador de FF II (`FF2_Traduccion/parche/`), adaptado a una ROM de 4 MB y a BPS.

```bash
python parche/build_patch.py            # → parche/bps/*.bps + parches.json (ROM española compilada en memoria)
python parche/aplicar.py <rom> <salida>  # misma lógica que la ventana
parche\build_exe.bat                    # → dist/MakaiToushiSaGa_Traduccion_ES_v1.0/ y .zip (--onedir)
python -m unittest discover parche
```

- `bps.py`: BPS estándar en Python puro. `crear_bps` solo emite `SourceRead`/`TargetRead` (cambios in situ, mismo tamaño); `aplicar_bps` acepta las 4 acciones y comprueba los CRC32 de origen, destino y parche.
- Entradas aceptadas (un `.bps` por cada una, todas dan la misma ROM): inglesa v1.2 (`A4308378`), inglesa 2011 `[T+Eng]` (`2F43F929`), japonesa `[!]` (`1B6F5F30`). `parches.json`: SHA-1 de entrada → `.bps`, y `destino_sha1` (= SHA-1 de `rom_mod.wsc` con acentos).
- `aplicar.py`: tamaño 4 MB → SHA-1 (ya traducida / desconocida) → BPS → verifica `destino_sha1` → escribe; si falla al escribir, borra la salida. Mensajes para el usuario en `PatchError`. Recursos con `resource()` (`sys._MEIPASS` en el `.exe`); los `.bps` van en `parche/bps/` (repo) o `_internal/` (`.exe`).
- `gui.py` (tkinter): Parchear / Léeme / Salir, barra en hilo aparte, música `saga_sound.mp3` (arreglo propio del usuario) con MCI (`musica.py`), pie de Léeme con «Invítame una Poción». `make_icon.py` (Pillow): `icono.png` → `icono.ico`; `titulo_saga.png` (letras claras sobre negro) → `titulo_380.png` sobre franja azul noche; logo personal y PayPal como en FF II.
- `build_exe.bat` necesita CRLF (`.gitattributes`). `--onedir`: el `--onefile` lo marca Defender (`Sabsik.TE.A!ml`).
- Generados fuera de git: `parche/bps/`, `parche/icono.ico`, `build/`, `dist/`, `*.spec`. Release: `.zip` + los 3 `.bps`.

## Documentos

- `README.md`: jugadores (capturas en `docs/capturas/`). `DESARROLLO.md`: desarrolladores. `specs/`: specs numeradas.
