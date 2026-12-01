# SPEC 07 — Menús de v1.2, galería y restos de la tabla de menús

> **Status:** Implementado
> **Depends on:** SPEC 06
> **Date:** 2026-11-30
> **Objective:** Traducir la segunda tabla de menús que añadió v1.2 (`0x34D000`: menú Start, `Config`, cabecera de `Gallery`, posada, castillo, tienda y gremio), las familias de monstruos de `Gallery`, las cadenas que quedaron sin traducir en la tabla de menús `0x34B940` y el diálogo de los corazones que quedó fuera de `dialogos-2`.

## Por qué existe

- Prueba en RetroArch (2026-11-30): con la SPEC 06 aplicada, el menú Start (`Item`, `Ability`, `Equip`, `Order`, `Gallery`, `Config`, `Save`, `Time`), la pantalla `Config` (`Dash setup`… `Initialize`, título `Config`) y `Gallery` (`Ability  History`, `Ins.Man`, `Fish`, `Plant`…) siguen en inglés.
- Esas cadenas no están en `REGIONES`, salvo las familias de monstruos y `Config`, que la SPEC 06 dejó sin traducir a propósito.
- Al empezar a jugar, un personaje del primer pueblo dice `If you lose all your hearts, you can't be revived.` en inglés: la cadena está justo antes del inicio de `dialogos-2` y no se extrajo.

## Hallazgos previos (búsqueda en la ROM base)

- **Segunda tabla de menús** en `0x34D000`-`0x34D420` (banco `0x34`), codificación **menú**, cadenas `FF`-terminadas en **ranuras fijas** de 16 B (`0x34D000`-`0x34D10F`) y 32 B (`0x34D110`-`0x34D41F`; ahí también hay ranuras de 16 B, `0x34D130`-`0x34D150` y `0x34D1E0`-`0x34D1F0`, y una de 64 B, `0x34D340`), rellenas con `FF` hasta la ranura siguiente. Después, `FF` hasta el final de la zona. Solo existe en la base v1.2 (la añadió TowerReversed).
- Contenido (43 cadenas; la primera versión de la spec decía 34, corregido en la implementación): `Item`, `Ab{il}{it}y`, `Equip`, `Order`, `G{al}{le}ry`, `Conf{ig}`, `Save`, `      K{er}o`, `Time00:00`, `Load`, `Dash setup`, `Auto-target`, `Monster preview`, `Message speed`, `Y button setup`, `Initialize`, `Ab{il}{it}y  H{is}tory`, `Welcome to the inn!`, `Only 1K{er}o{2C}1HP!`, `Stay`, `Sw{it}ch`, `Welcome to the chateau` / `of revival! Ju{st} 100K{er}o!`, `Who shall we revive?`, `How can I help you?`, `Tools`, `Armo{ry}`, mensajes de tienda (`You can't afford that!`, `Equip to someone?`… `Please come again!`) y del gremio (`Recruit to wh{ic}h po{si}tion?`, `Don't replace yourself!`).
- **Punteros a ranura confirmados**: tabla de 16 bits en `0x3476B5` (`D000 D010 … D070`, menú Start) y código `mov si, 0xD0A0`… `0xD0F0` en `0x347327`-`0x34736D` (pantalla `Config`, posición fija por cadena). El juego lee cada cadena desde el inicio de su ranura hasta el `FF`: puede crecer dentro de la ranura sin desfasar nada.
- Barrido de toda la ROM en codificación menú (palabras `[A-Z][a-z]{3,}` fuera de `REGIONES`): `0x34D000` es la única tabla de texto sin extraer.
- **Diálogo fuera de región**: `If you lose all your{BR}hearts, you can't be{BR}revived.` en `0x35C100`-`0x35C131` (`00` en `0x35C132`), precedido de `FF` de relleno desde `0x35C06B`. El censo de la SPEC 04 puso el inicio de `dialogos-2` en `0x35C133`, un byte después de su terminador. Revisados los bordes de las dos regiones de diálogo (`0x354800`-`0x354AAD`, `0x357B61`-`0x357E80`, `0x35BE00`-`0x35C133`): no hay más texto fuera. La versión del modo `ORIGINAL` (`0x336A8B`, `Without hearts,…`) es otra cadena y no entra.
- Varias cadenas están duplicadas entre las dos tablas (`Welcome!`/`Welcome to the inn!`, `You need more money!`/`You can't afford that!`). No se sabe cuál muestra el juego en cada pantalla: se traducen ambas con el mismo término.

## Alcance

**Dentro:**

- Región nueva `menus-v12` (`0x34D000`-`0x34D420`, tipo `menu`, `FF`-terminada, `sin_dudoso`) en `extraer.py`, con **capacidad por ranura**: el `es` puede ocupar hasta el byte anterior al inicio de la cadena siguiente (o al fin de la región), dejando sitio para el `FF`.
- Mover el inicio de `dialogos-2` de `0x35C133` a `0x35C100` para extraer el diálogo de los corazones (tipo `dialogo`) y traducirlo en el lote 04.
- `compilar.py` y `aplicar_lote.py` respetan esa capacidad (error si no cabe) y avisan si el `es` ocupa más tiles que el `en` (riesgo de salirse de la ventana).
- **Lote 04**: toda la tabla `menus-v12`, las 24 familias de monstruos de `Gallery` (`0x34BD4A`-`0x34BE0A`) y los restos legibles de la tabla `menus` (`Conf{ig}`, `Eq.`, `Def.`, `Ag{il}.`, `Inn`, `Chateau `, `Gen`/`{49} history`, `S{te}{re}o{2C}  Mono`, `No `…). Lo que no quepa o sea una ligadura dudosa se deja sin traducir y se anota el motivo en esta spec.
- Diálogo de Genbu (`0x35FCC0`, `A monster called Genbu{BR}has hidden the key…`), visto al inicio del juego en RetroArch (añadido por el usuario, 2026-11-30); va en el lote 04.
- Glosario: `Config` → `Opciones`, términos de menú nuevos y familias de monstruos.
- Pruebas y documentación (`CLAUDE.md`).

**Fuera de alcance:**

- Nombres de monstruos (región `monstruos`): son nombres propios, no se traducen.
- Diálogos del resto del juego (salvo el de los corazones y el de Genbu, `0x35FCC0`) y guion del modo `ORIGINAL` (banco `0x33`).
- Reubicar cadenas o tocar punteros: si algo no cabe en su ranura, se abrevia.
- Iconos `Y4`/`Y2` y demás gráficos de las ventanas.
- Parches BPS/IPS.

## Modelo de datos

```python
# herramientas/extraer.py — REGIONES, nueva
{"nombre": "menus-v12", "tipo": "menu", "modo": "menu",
 "inicio": 0x34D000, "fin": 0x34D420, "terminador": 0xFF,
 "sin_dudoso": True, "ranura": True}

# dialogos-2: inicio 0x35C133 → 0x35C100

# capacidad de una entrada de una región con "ranura":
#   desde off hasta el siguiente byte no-FF tras su terminador (o `fin`), menos 1 (el FF)
capacidad(entrada) -> int     # en regiones sin "ranura": largo_original(entrada)
```

- Las entradas siguen siendo `{off, tipo, en, es}`; no cambia el formato de `texto.json`.
- Escritura en una región con `ranura`: `es` codificado; si es más corto que `en`, se rellena con `D9` hasta el largo de `en` (igual que hoy, para borrar texto previo en campos de ancho fijo); después, `FF`. Si es más largo que `en`, ocupa el relleno `FF` de la ranura y termina en `FF`. Los bytes de la ranura tras el terminador quedan como en la base (`FF`).
- `lotes/04.json` (`{off: es}`) y entradas nuevas en `lotes/glosario_es.json`.

## Plan de implementación

1. **Regiones**: añadir `menus-v12` a `REGIONES` con `ranura` y mover el inicio de `dialogos-2` a `0x35C100`. Re-extraer: aparecen las 43 entradas tipo `menu` y la del diálogo de los corazones (`0x35C100`, tipo `dialogo`); `verificar` pasa y los `es` existentes se conservan (sin huérfanos nuevos).
2. **Capacidad por ranura**: función `capacidad(entrada)` en `extraer.py` (única fuente del límite); `compilar.validar_entrada`/inserción y `aplicar_lote.py` la usan. Escritura según el modelo de datos. Aviso nuevo en `aplicar_lote.py`: «ocupa N tiles, el inglés M» cuando el `es` supera al `en` en una región con `ranura`.
3. **Pruebas** `unittest`: capacidad de cada ranura (16/32 B y la última), cadena más larga que el `en` dentro de la ranura (compila y re-decodifica), cadena que no cabe (error), relleno `D9` + `FF` cuando es más corta, regiones sin `ranura` sin cambios, `--sin-acentos` sigue funcionando.
4. **Glosario y lote 04**: `pendientes.py` para `menus-v12`, los restos de `menus` (familias y sobras) y el diálogo `0x35C100`; traducir (respetando los `{BR}` y el largo de línea); `aplicar_lote.py lotes/04.json` sin errores y con los avisos revisados.
5. **Compilar y probar en RetroArch**: diálogo de los corazones (personaje del primer pueblo), menú Start, `Config` (las 6 opciones, sus textos de ayuda y el título), `Gallery` (cabecera y lista de familias, con `Y4`/`Y2`), posada, castillo de revivir, tienda y gremio. Ajustar lo que se salga de su ventana.
6. **Documentación**: `CLAUDE.md` (tabla de direcciones, `REGIONES`, conteo de entradas, regla de capacidad por ranura, lote 04 hecho) y decisiones finales en esta spec.

## Criterios de aceptación

- [x] `texto.json` incluye las 43 entradas de `menus-v12`; `python herramientas/extraer.py` pasa `verificar` y conserva todos los `es` previos.
- [x] `texto.json` incluye `0x35C100` (`If you lose all your{BR}hearts…`, tipo `dialogo`) y `dialogos-2` empieza en `0x35C100`.
- [x] En RetroArch, el personaje del primer pueblo dice el diálogo de los corazones en español.
- [x] En RetroArch, el diálogo de Genbu (`0x35FCC0`) se ve en español.
- [x] `capacidad()` devuelve 15 para las ranuras de 16 B y 31 para las de 32 B (63 en la de 64 B; la última, limitada por `fin`); las regiones sin `ranura` devuelven el largo del `en`.
- [x] Un `es` más largo que el `en` pero dentro de la ranura compila y re-decodifica igual; uno que no cabe da error con su `off` y no escribe la ROM.
- [x] `lotes/04.json` aplicado sin errores; los avisos de ancho revisados en RetroArch.
- [x] En RetroArch, el menú Start se ve en español (`Opciones` en lugar de `Config`, más `Tpo.`) sin salirse de su ventana.
- [x] En RetroArch, la pantalla `Opciones` (título, 6 opciones, valores y textos de ayuda) se ve en español.
- [x] En RetroArch, `Gallery` se ve en español: cabecera (`Ability  History`) y las 24 familias de monstruos.
- [x] Posada, castillo de revivir, tienda y gremio se ven en español con las cadenas de ambas tablas.
- [x] Cada cadena de `menus` o `menus-v12` sin traducir tiene su motivo anotado en esta spec.
- [x] `--sin-acentos` sigue generando una ROM válida.
- [x] `python -m unittest discover herramientas` pasa.

## Decisiones

- **Sí (usuario, 2026-11-30):** en `menus-v12` el límite es la **ranura** (15/31 bytes + `FF`), con aviso si el español ocupa más tiles que el inglés; la comprobación final de que no se sale de la ventana se hace en RetroArch.
- **Sí (usuario, 2026-11-30):** las 24 familias de monstruos de `Gallery` se traducen (son sustantivos comunes, no nombres propios); se abrevian si no caben en 7 tiles.
- **Sí (usuario, 2026-11-30):** entran todos los restos legibles de la tabla `menus` que quepan; los que no, se documentan con el motivo.
- **Sí (usuario, 2026-11-30):** `Config` → `Opciones` en ambas tablas (en la tabla vieja, 6 bytes: abreviado o con ligaduras).
- **Sí:** la capacidad por ranura se calcula de la ROM base (hasta el siguiente byte no-`FF`), no con una lista fija de tamaños: si una ranura resulta ser de otro tamaño, el cálculo lo sigue.
- **Sí:** las cadenas duplicadas entre las dos tablas se traducen igual en ambas.
- **Sí (usuario, 2026-11-30):** el diálogo de los corazones (`0x35C100`) entra en esta spec; se corrige el inicio de `dialogos-2` en lugar de añadir una región aparte.
- **No:** reubicación ni punteros nuevos: la tabla `menus` vieja sigue con la regla de no superar el `en`.
- **Sí (implementación):** la tabla tiene 43 cadenas, no 34; las 9 de más son mensajes de tienda que el resumen agrupaba con «…». Las ranuras no son solo de 16/32 B (hay de 16 B en la zona de 32 B y una de 64 B); `capacidad()` las sigue porque se calcula de la base.
- **Sí (usuario, 2026-11-30):** `Time00:00` → `Tpo.00:00` (4 letras como `Time`, para que el juego siga pintando las cifras en su sitio), en lugar de `Tiempo`.
- **Sí:** `Config` → `Opcion{es}` (menú Start, 7 tiles) y `Opc.` (tabla vieja, 6 bytes: `Opciones` no cabe ni con ligaduras).
- **Sí:** familias de `Gallery` en 7 tiles: `H.Insec`, `Pez`, `Planta`, `Insecto`, `Cangr.`, `Tigre`, `Rinoc.`, `H.Ave`, `Víbora`, `Pulpo`, `Gusano`, `Lagarto`, `H.Lobo`, `Oni`, `Quimera`, `Ojo`, `Esquel.`, `Baba`, `Demonio`, `Lamia` (mujer serpiente), `Zombi`, `Fantas.`, `Gólem`, `Ave`, `Dragón`.
- **Sí:** `I'll give you       Kero.` → `Te lo compro       K{er}o.` (el hueco de las cifras en la misma posición); `Stereo,  Mono` → `E{st}é{re}o{2C} Mono` (`Mono` en la misma columna).
- **Sí (usuario, 2026-11-30):** entra el diálogo de Genbu (`0x35FCC0`) → `Un monstruo llamado{BR}Genbu ocultó la llave{BR}de la puerta cerrada{ESPERA}en Hero's Statue.` (`Hero's Statue` es nombre propio). Los espacios al final de las líneas mantienen el bytecode final `{11}G` en el mismo byte (88) que en el `en`. El resto de diálogos sin traducir queda para otra spec.

## Sin traducir (motivos)

| Cadena | Tabla | Motivo |
|---|---|---|
| `      K{er}o` (`0x34D070`) | `menus-v12` | `Kero` es nombre propio (moneda) |
| `Eq.`, `Def.`, `Ag{il}.`, `No `, `Gen`, `A:OK  ` | `menus` | se leen igual en español |
| `Inn` (`0x34BEAB`) | `menus` | 3 bytes: `Posada` no cabe |
| `B `, `S `, `E ` (`0x34BF1B`-`0x34BF21`) | `menus` | significado sin confirmar |
| `{ei}{hi}{le}{at}`, `{iz}{ib}{76}{la}` | `menus` | ligaduras dudosas |
| `--`, `      Kr`, `T. 00ú00`, `{D1}{CF} `, `{CA}  `, `1 2 3 4 5 6 7 8`, `1`/`2`/`3`, `1{2C}3`…, `A:`, `  OK`, `B:`, `Y4,Y2`, ` -`, `F{51}{B9}ñ:` | `menus` | marcadores, cifras, iconos o huecos donde el juego pinta números |

## Riesgos

| Riesgo | Mitigación |
|---|---|
| Algún código lee la cadena con ancho fijo y no hasta el `FF` (un `es` largo se cortaría o desbordaría) | Aviso de tiles en `aplicar_lote.py`; probar cada pantalla en RetroArch y abreviar lo que falle. |
| Una ranura no es tal y el `FF` de relleno lo lee otra cosa | Los punteros confirmados apuntan al inicio de ranura; solo se usa relleno `FF` dentro de la zona `0x34D000`-`0x34D420`, que no tiene otros datos. |
| Ventanas estrechas (menú Start: ~7 tiles) | Usar ligaduras confirmadas (`{il}`, `{ar}`…) o abreviar (`Habil.`). |
| No se sabe qué tabla usa cada pantalla de posada/tienda | Se traducen las dos; la prueba en RetroArch dice cuál se ve. |
