# SPEC 09 — Mensajes de cofres e inventario lleno y pantalla de comer carne (v1.2)

> **Status:** Implementado
> **Depends on:** SPEC 07, SPEC 08
> **Date:** 2026-12-05
> **Objective:** Extraer y traducir los textos que v1.2 escribió dentro del código (mensajes de cofre `… acquired.`, `Item list full!` y `Discard which?`, y la pantalla de comer carne en `0x381A30`) y que hoy salen en inglés porque no están en `REGIONES`.

## Por qué existe

- Prueba en RetroArch (usuario, 2026-12-05, mundo 2, Undersea Castle): al abrir los cofres, el nombre del objeto sale en español, pero el sufijo ` acquired.` sale en inglés. Con el inventario lleno sale `Item list full!` en inglés.
- Esos textos no están en `texto.json`: v1.2 los escribió dentro del código del banco `0x35` (`0x358000`-`0x35C000`, fuera de `REGIONES`) o en un hueco de `FF` justo antes de `dialogos-2`.
- Además, `Don't` de la pantalla de comer carne usa el tile `B8`, que en la base era un apóstrofo y que la SPEC 05 ocupó con la `é`. Hoy se ve `Doné` (el mismo caso que el lote 06).

## Hallazgos previos (búsqueda en la ROM base)

Barrido de las 922 zonas que cambia `tsaga12.ips` respecto de la JP, fuera de `REGIONES`, en codificación de menú y de diálogo: los únicos textos ingleses que quedan son los de esta tabla. El resto son gráficos (intro, prólogo, fuentes) o tablas.

| `off` | `en` (menú, `FF`-terminado) | Uso | Punteros |
|---|---|---|---|
| `0x358260` | ` acqu{ir}ed` | **Sin uso.** En la JP, `mov si, 0x8260` estaba en `0x35822D`; v1.2 lo cambió a `0x35C090` | ninguno |
| `0x358269` | `Item {li}{st} fu{ll}!` | Inventario lleno al abrir un cofre | `mov si, 0x8269` en `0x357F0C` y `0x3581CD` (código JP, sin cambios) |
| `0x358276` | `D{is}card?` | **Sin uso.** En la JP, `mov si, 0x8276` estaba en `0x357F1B`; v1.2 lo cambió a `0x35C080` | ninguno (`76 82` no aparece en los bancos `0x34`-`0x39`) |
| `0x35C080` | `D{is}card wh{ic}h?` | Elegir qué objeto tirar con el inventario lleno | `0x357F1C` |
| `0x35C090` | ` acquired.` | Sufijo tras el nombre del objeto del cofre | `0x35822D` |
| `0x381A30`-`0x381A59` | `HP`, `Str.`, `Ag{il}.`, `Def.`, `Mana`, `Eat`, `Don{B8}`, `Ch.:`, `Now:` | Pantalla de comer carne | uno por cadena (`0x1A33` en `0x364383`…) |

- Las tres cadenas de `0x358260`-`0x35827D` están pegadas al código (`… 00 C3` antes, `36 A0 27 C8` después): no hay relleno. `0x358269` acaba en `0x358275` (12 tiles). La copia muerta de `Discard?` ocupa `0x358276`-`0x35827D`, así que `Item list full!` puede crecer hasta `0x35827C` + `FF` en `0x35827D` (**20 tiles**) sin tocar punteros.
- `0x35C080` y `0x35C090` están en ranuras de 16 B rellenas con `FF` (`FF` hasta `0x35C0FF`; `dialogos-2` empieza en `0x35C100`).
- El sufijo del cofre: el código (`0x358210`-`0x35823A`) copia a un búfer de RAM (`0xD6FE`) el nombre del objeto de la tabla `0x394BE0` hasta el primer `D9` o `FF`, le añade la cadena de `0x35C090` hasta el `FF` y lo muestra en la caja de diálogo. El nombre ya sale traducido (lote 08); solo falta el sufijo. El largo máximo del búfer no se conoce.
- Las cadenas de la carne son ranuras fijas de la JP (de 2 a 4 tiles), cada una con su puntero: capacidad = largo del `en`.

## Alcance

**Dentro:**

- Tres regiones nuevas en `REGIONES` (`extraer.py`), tipo `menu`, `FF`-terminadas, `sin_dudoso`:
  - `cofre-lleno` (`0x358269`-`0x358276`): solo `Item list full!`, con capacidad ampliada hasta `0x35827D` (clave nueva `hasta`, abajo).
  - `cofre-v12` (`0x35C080`-`0x35C0A0`, `ranura`): `Discard which?` (15 tiles) y ` acquired.` (15 tiles).
  - `carne` (`0x381A30`-`0x381A5A`): las 9 cadenas de la pantalla de comer carne, con la capacidad del `en`.
- Clave opcional `hasta` en una región: `capacidad` llega hasta ese offset (exclusivo), menos 1 para el `FF`. La usan `compilar.py` y `aplicar_lote.py` a través de `capacidad()`, como la `ranura` de la SPEC 07.
- **Lote 11** con las 12 entradas nuevas y términos nuevos en el glosario.
- Pruebas `unittest`, prueba en RetroArch y documentación (`CLAUDE.md`).

**Fuera de alcance:**

- Las copias muertas ` acquired` (`0x358260`) y `Discard?` (`0x358276`): no se extraen. `Discard?` queda pisada en parte por el `es` de `Item list full!`.
- Reubicar texto o cambiar punteros.
- Cambiar el orden nombre + sufijo (exigiría tocar el código).
- Los mensajes de cofre y de inventario del modo `ORIGINAL` (`0x32EF1C` `Nothing there!`, `0x32EF36` `Item storage{BR}is full!`, banco `0x32`): el modo `ORIGINAL` no se traduce, salvo su combate.
- Otros textos de v1.2 dentro del código: el barrido no encontró más.

## Modelo de datos

```python
# herramientas/extraer.py — REGIONES, nuevas
{"nombre": "cofre-lleno", "tipo": "menu", "modo": "menu",
 "inicio": 0x358269, "fin": 0x358276, "sin_dudoso": True,
 "hasta": 0x35827E},        # usa la copia muerta de Discard?: 20 tiles + FF
{"nombre": "cofre-v12", "tipo": "menu", "modo": "menu",
 "inicio": 0x35C080, "fin": 0x35C0A0, "sin_dudoso": True, "ranura": True},
{"nombre": "carne", "tipo": "menu", "modo": "menu",
 "inicio": 0x381A30, "fin": 0x381A5A, "sin_dudoso": True},

# capacidad(entrada) con "hasta": hasta - off - 1
# escritura: es + relleno D9 hasta el largo del en + FF; lo que pase del en pisa bytes muertos
```

- `texto.json` sigue en `{off, tipo, en, es}`: suma 12 entradas `menu` (1 + 2 + 9).
- `lotes/11.json` (`{off: es}`) y entradas nuevas en `lotes/glosario_es.json`.

Traducciones propuestas (se fijan en el paso 3; las de la carne se ajustan en el paso 4, después de verlas en pantalla):

| `off` | `en` | `es` | Tiles / capacidad |
|---|---|---|---|
| `0x358269` | `Item list full!` | `¡Inventario lleno!` | 18 / 20 |
| `0x35C080` | `Discard which?` | `¿Cuál desechas?` | 15 / 15 |
| `0x35C090` | ` acquired.` | ` a la bolsa.` | 12 / 15 |
| `0x381A30`… | `HP`, `Str.`, `Ag{il}.`, `Def.`, `Mana` | `HP`, `Fue.`, `Agi.`, `Def.`, `Maná` | como los menús |
| | `Eat`, `Don{B8}` | `Sí`, `No` | 3 y 4 |
| | `Ch.:`, `Now:` | `Nvo:`, `Act:` (monstruo nuevo / actual) | 4 |

## Plan de implementación

1. **Clave `hasta` en `capacidad`**: `extraer.capacidad()` la usa si la región la tiene, y la escritura de `compilar.py` (`tramo_a_escribir`) admite un `es` más largo que el `en` hasta ese límite. Pruebas de capacidad y escritura con una región sintética. Las regiones existentes no cambian (pruebas actuales en verde).
2. **Regiones nuevas y re-extracción**: `cofre-lleno`, `cofre-v12` y `carne` en `REGIONES`. `python herramientas/extraer.py`: `verificar` pasa, salen las 12 entradas, 0 huérfanos y ningún `es` previo cambia. Añadir las regiones a `censo_tiles.py` si cuenta regiones a mano. Pruebas con la ROM real (se saltan sin `original/`).
3. **Glosario y lote 11**: `pendientes.py --tipo menu --desde 0x358269 --hasta 0x358276`, lo mismo para `0x35C080`-`0x35C0A0` y `0x381A30`-`0x381A5A`, unidos en `lotes/11.json`. Traducir según la tabla. `aplicar_lote.py lotes/11.json` sin errores y con los avisos revisados (el de `ocupa N tiles, el inglés M` es esperado en `0x358269`). Glosario: `acquired` → `a la bolsa`, `Discard` → `Desechar`, `Item list full` → `Inventario lleno`, `Eat` → `Sí`.
4. **Compilar y probar en RetroArch** (Beetle Cygne):
   - abrir un cofre con sitio libre: `<objeto> a la bolsa.`;
   - abrir un cofre con el inventario lleno: `¡Inventario lleno!` y luego `¿Cuál desechas?`;
   - comer carne: la pantalla muestra `Sí`/`No` (sin `Doné`) y las estadísticas en español.

   Fijar `Ch.:`/`Now:` según lo que muestre la pantalla y corregir lo que se corte o desborde la caja.
5. **Documentación**: `CLAUDE.md` (tabla de direcciones, `REGIONES`, clave `hasta`, lote 11, conteos) y las decisiones finales en esta spec.

## Criterios de aceptación

- [x] `capacidad()` respeta `hasta` (`0x358269` → 20), y las pruebas de la clave pasan.
- [x] `python herramientas/extraer.py` pasa `verificar`, añade exactamente 12 entradas `menu` en `cofre-lleno`, `cofre-v12` y `carne`, con 0 huérfanos y sin cambiar ningún `es` previo.
- [x] `lotes/11.json` se aplica sin errores; las 12 entradas tienen `es`, o un motivo anotado en esta spec.
- [x] La ROM compilada tiene `FF` en `0x35827B` (fin de `¡Inventario lleno!`), los bytes de `0x358260`-`0x358268` y `0x35827E` en adelante iguales a la base, y los punteros `0x357F0C`, `0x357F1C`, `0x3581CD` y `0x35822D` sin cambios.
- [x] En RetroArch: el cofre muestra `<objeto> a la bolsa.`; con el inventario lleno, `¡Inventario lleno!` y `¿Cuál desechas?`; la pantalla de comer carne, sin texto en inglés ni `Doné`.
- [x] `--sin-acentos` sigue generando una ROM válida.
- [x] `python -m unittest discover herramientas` pasa.
- [x] `CLAUDE.md` documenta las 3 regiones, la clave `hasta` y el lote 11.

## Decisiones

- **Sí (usuario, 2026-12-05):** el sufijo del cofre es ` a la bolsa.`, porque no tiene género (`Poción a la bolsa.`). Descartados: ` obtenido.` (falla con los nombres femeninos) y ` al inventario.` (más largo y ajustado a la línea).
- **Sí (usuario, 2026-12-05):** `Item list full!` → `¡Inventario lleno!`, igual que en los menús (`0x34BF63`), ocupando la copia muerta de `Discard?`. Descartados: abreviar a 12 tiles (`¡Inv. lleno!`) y reubicar el texto cambiando los punteros.
- **Sí (usuario, 2026-12-05):** la pantalla de comer carne entra en esta spec: es otro texto de v1.2 fuera de `texto.json`, y así se arregla `Doné`.
- **Sí:** el nombre del objeto del cofre no se toca: ya sale traducido de la tabla de objetos (lote 08).
- **Sí:** las copias muertas (`0x358260`, `0x358276`) no se extraen, porque no tienen punteros.
- **Sí:** la ampliación de capacidad es una clave explícita `hasta` por región y no una regla general, para no dar por libre espacio que no lo es.
- **No:** reubicar texto ni cambiar punteros.
- **Sí:** `crece(region)` en `extraer.py` agrupa `ranura` y `hasta`; `compilar` (escritura y verificación) y `aplicar_lote` (aviso de tiles) lo usan en lugar de `region.get("ranura")`. Con `hasta`, `capacidad` nunca baja del largo del `en`.
- **Sí:** `HP` y `Def.` se dejan iguales al inglés (no-op al compilar); `Str.` → `Fue.`, `Ag{il}.` → `Agi.` (como `combate-v12`), `Mana` → `Maná` (como `menus`).
- **Sí (usuario, 2026-12-05):** `Now:`/`Ch.:` son el monstruo actual y el nuevo → `Act:`/`Nvo:`.
- Verificación en RetroArch (usuario, 2026-12-05): cofre (`<objeto> a la bolsa.`), inventario lleno (`¡Inventario lleno!`, `¿Cuál desechas?`) y pantalla de carne se ven bien. `Act:`/`Nvo:` se añadieron después de esa prueba.

## Riesgos

| Riesgo | Mitigación |
|---|---|
| `Discard?` (`0x358276`) sí se usa por una vía que no es `mov si` (otra tabla o un puntero calculado) | Se buscaron `76 82` y `BE 76 82` en los bancos `0x34`-`0x39`, sin resultados. En RetroArch se recorre el flujo de inventario lleno; si aparece texto roto donde iba `Discard?`, se abrevia a 12 tiles (`¡Inv. lleno!`). |
| El búfer de RAM (`0xD6FE`) es más corto que nombre + sufijo | ` a la bolsa.` mide 12, solo 2 más que el inglés; nombre (≤ 7) + sufijo = 19 tiles, dentro de la línea de 24. Se prueba con un nombre de 7 tiles. |
| `¿Cuál desechas?` (15) llena su ranura al tile o desborda la ventana | Prueba en RetroArch; alternativa `¿Cuál tiras?` (12). |
| `Ch.:`/`Now:` se traducen sin entender la pantalla | Se fijan en el paso 4, después de verlas en el emulador. |
