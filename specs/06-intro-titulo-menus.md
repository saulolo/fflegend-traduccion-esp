# SPEC 06 — Intro, título, prólogo y menús

> **Status:** Implementado
> **Depends on:** SPEC 05
> **Date:** 2026-11-30
> **Objective:** Traducir lo primero que ve el jugador: la intro sobre nubes, la pantalla de título (`PUSH ANY BUTTON`, `START/CONTINUE/ORIGINAL`), el prólogo (`Translation by TowerReversed…`) y todos los menús del juego (selección de personaje, objetos, tienda, posada, guardar, configuración).

## Por qué existe

- Con la SPEC 05 el primer mundo ya se juega en español, pero el arranque (intro, título, prólogo) y todos los menús siguen en inglés.
- Prueba en RetroArch (2026-11-30): el usuario reportó en inglés la intro sobre nubes, la pantalla de título, el prólogo y `Chara. Select`.
- Ninguno de esos textos está en `REGIONES`: unos están en una tabla de menús sin extraer, otros en un banco con otra codificación y otros no aparecen como texto (gráficos).

## Hallazgos previos (búsqueda en la ROM base)

| Pantalla | Estado | Dónde | Cómo se encontró |
|---|---|---|---|
| Menús: `Item`, `Ab{il}{it}y`, `Cha{ra}.S{el}ect`, `Str.`, `A:OK  B:Back`, tienda, posada, guardar, `Config`… | texto, codificación **menú** | tabla `0x34B940`-`0x34C0E7` (banco `0x34`), cadenas `FF`-terminadas de largo variable | `codificar("Select", "menu")` en `0x34BA68` |
| Lista de `Chara. Select` (`Human M`, `ESPer F`, `ScissorBug`…) | texto, codificación menú | región `monstruos` (`Human` en `0x3975F5`); ya está en `texto.json` | ídem |
| Prólogo (`Translation by TowerReversed`, `The tower that stands…`, `And now, there is another…`) | **mapa de tiles** de 16 bits (corregido en el paso 2; ver Decisiones) | `0x28D368` (el de `0x338C80` es la versión del modo `ORIGINAL`) | búsqueda relativa de 16 bits |
| Banco `0x33` completo | texto, misma codificación que el prólogo | `0x334000`-`0x339000` (~20 KB; 43-57 % de letras por bloque de 4 KB) | ídem; repite diálogos del banco `0x35` (`This is the Hero's Town`, `Shield Castle is beside this town`), probablemente el guion del modo `ORIGINAL` |
| Intro sobre nubes (`The tower that stands at the center` / `of the world is said to lead to paradise.` / `And now, there is another...`) | **no aparece como texto** en ninguna codificación | ¿gráficos? | búsqueda directa y relativa sin resultados para `tower that` |
| Título: `PUSH ANY BUTTON`, `START`, `CONTINUE`, `ORIGINAL` | **no aparece como texto** (`START` solo en el menú de selección) | ¿gráficos? | búsqueda relativa sin resultados para `CONTINUE`/`ORIGINAL` |

Codificación del banco `0x33` (provisional, a confirmar en el paso 2):

| Glifo | Byte |
|---|---|
| `a`-`z` | ASCII + `0x47` (`a` = `A8`) |
| `A`-`Z` | ASCII + `0x49` (`A` = `8A`; con `+0x47` sale `Leanne` por `Jeanne`) |
| espacio | `FF` |
| salto de línea | `0D` (diálogo); `0A` en el prólogo (¿salto centrado?) |
| fin | `00` |
| `.` `!` `?` `:` | `C6` `CA` `C9` `CB` (por contexto) |
| `,` `'` | por confirmar (salen como `\|` y `}` con `+0x47`) |
| controles | `19 xx` nombre, `13`, `01 xx`… parecidos a los del banco `0x35` |

- El prólogo y la intro usan **fuentes distintas** de la de diálogo (pantallas 26-30 del reporte): el prólogo, una fuente con contorno; la intro, una fuente negra sobre nubes. Candidata para el prólogo: la fuente 1bpp en orden ASCII de `0x32F101` (`A` en `0x32F151`), anotada en `CLAUDE.md`.

## Alcance

**Dentro:**

- **Menús**: nueva región `menus` (`0x34B940`-`0x34C0E7`, tipo `menu`, `FF`-terminada) en `extraer.py`, con los límites exactos confirmados por censo. Ya usa la fuente con acentos de la SPEC 05.
- **Banco `0x33`**: codificación nueva en `tabla.py` (`modo="original"`) y región `original` (`0x334000`-`0x339000`) en `extraer.py`, con recorte de bordes como en los diálogos. `compilar.py` y `aplicar_lote.py` la soportan.
- **Prólogo**: traducirlo. Localizar su fuente y, si hay tiles libres, añadir los acentos (mismo método que la SPEC 05: `vram.py`, censo, `fuente/`); si no, transliterar solo esa pantalla.
- **Intro y título (gráficos)**: localizar los tiles con `vram.py` y `buscar_en_rom`. Si están sin comprimir, redibujarlos en español desde archivos de texto del repo (`graficos/*.txt`, `#`/`.` como `fuente/acentos.txt`) y escribirlos al compilar.
- **Lote 02**: tabla de menús completa + nombres de la lista de `Chara. Select`. **Lote 03**: prólogo.
- Pruebas y documentación.

**Fuera de alcance (specs futuras):**

- Traducir el resto del banco `0x33` (guion del modo `ORIGINAL`): se extrae, pero se traduce por lotes en specs futuras.
- Logo `SaGa` / `魔界塔士` y la marca `SPIRIT WORLD TOWER WARRIOR`: son logotipo, se conservan.
- `©1989,2002 SQUARE CO.,LTD. LICENSED BY BANDAI`: aviso legal, se conserva.
- Gráficos comprimidos: si la intro o el título están comprimidos, se documenta y se decide aparte (ver Riesgos).
- Punteros y reubicación: si un texto no cabe, se acorta.
- Parches BPS/IPS.

## Modelo de datos

```python
# herramientas/tabla.py
codificar(texto, modo)      # modo: "menu" | "dialogo" | "original"
decodificar(datos, modo)

# herramientas/extraer.py — REGIONES nuevas
{"nombre": "menus",    "desde": 0x34B940, "hasta": 0x34C0E7, "tipo": "menu",     "fin": 0xFF}
{"nombre": "original", "desde": 0x334000, "hasta": 0x3393AA, "tipo": "original", "fin": 0x00}  # censo del paso 3: el texto sigue hasta `into buildings.`
{"nombre": "prologo",  "desde": 0x28D330, "hasta": 0x28D720, "tipo": "mapa", "ancho": 28, "paso": 2}  # decisión del paso 2; 28×18 tiles, fila 0 vacía
```

- `tipo` nuevos en `texto.json`: `menu` (ya existe en `compilar.py`) y `original` (+ `dudoso` como en diálogos). `pendientes.py --tipo` los acepta.
- `{BR}` en `original` = `0D`; el `0A` del prólogo se mapea a su etiqueta cuando se confirme (p. ej. `{CR}`).
- Gráficos: `graficos/<pantalla>.txt` con el dibujo en `#`/`.` y una cabecera con offset, formato (bpp, packed/planar) y tamaño en tiles. Lo escribe `compilar.py` (sin `--sin-acentos`, igual que la fuente).

## Plan de implementación

1. **States**: el usuario guarda en RetroArch states de: intro sobre nubes (una por frase), título `PUSH ANY BUTTON`, menú `START/CONTINUE/ORIGINAL`, prólogo y `Chara. Select`. Se copian a `original/states/`.
2. **Codificación del banco `0x33`**: completar la tabla (mayúsculas, puntuación, `,` `'`, `0A`, controles) contrastando con el prólogo de la pantalla y con los diálogos repetidos del banco `0x35`. Añadir `modo="original"` a `tabla.py`, reversible.
3. **Regiones nuevas**: `menus` y `original` en `extraer.py`, con límites confirmados (censo por bloque, como `censo.py`). Re-extraer: `verificar` pasa y los `es` existentes se conservan.
4. **Compilación**: `compilar.py` y `aplicar_lote.py` soportan `original` (relleno con `FF` espacio, nunca `00`; validación de etiquetas fijas como en diálogo).
5. **Fuente del prólogo**: localizarla con `vram.py` sobre el state del prólogo. Censo de tiles libres y acentos (`fuente/` + `fuente.py`), o transliterar si no hay sitio (decidir con el usuario).
6. **Gráficos de intro y título**: volcar con `vram.py`, buscar los tiles en la ROM y documentar offset y formato. **Si están comprimidos, parar y decidir con el usuario.** Si no, dibujar el español en `graficos/*.txt` y escribirlo al compilar (mismo número de tiles; centrado dentro del espacio original).
7. **Glosario y lotes**: términos de menú (`Str.` → `Fue.`, `HP`, `Kero`…) en el glosario. Generar y traducir `lotes/02.json` (menús + lista de `Chara. Select`) y `lotes/03.json` (prólogo). Aplicar con `aplicar_lote.py` sin errores.
8. **Pruebas** `unittest`: codificación `original` reversible, regiones nuevas, compilación con `original`, escritura de gráficos (solo cambian sus tiles), `--sin-acentos` sigue funcionando.
9. Compilar, probar en RetroArch (arranque completo hasta el primer diálogo, y todos los menús) y actualizar `CLAUDE.md`.

## Criterios de aceptación

- [x] `tabla.py` tiene el modo `original`; `codificar(decodificar(b)) == b` en todo el banco `0x33`.
- [x] `texto.json` incluye las regiones `menus` y `original`; `verificar` pasa y los 53 `es` previos se conservan.
- [x] Intro y título: offset y formato documentados en `CLAUDE.md` (o, si están comprimidos, el hallazgo documentado y la decisión del usuario registrada en esta spec).
- [x] En RetroArch, la intro sobre nubes, `PUSH ANY BUTTON` y `START/CONTINUE/ORIGINAL` se ven en español (o la decisión alternativa registrada).
- [x] El prólogo se ve en español, conservando el crédito a TowerReversed.
- [x] `Chara. Select` y todos los menús de la tabla `0x34` se ven en español con acentos, sin desbordar sus ventanas.
- [x] `lotes/02.json` y `lotes/03.json` aplicados sin errores; avisos revisados.
- [x] `--sin-acentos` sigue generando una ROM válida.
- [x] Arranque completo en RetroArch (intro → título → prólogo → selección de personaje → primer diálogo) sin texto corrupto ni cuelgues.
- [x] `python -m unittest discover herramientas` pasa.

## Decisiones

- **Sí (usuario, 2026-11-30):** toda la tabla de menús `0x34B940`-`0x34C0E7`, no solo `Chara. Select`.
- **Sí (usuario, 2026-11-30):** intro y título se localizan y se redibujan en esta spec si están sin comprimir.
- **Sí (usuario, 2026-11-30):** banco `0x33`: codificación y región completas en `extraer.py`, pero solo se traduce el prólogo.
- **Sí:** el crédito `Translation by TowerReversed` se conserva (con traducción al español añadida si cabe, p. ej. `Trad. inglesa: TowerReversed`).
- **Sí:** gráficos dibujados en texto plano (`#`/`.`) en el repo, como los acentos.
- **Sí (usuario, 2026-11-30, paso 2):** el prólogo que se ve en pantalla **no** está en el banco `0x33`: es un mapa de tiles sin comprimir en `0x28D368` (28 columnas, palabras de 16 bits: byte bajo = tile con índices de menú, `00` vacío; byte alto `0x28`). El banco `0x33` es el guion del juego de Game Boy (modo `ORIGINAL`), con otra versión del prólogo en `0x338C88`. Se añade la región `prologo` (tipo `mapa`, una entrada por fila, relleno con tile `00`) y el lote 03 sale de ella. El banco `0x33` se extrae como estaba previsto, pero no se traduce nada de él (su prólogo va con el resto del modo `ORIGINAL` en una spec futura).
- **Sí (usuario, 2026-11-30, paso 3):** la región `menus` no clasifica `dudoso` (`"sin_dudoso": True`): la tabla no tiene bytecode y 73 de sus 175 cadenas (`Str.`, `Eq.`, `Inn`…) caerían en `dudoso` por cortas o por ligaduras. Todas son tipo `menu` y se traducen.
- **Sí (usuario, 2026-11-30, paso 6):** la intro son **7** frases gráficas sin comprimir (`0x27CE20`-`0x27FA50`: tiles 4bpp de 1 color + mapa de 2 filas en celdas de 16×16) y se redibujan las 7 en `graficos/introN.txt` con este texto: «La torre que se alza en el centro» / «del mundo, dicen, lleva al paraíso.» / «Soñando con un paraíso lejano,» / «muchos han intentado» / «descubrir el secreto de la torre,» / «pero nadie sabe qué fue de ellos.» / «Y ahora, hay alguien más…».
- **Sí (usuario, 2026-11-30, paso 6):** el título **no** es gráfico: son 6 tiras de mapa de 26 palabras sin comprimir en `0x2F7F08`-`0x2F8040` (`START`, `CONTINUE`, `ORIGINAL`, ©, `LICENSED…`, `PUSH ANY BUTTON`) con un juego de 39 glifos de 1 tile en `0x2F7A28`. Se añade la región `titulo` (modo `titulo` con su tabla de glifos) y se traduce en el lote 02; los glifos que falten se dibujan en los tiles kana libres del juego (`00`-`04`, `06`-`0A`, `0C`, `0D`).
- **Sí (usuario, 2026-11-30, paso 7):** razas de `Chara. Select`: `Human M` → `Humano`, `Human F` → `Humana`, `ESPer M` → `ESPer H`, `ESPer F` → `ESPer M` (H = hombre, M = mujer; `ESPer` queda como nombre de la raza).
- **No:** logo, marca `SPIRIT WORLD TOWER WARRIOR` ni aviso legal de Square/Bandai.

## Riesgos

| Riesgo | Mitigación |
|---|---|
| Intro o título comprimidos | Documentar el formato; parar y decidir con el usuario (descompresor/recompresor en spec aparte, o dejarlos en inglés). |
| El español no cabe en los tiles del gráfico (`PUSH ANY BUTTON` → `PULSA UN BOTÓN`) | Mismo número de tiles; abreviar o redistribuir dentro del espacio. Cambiar el tilemap solo si es necesario y está localizado. |
| Campos de menú de ancho fijo (`Use crystals              `) | El `es` no supera el `en`; relleno con espacio `D9`. Revisar en RetroArch que no desborde la ventana. |
| La tabla `0x34` mezcla cadenas con datos (inicio en `0x34B900`, tabla de tiles desde `0x34C0E7`) | Límites confirmados por censo; las cadenas sin letras o `dudoso` no se traducen. |
| El banco `0x33` no es el modo `ORIGINAL` sino otra cosa | Confirmar con un state del modo `ORIGINAL` antes de traducir nada más que el prólogo. |
| Fuente del prólogo sin tiles libres para acentos | Transliterar solo el prólogo (decisión del usuario en el paso 5). |
