# SPEC 04 — Acotar regiones y limpiar `dudoso`

> **Status:** Aprobado
> **Depends on:** SPEC 01, SPEC 02, SPEC 03
> **Date:** 2026-11-30
> **Objective:** Que `texto.json` contenga solo texto real (objetos, descripciones, monstruos y diálogos) con su tipo correcto, para que `pendientes.py` entregue lotes traducibles y los `dudoso` dejen de ser ruido.

## Por qué existe

Hoy `texto.json` tiene 23 758 entradas: 22 799 `dudoso`, 434 `menu`, 273 `dialogo` y 252 `objeto`. Casi todo el `dudoso` sale de escanear bancos de código V30 como si fueran diálogo. Además:

- **Descripciones y monstruos** son tablas de registros fijos, igual que los objetos, pero se extraen como cadenas sueltas. Los nombres con ligaduras (`Sab{5E}T{6B}er`) caen en `dudoso`.
- **El texto de diálogo real** está en dos bloques del banco `0x35`. Fuera de ellos, lo que sale como `dialogo` es código que parece texto (`{17}{07}{1F}t{C3}cfde{1E}c{B8}`).
- **Las cadenas de diálogo** arrastran bytecode de eventos antes y después del texto (`{01}{09}{15}{0C}a sword{BR}{01}{09}{E0}`). Para SPEC 03, el hex `≥ 0x20` es una etiqueta libre, así que un traductor podría borrar sin querer parte de ese bytecode.

## Censo previo (base JP+v1.2, `texto.json` actual)

| Zona | Contenido observado | Decisión |
| --- | --- | --- |
| `0x340000`-`0x354000` | código (≈4 900 `dudoso`, ~16 `dialogo` falsos) | fuera |
| `0x354000`-`0x358000` | diálogo real (115 `dialogo`, desde ~`0x354436` hasta ~`0x357D09`) | dentro |
| `0x358000`-`0x35C000` | código (≈1 600 `dudoso`) | fuera |
| `0x35C000`-`0x360000` | diálogo real (107 `dialogo`, desde `0x35C133` hasta `0x35FE18`) | dentro |
| `0x360000`-`0x394000` | código (≈14 000 `dudoso`, ~30 `dialogo` falsos) | fuera |
| `0x394000`-`0x394BE0` | tablas binarias (6 entradas, ninguna texto) | fuera |
| `0x394BE0`-`0x3953E0` | objetos: 256 registros × 8 B | sin cambios |
| `0x3953E0`-`0x396E74` | descripciones: 252 registros × 27 B (26 tiles + `FF`), `Recover HP` primero | registro fijo |
| `0x396E74`-`0x396FF2` | tablas (`FFLMFFFF…`) | fuera |
| `0x396FF2`-`0x3976E8` | monstruos: 198 registros × 9 B (8 tiles + `FF`), `BeeWoman` primero, `God` último | registro fijo |
| `0x3976E8`-`0x398000` | tablas (`J0J1J2…`, `0IN68G9H1CF`) | fuera |
| `0x398000`-`0x3A0000` | 0 entradas | fuera |

Los límites exactos de los dos bloques de diálogo se fijan con el censo del paso 1. Los de esta tabla son orientativos.

**Límites fijados (paso 1, `python herramientas/censo.py`):**

| Región | Rango | Motivo |
| --- | --- | --- |
| `dialogos-1` | `0x354AAD`-`0x357B61` | Empieza en `{NOMBRE:02}: Dead.` (lo anterior es código V30: `0x354436`, `0x354468`… son tablas de punteros con letras sueltas). Termina tras la última cadena de bytecode de eventos (`0x357B5D`); desde `0x357B61` son tablas binarias (`0x357D09` era un `dialogo` falso). |
| `dialogos-2` | `0x35C133`-`0x360000` | Empieza en `This tower reaches to…`; antes hay código (`0x35C002`-`0x35C06B`). Llega al final del banco: `0x35FF9B` (`acquired.`) y `0x35FFB5` (`Unlocked.`) son texto real. |

- Proporción de letras: código ≈ 5-20 %, texto ≈ 45-75 % (bloques de 256 B).
- `0x358000`-`0x35C000`: las 4 cadenas `dialogo` (`0x358027`, `0x35B218`, `0x35B3DA`, `0x35B410`) son código/tablas.
- Fuera de los dos bloques, solo `0x34B000` supera el 25 % de letras (29 %): tablas de código, sin texto.

Los menús del juego (`Item`, `Equip`…) **no** están en `0x394000`-`0x398000`. Localizarlos queda fuera de esta spec.

## Alcance

**Dentro:**

- `herramientas/censo.py`: informe reproducible de entradas por bloque de 4 KB y por tipo, para justificar los rangos.
- `REGIONES` acotadas: objetos, descripciones, monstruos y los dos bloques de diálogo.
- Extracción por registros fijos generalizada (objetos, descripciones, monstruos), con tipos nuevos `descripcion` y `monstruo`.
- Recorte del bytecode de borde en el diálogo: la entrada empieza en el primer glifo y termina en el último glifo o control de texto conocido.
- Migración de los `es` existentes cuyo `off` se mueve por el recorte.
- `pendientes.py` acepta los tipos nuevos. Pruebas y documentación.

**Fuera de alcance (specs futuras):**

- Localizar los menús del juego, la pantalla de título y la intro.
- Separar bytecode **interno** de una cadena de diálogo (entre dos trozos de texto).
- Punteros, fuente y acentos, parches.

## Modelo de datos

```python
# herramientas/extraer.py
REGIONES = [
    {"nombre": "objetos",       "tipo": "objeto",      "modo": "menu",
     "inicio": 0x394BE0, "fin": 0x3953E0, "registro": 8},
    {"nombre": "descripciones", "tipo": "descripcion", "modo": "menu",
     "inicio": 0x3953E0, "fin": 0x396E74, "registro": 27},
    {"nombre": "monstruos",     "tipo": "monstruo",    "modo": "menu",
     "inicio": 0x396FF2, "fin": 0x3976E8, "registro": 9},
    {"nombre": "dialogos-1",    "tipo": "dialogo",     "modo": "dialogo",
     "inicio": 0x354AAD, "fin": 0x357B61},     # límites del censo (paso 1)
    {"nombre": "dialogos-2",    "tipo": "dialogo",     "modo": "dialogo",
     "inicio": 0x35C133, "fin": 0x360000},
]

def extraer_registros(base: bytes, region: dict) -> list[dict]   # objetos, descripciones, monstruos
def recortar_dialogo(datos: bytes) -> tuple[int, int]             # (inicio, fin) del texto dentro de la cadena
```

- Registros fijos: `en` sin el relleno final `D9`. Al codificar se rellena a `registro - 1` tiles. Un registro vacío (solo espacios) no se extrae.
- Recorte del diálogo:
  - **Bytes de texto:** glifos mapeados, espacio, `{BR}`, `{ESPERA}` y `{NOMBRE:xx}`.
  - **Bytes de borde:** todo lo demás al principio o al final de la cadena (hex, `{FF}`, otros controles). Se recortan y no forman parte de la entrada.
  - **Sin texto:** si no queda ningún glifo, la cadena no se extrae.
  - **Tipo:** `es_dudoso` se aplica al texto ya recortado.
- Migración: si una entrada con `es` pasa de `off` a `off + k` por el recorte y su `es` empieza con exactamente los `k` bytes recortados (en etiquetas), se mueve el `es` sin ese prefijo. Si no, va a `texto_huerfanos.json` como hasta ahora.

## Plan de implementación

1. Crear `herramientas/censo.py`: tabla por bloque de 4 KB (y por 256 B dentro de `0x354000`-`0x360000`) con el conteo por tipo y la proporción de letras. Con él se fijan los límites de los dos bloques de diálogo, que se anotan en la spec y en `CLAUDE.md`.
2. Generalizar `extraer_objetos` → `extraer_registros(base, region)` y `bytes_de_entrada` para cualquier región con `registro`. Sin cambiar el resultado de `objetos`.
3. Añadir las regiones `descripciones` y `monstruos`. Verificar que cada registro termina en `FF`; si no, error con el `off`.
4. Implementar `recortar_dialogo` y usarlo en la extracción de diálogo.
5. Sustituir `menus-a`, `menus-b`, `dialogos-a` y `dialogos-b` por las regiones acotadas.
6. Migración de `es` en `fusionar` para entradas recortadas. Las demás conservan el comportamiento de huérfanos.
7. `pendientes.py`: `TIPOS` con `descripcion` y `monstruo` (y sin `menu` si queda vacío).
8. Pruebas `unittest`: registros de 27 y 9 B, registro sin `FF`, recorte (prefijo, sufijo, sin texto, controles conocidos conservados), migración con y sin prefijo coincidente, `codificar(en)` reproduce los bytes de cada `off`.
9. Re-extraer `texto.json`, comprobar los criterios y actualizar `CLAUDE.md` (regiones, tipos, conteos, flujo de `pendientes.py`).

## Criterios de aceptación

- [ ] `python herramientas/censo.py` imprime el informe sin dependencias externas.
- [ ] `python herramientas/extraer.py` produce entradas solo dentro de las regiones nuevas.
- [ ] `texto.json` tiene 198 `monstruo` (`0x396FF2` `BeeWoman` … `God`) y una `descripcion` por registro no vacío (`0x3953E0` `Recover HP` primero).
- [ ] Los 252 `objeto` no cambian (`off`, `en`).
- [ ] Ninguna entrada `dialogo` empieza ni termina con bytes de borde (hex, `{FF}` o controles distintos de `{BR}`, `{ESPERA}` y `{NOMBRE:xx}`).
- [ ] `dudoso` baja de 22 799 a menos de 1 000.
- [ ] Los `es` actuales (`0x394BE0`, `0x354BA8`, `0x35C15E`) se conservan. El de `0x35C15E` migra a su nuevo `off` sin el prefijo `{FF}…`.
- [ ] `python herramientas/compilar.py --sin-acentos` genera un `rom_mod.wsc` idéntico byte a byte al de antes de la spec con los mismos `es`.
- [ ] `pendientes.py --tipo monstruo` lista solo monstruos sin `es`.
- [ ] `python -m unittest discover herramientas` pasa.

## Decisiones

- **Sí:** acotar por censo y no por intuición. El informe queda en el repo para repetirlo.
- **Sí:** descripciones y monstruos como registros fijos. Su espacio es exacto (26 y 8 tiles) y deja de depender de la heurística `dudoso`.
- **Sí:** recortar el bytecode de borde del diálogo. Lo que no está en la entrada no se puede romper desde un lote.
- **No:** separar bytecode interno de las cadenas. Requiere entender el intérprete de eventos (spec futura).
- **Sí:** migrar `es` solo cuando el prefijo recortado coincide exactamente. En cualquier otro caso, huérfano, sin adivinar.
- **No:** buscar los menús del juego en esta spec. Probablemente estén en código o en otra codificación.

## Riesgos

| Riesgo | Mitigación |
| --- | --- |
| Texto real fuera de los dos bloques de diálogo (p. ej. mensajes de batalla) | `censo.py` lista los bloques con proporción alta de letras fuera de las regiones; se revisan antes de cerrar el paso 1. |
| El recorte deja fuera un control que sí es texto (p. ej. `{13 15}` al inicio) | Solo se conservan los controles conocidos; los recortados quedan intactos en la ROM. Revisar en RetroArch los diálogos de la prueba. |
| `{FF}` al inicio de `0x35C15E` es parte del mensaje y no relleno | El recorte no cambia los bytes de la ROM. Si el `es` migrado se ve mal en RetroArch, se revierte la regla para `{FF}`. |
| Monstruos/descripciones con otro tamaño de registro al final de la tabla | Verificación de `FF` por registro en el paso 3; error con `off` si falla. |

## Lo que **no** entra en esta spec

- Menús del juego, título e intro.
- Bytecode interno de las cadenas e intérprete de eventos.
- Punteros, fuente, acentos y parches.

Cada uno, si llega, va en su propia spec.
