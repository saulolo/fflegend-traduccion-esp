# SPEC 01 — Extractor de texto a JSON

> **Status:** Implementado
> **Depends on:** —
> **Date:** 2026-11-30
> **Objective:** Extraer a `texto.json` todos los nombres y diálogos ingleses de la base JP + v1.2, con conversión de direcciones y tabla de caracteres centralizadas.

## Por qué existe

Es la base de todo el proyecto: sin un `texto.json` fiable no se puede traducir por lotes ni compilar. Fija además dos piezas que en el proyecto de FF II causaron errores si no estaban centralizadas: la conversión de direcciones y la tabla de caracteres.

## Alcance

**Dentro:**

- `herramientas/rom_base.py`: carga la JP `[!]`, verifica su CRC32, aplica `tsaga12.ips` en memoria y verifica el CRC32 del resultado.
- `herramientas/direcciones.py`: única conversión offset ↔ banco:dirección.
- `herramientas/tabla.py`: tabla de caracteres con las dos codificaciones (menú y diálogo) y los códigos de control conocidos.
- `herramientas/extraer.py`: genera `texto.json` desde la base; al re-ejecutar conserva los `es` existentes.
- Extracción de nombres de objetos (registros fijos), cadenas `FF`-terminadas de la región de menús (monstruos, descripciones, magias, menús) y diálogos `00`-terminados de los bancos de texto.
- Pruebas con `unittest` de la biblioteca estándar.

**Fuera de alcance (specs futuras):**

- Localizar punteros y el intérprete de scripts de eventos.
- Compilador / inserción en ROM, reubicación en espacio libre.
- Aplicador de lotes (`lotes/NN.json`) y glosario.
- Localizar la fuente, censo de glifos usados y dibujo de `áéíóúüñÁÉÍÓÚÑ¿¡`.
- Textos gráficos (título, logos).
- Generación de parches BPS/IPS/xdelta.
- `README.md` y `DESARROLLO.md`.

## Modelo de datos

```python
# texto.json — lista ordenada por offset
[
  {"off": "0x394C20", "tipo": "objeto",  "en": "Elixir",                 "es": ""},
  {"off": "0x394C08", "tipo": "objeto",  "en": "Cruc{6A}ix",             "es": ""},
  {"off": "0x354BA8", "tipo": "dialogo", "en": "Welcome, friends.{BR}Please go upstairs and{BR}speak with the king.", "es": ""},
  {"off": "0x355151", "tipo": "dudoso",  "en": "{11}G{e1}{1A}",          "es": ""}
]
```

- `off`: offset de archivo en hex, mayúsculas, prefijo `0x`. Es la clave única.
- `tipo`: `objeto` | `menu` | `dialogo` | `dudoso`.
- `en`: texto decodificado. `es`: vacío = sin traducir.
- Ligaduras: v1.2 usa tiles con 2 letras (p. ej. `6A` ≈ `fi`) para que los nombres quepan en 7 tiles. Las ligaduras confirmadas se mapean en `tabla.py` como su par de letras; las no confirmadas quedan en hex.
- Códigos de control: etiqueta con nombre si se conoce (`{BR}` = `0D`, `{ESPERA}` = `13 0E`, `{NOMBRE:03}` = `19 03`); si no, hex entre llaves (`{13 15}`). Bytes sin glifo conocido también van en hex.
- La decodificación es **reversible**: `codificar(decodificar(b)) == b` para toda entrada.

```python
# herramientas/direcciones.py
ROM_SIZE = 0x400000
def offset_a_banco(off: int) -> tuple[int, int]   # -> (banco, dir16)
def banco_a_offset(banco: int, dir16: int) -> int  # aplica & (ROM_SIZE - 1)
def lineal_a_offset(dir20: int, puerto_c0: int) -> int
```

```python
# herramientas/tabla.py
def decodificar(datos: bytes, modo: str) -> str   # modo: "menu" | "dialogo"
def codificar(texto: str, modo: str) -> bytes      # lanza ValueError ante glifo desconocido
```

- Regiones a escanear: constante `REGIONES` en `herramientas/extraer.py` con offsets iniciales de `CLAUDE.md` (objetos `0x394C00`, menús `0x394000`-`0x398000`, diálogos bancos `0x34`-`0x39`).
- Umbral `dudoso`: cadena con menos de 4 letras consecutivas o con más bytes hex que letras.

## Plan de implementación

1. Crear `herramientas/direcciones.py` y `herramientas/test_direcciones.py`. Prueba: `banco_a_offset(0xFF, 0xFFF0) == 0x3FFFF0` y ida y vuelta en todos los bancos.
2. Crear `herramientas/rom_base.py` (lector IPS + verificación CRC32 de entrada `1B6F5F30` y salida `A4308378`). Prueba: error claro si la ROM no coincide.
3. Crear `herramientas/tabla.py` con ambas codificaciones, puntuación y controles conocidos. Prueba: `decodificar` de los bytes de `0x394C20` da `Elixir`; ida y vuelta con bytes desconocidos.
4. Crear `herramientas/extraer.py` con extracción de objetos (registros de 8 bytes) y escritura de `texto.json`.
5. Añadir extracción de cadenas `FF`-terminadas de la región de menús (`tipo: menu`).
6. Añadir escaneo de diálogos `00`-terminados en bancos de texto, con clasificación `dialogo` / `dudoso`.
7. Añadir fusión: al re-ejecutar, conservar `es` por `off`; avisar por consola de entradas con `es` cuyo `off` ya no existe (y no borrarlas: guardarlas en `texto_huerfanos.json`).
8. Documentar en `CLAUDE.md` las etiquetas de control y regiones finales.

## Criterios de aceptación

- [x] `python herramientas/extraer.py` desde la raíz genera `texto.json` sin dependencias externas.
- [x] Si la JP no tiene CRC32 `1B6F5F30` o la base resultante no tiene `A4308378`, el script termina con error y no escribe nada.
- [x] Ningún script lee ni escribe la ROM en `original/` salvo lectura.
- [x] `texto.json` contiene `{"off": "0x394C20", "tipo": "objeto", "en": "Elixir"}`.
- [x] `texto.json` contiene en `0x354BA8` un `dialogo` cuyo `en` empieza por `Welcome, friends.`.
- [x] `texto.json` contiene `Goblin` (`0x39729E`) y `Basilisk` (`0x39725F`) con `tipo: menu`.
- [x] Para toda entrada, `codificar(en)` reproduce exactamente los bytes de la ROM en `off`.
- [x] Rellenar un `es`, re-ejecutar el extractor y comprobar que el `es` sigue ahí.
- [x] `python -m unittest discover herramientas` pasa.
- [x] Ningún archivo fuera de `herramientas/direcciones.py` calcula `banco * 0x10000` ni equivalentes.

## Decisiones

- **Sí:** base JP `[!]` + `tsaga12.ips` v1.2 aplicada en memoria. Es el inglés más reciente y el parche final pedirá una JP limpia, fácil de conseguir.
- **No:** usar el `[T+Eng]` de 2011. Versión vieja del inglés (difiere en ~26 KB).
- **Sí:** etiquetas con nombre para controles conocidos y hex para el resto. Legible al traducir y reversible.
- **No:** solo hex. Fiel pero incómodo para traducir.
- **Sí:** incluir falsos positivos como `dudoso`. No se pierde texto corto ("Yes", "No"); se filtran al traducir.
- **No:** escaneo estricto. Riesgo de perder textos.
- **Sí:** estructura `herramientas/` + `texto.json` en la raíz.
- **Sí:** `off` como clave estable. Si las regiones cambian, los `es` huérfanos se guardan aparte, no se pierden.
- **No:** punteros en esta spec. Requieren trazado con debugger (Mednafen/ares); RetroArch no lo tiene.

## Riesgos

| Riesgo | Mitigación |
| --- | --- |
| El escaneo corta un diálogo por un `00` que es parte de un argumento de control | Marcar como `dudoso`; la spec de punteros/scripts lo corregirá. Ajustar longitudes de argumentos en `tabla.py` al descubrirlas. |
| Códigos de control con argumentos de longitud desconocida | Decodificar como hex byte a byte: sigue siendo reversible. |
| Regiones `REGIONES` incompletas (magias, menús en otros bancos) | Constante única y fácil de ampliar; nuevas regiones solo añaden entradas. |
| Ligaduras sin identificar dejan nombres como `Cruc{6A}ix` | Reversible igual; se completan al localizar la fuente (spec aparte). |
| Glifos kana usados como iconos en nombres | Se conservan como hex; no se tocan hasta el censo de la spec de fuente. |

## Lo que **no** entra en esta spec

- Punteros, intérprete de scripts y compilador.
- Aplicador de lotes y glosario.
- Fuente, glifos de acentos y censo de uso.
- Textos gráficos.
- Parches BPS/IPS/xdelta y documentación para jugadores.

Cada uno, si llega, va en su propia spec.
