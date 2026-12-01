# SPEC 05 — Fuente, ligaduras, acentos y lote 01

> **Status:** Implementado
> **Depends on:** SPEC 02, SPEC 03, SPEC 04
> **Date:** 2026-11-30
> **Objective:** Localizar la fuente del juego, confirmar las ligaduras de v1.2 y añadir glifos para `áéíóúüñÁÉÍÓÚÑ¿¡`, de modo que `compilar.py` funcione sin `--sin-acentos`; y traducir el primer lote real: los diálogos del inicio del juego (primer mundo).

## Por qué existe

- Hoy todo se compila con `--sin-acentos` (`Pocion`, `Te vas?`). El español sin tildes ni `¿¡` no es publicable.
- Las ligaduras de v1.2 (`6A` ≈ `if`, `7F` ≈ `ro`) siguen en hex (`Cruc{6A}ix`, `C{69}adaMan`), así que objetos, descripciones y diálogos con ligaduras no se pueden traducir con seguridad.
- La fuente no aparece sin comprimir en la ROM (1bpp/2bpp). Sin saber dónde está ni qué tiles quedan libres, no se pueden dibujar glifos nuevos.
- Ya hay 250 `dialogo` extraídos y limpios (SPEC 04). El inicio del juego (pueblo de la Torre, Hero's Town, los tres reyes) es lo primero que ve el jugador y sirve de prueba real del flujo de lotes.

## Alcance

**Dentro:**

- `herramientas/vram.py`: extraer la RAM interna (64 KB, incluye tiles y mapas) de un *save state* de RetroArch / Beetle Cygne y volcar los tiles a PNG (PNG escrito con `zlib`, sin dependencias).
- Localizar los datos de la fuente en la ROM a partir del volcado (búsqueda directa de los bytes de tiles; si no aparecen, documentar la compresión).
- Confirmar las ligaduras comparando glifos del volcado con el texto conocido, y añadirlas a `tabla.py` como etiquetas con nombre.
- Censo de uso de tiles (`0x48`-`0xD8`) para elegir 15 tiles libres para `áéíóúüñÁÉÍÓÚÑ¿¡` (`Ü` no se usa en español latino de juego; queda fuera).
- Dibujar los glifos nuevos en un archivo de texto del repo y escribirlos en la fuente al compilar.
- `compilar.py` sin `--sin-acentos` usa los glifos nuevos; `--sin-acentos` se conserva como alternativa.
- **Lote 01**: diálogos del primer mundo, traducidos, aplicados con `aplicar_lote.py` y probados en RetroArch. Ampliación del glosario con los nombres propios del primer mundo.
- Pruebas y documentación.

**Fuera de alcance (specs futuras):**

- Intro, pantalla de título, `PUSH ANY BUTTON`, `START/CONTINUE/ORIGINAL`, `Chara. Select` y demás menús: no están en las codificaciones conocidas (búsqueda en ASCII, menú y diálogo sin resultados). Van en SPEC 06 (misma técnica de VRAM, otra fuente/codificación).
- La fuente grande de la intro.
- Punteros, reubicación y textos más largos que el original.
- Separar el bytecode interno que parece texto (`9OJ2P `, `ZB`, `{ESPERA}{45}.1O42{E6}E`).
- Parches BPS/IPS.

## Censo previo

Tiles `0x48`-`0xD8` (codificación menú; en diálogo `+0x20`): kana/kanji/iconos heredados del japonés. v1.2 reutiliza parte como ligaduras para que los nombres quepan. Vistos en `texto.json` actual:

| Uso | Ejemplos |
| --- | --- |
| Ligaduras en objetos | `Cruc{6A}ix` (`if`), `Eyed{7F}ps` (`ro`) |
| Ligaduras en monstruos | `C{69}adaMan`, `Mant{70}K{6D}g`, `Bar{8C}cuda`, `Lev{8E}than`, `B{78}ckRose` |
| Ligaduras en descripciones | `B{8D}ng`, `f{7F}m`, `abi{7A}{95}es`, `Ag{A0}`, `th{54}`, `reviv{57}`, `cryst{50}` |
| Iconos / separadores | `{2C}` (`,` estrecha), `{BB}`-`{C1}` en `Add {C0}-{BD}{BB} human HP` |
| Diálogo | `{46}` (`…`), `{4D}` en diálogo |

Un tile solo es **libre** si no aparece en ninguna entrada de `texto.json` **ni** en el volcado de VRAM de menús, combate y diálogo (lo usa el código directamente, p. ej. bordes de ventana o cursor).

## Modelo de datos

```python
# herramientas/tabla.py
LIGADURAS: dict[int, str]       # tile -> par, solo confirmadas con el volcado. p. ej. {0x6A: "if", 0x7F: "ro"}
ACENTOS: dict[str, int]         # glifo -> tile libre. p. ej. {"á": 0x..., "¿": 0x..., ...}
```

- **Ligaduras como etiquetas con nombre:** `decodificar` produce `{if}`, no `if`, para no romper la reversibilidad (`if` escrito con dos tiles sigue siendo `if`). `codificar("{if}")` → `6A`. En `es`, el traductor puede usar letras sueltas o la etiqueta, según el espacio.
- **Acentos como glifos normales:** `codificar("Poción")` usa el tile de `ó`. `decodificar` lo devuelve como `ó`.
- `aplicar_lote.py`: con `ACENTOS` completo, `á`… y `¿¡` cuentan 1 byte (como ya prevé SPEC 03). `{if}` y las demás ligaduras pasan a ser etiquetas libres (como el hex de ligaduras hoy).

```text
# fuente/acentos.txt — un glifo por bloque; 8x8, '#' = tinta, '.' = fondo
ó
..##....
.##.....
........
.####...
##..##..
##..##..
.####...
........
```

```python
# herramientas/vram.py
def leer_state(ruta: Path) -> bytes                 # RAM interna de 64 KB desde un save state
def tiles_a_png(ram: bytes, desde: int, n: int, ruta: Path, bpp: int) -> None
def buscar_en_rom(base: bytes, tiles: bytes) -> list[int]   # offsets donde aparecen los tiles
```

## Resultado del censo (paso 5)

`python herramientas/censo_tiles.py` con `original/states/{titulo,dialogo,objetos,combate,estado}.state`. Criterio: sin uso en objetos/descripciones/monstruos, en diálogo solo como bytecode (nunca pegado a 4+ letras), fuera de los mapas BG/FG, de `0x2000`-`0x3FFF` (la caja de diálogo es un mapa en `0x2000`) y de los sprites, y tile ≤ `0xDD` (los bytes de diálogo `FE`/`FF` se reservan).

| Glifo | Tile | Diálogo | Glifo | Tile | Diálogo |
| --- | --- | --- | --- | --- | --- |
| `á` | `C5` | `E5` | `Á` | `D3` | `F3` |
| `é` | `B8` | `D8` | `É` | `CC` | `EC` |
| `í` | `CD` | `ED` | `Ó` | `25` | `45` |
| `ó` | `C7` | `E7` | `Ú` | `CB` | `EB` |
| `ú` | `D4` | `F4` | | | |
| `ñ` | `BA` | `DA` | | | |
| `¿` | `24` | `44` | `¡` | `7D` | `9D` |

## Lote 01 — diálogos del primer mundo

Rangos (diálogos del pueblo inicial, Hero's Town, castillos de los tres reyes y la cueva de los bandidos):

| Rango | Contenido |
| --- | --- |
| `0x354AAD`-`0x355400` | mensajes de sistema (`Dead.`, `Locked.`), NPC del pueblo, bienvenida, chica del pueblo, reyes, ministro, Hero's Town |
| `0x35C133`-`0x35D600` | torre, `You're leaving?`, King Armor, Bandit Chief, King Sword, King Shield, estatua |

- Generación: `python herramientas/pendientes.py --tipo dialogo --desde 0x354AAD --hasta 0x355400 --referencia lotes/01.ref.json > lotes/01.json` y el segundo rango añadido al mismo lote.
- Ya traducidos (se mantienen, con tildes reales): `0x354BA8`, `0x35C170`, `0x394BE0`.
- **Regla del bytecode con forma de letras:** solo se traduce el tramo de inglés legible. Todo lo que va antes o después (`9OJ2P `, `ZB`, `{ESPERA}{45}.1O42{E6}E`, `2{05}{01}{07}`) se copia literal en `es`. Las entradas sin inglés legible (`,?uK CaFnC`, `j2a{BR}VLH8I1FYOk`) se dejan vacías.
- Nombres propios sin traducir (se añaden al glosario con `es` = `en`): `King Sword`, `King Armor`, `King Shield`, `Hero's Town`, `Hero's Statue`, `Shield Castle`, `Armor Castle`, `Sword Castle`. Roles sí se traducen: `Minister` → `Ministro`, `Bandit Chief` → `Jefe bandido`.
- Largo: el `es` codificado no supera al `en` (in situ). Si no cabe, se acorta la frase; nunca se borra un control.

## Plan de implementación

1. `vram.py`: leer un *save state* de RetroArch (Beetle Cygne), localizar la RAM interna de 64 KB dentro del estado y volcar la zona de tiles a PNG (2bpp y 4bpp). El usuario aporta 3 states: diálogo abierto, menú de objetos y combate.
2. Identificar en el PNG los tiles de la fuente y su índice. Confirmar que el índice coincide con la tabla (`A` = tile `0x0A`).
3. Buscar los bytes de esos tiles en la ROM (`buscar_en_rom`). Si aparecen, anotar offset y formato. Si no, documentar el hallazgo (compresión) y **parar el bloque de acentos** para decidir con el usuario antes de seguir (ver Riesgos).
4. Confirmar ligaduras con el volcado y llenar `LIGADURAS` como etiquetas con nombre. Re-extraer: `texto.json` cambia `{6A}` → `{if}`, etc.; `verificar` sigue reproduciendo la ROM.
5. Censo de uso de tiles (`texto.json` + volcados) y elección de 15 tiles libres para `ACENTOS`. Anotar la tabla en la spec y en `CLAUDE.md`.
6. `fuente/acentos.txt` con los 15 glifos y `compilar.py` que los escribe en la fuente (en el formato del paso 3). Sin `--sin-acentos`, los acentos se codifican con `ACENTOS`.
7. Glosario: nombres propios del primer mundo. Generar `lotes/01.json` + `lotes/01.ref.json`.
8. Traducir el lote 01 con las reglas de arriba y aplicarlo con `aplicar_lote.py` (sin errores; avisos revisados).
9. Pruebas `unittest`: lectura de state sintético, PNG válido, ligaduras reversibles (`{if}` ↔ `6A`, `if` ↔ `2 tiles`), acentos codifican a su tile, escritura de glifos en la fuente, `--sin-acentos` sigue funcionando.
10. Compilar sin `--sin-acentos`, probar en RetroArch y actualizar `CLAUDE.md`.

## Criterios de aceptación

- [x] `python herramientas/vram.py <state>` genera un PNG con la fuente reconocible, sin dependencias externas.
- [x] Offset y formato de la fuente documentados en `CLAUDE.md` (o, si está comprimida, el hallazgo documentado y la decisión del usuario registrada en esta spec).
- [x] `LIGADURAS` contiene solo ligaduras confirmadas; `texto.json` las muestra como `{if}`… y `verificar` pasa. (61 ligaduras; 384 entradas las usan)
- [x] Los 15 tiles de `ACENTOS` no aparecen en ninguna entrada ni en los volcados de VRAM. (12 tiles, ver Decisiones; `censo_tiles.py` los da todos libres)
- [x] `python herramientas/compilar.py` (sin `--sin-acentos`) genera `rom_mod.wsc` y en RetroArch se ven `Poción`, `¡Bienvenidos!` y `¿Te vas?` con sus glifos.
- [x] `--sin-acentos` sigue generando una ROM válida.
- [x] `lotes/01.json` aplicado sin errores; todos los diálogos con inglés legible de los dos rangos tienen `es`. (52 de 54; `0x354CFF` y `0x355107` son bytecode sin inglés legible)
- [x] Recorrido en RetroArch del primer mundo (pueblo, Hero's Town, castillos) sin texto corrupto, cuelgues ni eventos rotos.
- [x] `python -m unittest discover herramientas` pasa. (134 pruebas)

## Decisiones

- **Sí:** volcar VRAM desde *save states* de RetroArch, que el usuario ya usa. Mednafen standalone solo si el state no basta.
- **Sí:** ligaduras como etiquetas con nombre (`{if}`) y no como letras sueltas, para mantener `codificar(decodificar(b)) == b`.
- **Sí:** 15 glifos (`áéíóúñÁÉÍÓÚÑ¿¡` y `ü`). `Ü` mayúscula no entra.
- **Cambio (2026-11-30, decisión del usuario en el paso 5):** **12 glifos** (`áéíóúñÁÉÓÚ¿¡`); `ü`, `Ñ` e `Í` quedan fuera y se escriben `u`, `N`, `I`. El censo con los 5 states (título, diálogo, objetos, combate, estado) deja 14 tiles sin uso, pero `DE`/`DF` dan los bytes de diálogo `FE`/`FF` (bytecode y control fijo) y se descartan: quedan 12. `D1` lo usan estado y combate.
- **Sí:** glifos dibujados en texto plano (`#`/`.`) en el repo: revisables en un diff y sin herramientas gráficas.
- **No:** intro, título ni menús en esta spec (SPEC 06).
- **No:** reubicar textos. Si una frase no cabe, se acorta.

## Riesgos

| Riesgo | Mitigación |
| --- | --- |
| La fuente está comprimida en la ROM | Paso 3 se detiene y se decide con el usuario: escribir un compresor compatible, o cargar los glifos nuevos desde una zona libre con un pequeño parche de código (spec aparte). Las ligaduras y el lote 01 siguen adelante con `--sin-acentos`. |
| El formato del save state de Beetle Cygne no es el esperado | Buscar la RAM por firma (tiles de `A`-`Z` conocidos). Alternativa: volcado manual con el debugger de Mednafen standalone. |
| Un tile "libre" lo usa el código (cursor, bordes, iconos de combate) | Se exige que no aparezca en ningún volcado (diálogo, menú, combate). Revisión visual en RetroArch. |
| Ligadura mal identificada | Solo se mapean las vistas en el volcado; el resto sigue en hex. |
| Bytecode con forma de letras alterado en el lote 01 | Regla de copia literal; el recorrido en RetroArch del primer mundo es criterio de aceptación. |
| Traducción más larga que el original | Acortar; `aplicar_lote.py` ya lo rechaza. |

## Lo que **no** entra en esta spec

- Intro, título y menús (SPEC 06).
- Punteros y reubicación de textos.
- Bytecode interno de las cadenas e intérprete de eventos.
- Parches de distribución.

Cada uno, si llega, va en su propia spec.
