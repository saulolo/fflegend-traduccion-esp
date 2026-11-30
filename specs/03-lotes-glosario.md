# SPEC 03 — Aplicador de lotes y glosario

> **Status:** Implementado
> **Depends on:** SPEC 01, SPEC 02
> **Date:** 2026-11-30
> **Objective:** Traducir por lotes (`lotes/NN.json`) y volcarlos en `texto.json` con validación previa (existe, codifica, cabe, controles intactos, glosario), para avanzar con objetos, monstruos y menús sin esperar a punteros ni fuente.

## Por qué existe

Hoy la única forma de traducir es editar a mano `texto.json` (23 758 líneas, casi todas `dudoso`). Es lento y no avisa de errores hasta compilar. El método heredado de FF II es traducir por lotes pequeños `{off: es}` y aplicarlos con un script que valida todo antes de escribir. Los nombres de objetos (7 tiles fijos), los monstruos y los menús caben in situ con el compilador de SPEC 02, así que ya se pueden traducir.

## Alcance

**Dentro:**

- `herramientas/aplicar_lote.py`: lee uno o varios `lotes/NN.json`, valida cada entrada y, si todo es correcto, escribe los `es` en `texto.json`.
- `lotes/glosario_es.json`: términos fijos `en → es`. Los nombres propios figuran con `es` igual a `en` (no se traducen).
- `herramientas/pendientes.py`: genera un lote plantilla con entradas sin `es`, filtrado por `tipo` y rango de `off`, para traducirlo.
- Validación compartida con `compilar.py` (sin duplicar lógica).
- Pruebas con `unittest`.

**Fuera de alcance (specs futuras):**

- Punteros y textos más largos que el original.
- Glifos de acentos y `¿¡` (spec de fuente).
- Acotar regiones / limpiar `dudoso`.
- Traducir el contenido de los lotes (es trabajo de traducción, no de herramientas).
- Pantalla de título e intro (no están en `texto.json`).

## Modelo de datos

```jsonc
// lotes/01.json — un lote: off -> es
{
  "0x394BE0": "Poción",
  "0x394C20": "Elixir"
}

// lotes/glosario_es.json — término inglés -> español
{
  "Potion": "Poción",
  "Guild": "Guild"        // nombre propio: no se traduce
}
```

```python
# herramientas/compilar.py (extraído para reutilizar)
def validar_entrada(entrada: dict) -> str | None   # error o None: codifica y cabe

# herramientas/aplicar_lote.py
def leer_lote(ruta: Path) -> dict[str, str]
def validar_lote(lote: dict[str, str], entradas: dict[str, dict], glosario: dict[str, str]
                 ) -> tuple[list[str], list[str]]           # (errores, avisos)
def aplicar(lote: dict[str, str], entradas: list[dict]) -> list[dict]
```

Reglas de validación (por entrada del lote):

| Comprobación | Resultado si falla |
| --- | --- |
| El `off` existe en `texto.json` | error |
| Codifica (con acentos transliterados) | error |
| Cabe: largo con acentos transliterados, contando `¿` y `¡` como 1 byte cada uno (peor caso para la futura fuente) | error |
| Mismas etiquetas fijas que `en`, en el mismo orden. Fijas (solo diálogo): `{ESPERA}`, `{NOMBRE:xx}`, `{13 xx}`, hex `< 0x20` y `{FF}`. Libres: `{BR}` (re-partir líneas) y el resto de hex (ligaduras, iconos) | error |
| Entrada `dudoso` | aviso |
| Línea de diálogo más larga que la línea más larga del `en` | aviso (la caja podría cortarla) |
| Término del glosario presente en `en` cuyo `es` no aparece en el `es` del lote | aviso |
| Sobrescribe un `es` previo distinto | aviso (muestra antes → después) |

- Todo o nada: con un solo error no se escribe `texto.json`.
- Escritura con `a_json` de `extraer.py` (mismo formato que la extracción).

## Plan de implementación

1. Extraer de `compilar.insertar` una `validar_entrada(entrada)` que devuelva el error (no codifica / no cabe) y usarla desde el compilador. Sin cambiar su comportamiento.
2. Crear `lotes/glosario_es.json` con los nombres propios ya vistos (`Guild`, …) y unos pocos términos de ejemplo.
3. Crear `herramientas/aplicar_lote.py`: leer lotes y glosario, validar con las reglas de la tabla, aplicar a `texto.json`.
4. Informe: errores y avisos por `off`, resumen (aplicadas, sin cambios, sobrescritas). Con errores, código 1 y no escribir.
5. Crear `herramientas/pendientes.py --tipo objeto [--desde 0x… --hasta 0x…] [--max N] > lotes/NN.json`: lote plantilla `{off: ""}` y, aparte, una vista de referencia con `en` para traducir.
6. Pruebas `unittest`: off inexistente, no cabe, `¿¡` cuenta, etiquetas alteradas, `{BR}` libre, glosario, todo o nada, plantilla de pendientes.
7. Documentar en `CLAUDE.md` el flujo: `pendientes.py` → traducir → `aplicar_lote.py` → `compilar.py --sin-acentos` → RetroArch.

## Criterios de aceptación

- [x] `python herramientas/aplicar_lote.py lotes/01.json` aplica el lote a `texto.json` sin dependencias externas.
- [x] Un `off` inexistente, un texto que no cabe o un glifo desconocido terminan con código 1, indican el `off` y no modifican `texto.json`.
- [x] Un `es` que borra o cambia un `{FF}`, `{ESPERA}` o `{NOMBRE:xx}` del `en` es error; añadir o quitar `{BR}` no.
- [x] `¡Poción!` en un registro de 7 tiles es error (8 bytes en el peor caso); `Poción` no.
- [x] Un término del glosario no respetado genera aviso pero se aplica.
- [x] Aplicar dos veces el mismo lote deja `texto.json` igual (idempotente).
- [x] `pendientes.py --tipo objeto` lista solo objetos sin `es`.
- [x] `compilar.py` sigue pasando todas sus pruebas tras extraer `validar_entrada`.
- [x] `python -m unittest discover herramientas` pasa.

## Decisiones

- **Sí:** formato de lote `{off: es}`, igual que en FF II. Simple de editar y de revisar en diffs.
- **Sí:** validar con acentos transliterados y `¿¡` contando como 1 byte. Lo que cabe hoy seguirá cabiendo con la fuente nueva.
- **Sí:** etiquetas de control intactas salvo `{BR}`. Cambiarlas rompe eventos; los saltos de línea son libres.
- **Sí:** glosario solo avisa. El contexto puede justificar otra forma (plural, género).
- **No:** traducir automáticamente con el glosario. La traducción la decide una persona.
- **Sí:** todo o nada, como el compilador.

## Riesgos

| Riesgo | Mitigación |
| --- | --- |
| Ancho real de la caja de diálogo desconocido | Aviso por línea más larga que el original; confirmar en RetroArch y fijar el límite en una spec futura. |
| `dudoso` que es texto real (o código que parece texto) | Se permite con aviso; acotar regiones queda para otra spec. |
| Ligaduras de v1.2 (`{6A}`, `{7F}`) en nombres de objetos | Son etiquetas libres: el `es` puede usarlas o no. Riesgo: un icono (`74 81 49`) omitido sin querer; se revisa en RetroArch. |
| El glosario crece y se vuelve ruido | Solo términos de juego (objetos, estados, menús) y nombres propios. |

## Lo que **no** entra en esta spec

- Punteros, reubicación y textos más largos que el original.
- Fuente, glifos de acentos y censo de uso.
- Acotar regiones y limpieza de `dudoso`.
- Parches BPS/IPS/xdelta.

Cada uno, si llega, va en su propia spec.
