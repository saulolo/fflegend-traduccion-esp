# SPEC 02 — Compilador: inserción in situ en la ROM

> **Status:** Implementado
> **Depends on:** SPEC 01
> **Date:** 2026-11-30
> **Objective:** Generar `rom_mod.wsc` escribiendo los `es` de `texto.json` en su mismo `off`, sin superar el espacio original, para poder probar la traducción en RetroArch.

## Por qué existe

SPEC 01 deja el texto en `texto.json`, pero no hay forma de verlo en el juego. Sin punteros localizados, la única inserción segura es **in situ**: cada texto traducido ocupa como máximo los bytes del original. Esto permite validar la tabla de caracteres y probar traducciones cortas (objetos, monstruos, menús, diálogos breves) antes de las specs de punteros y fuente.

## Alcance

**Dentro:**

- `herramientas/compilar.py`: lee la base (`rom_base.cargar_base()`), aplica los `es` no vacíos de `texto.json` y escribe `rom_mod.wsc` en la raíz.
- Comprobación de espacio por entrada y relleno del sobrante.
- Opción `--sin-acentos`: translitera `áéíóúüñÁÉÍÓÚÜÑ` → sin tilde y elimina `¿¡`, para probar antes de tener glifos.
- Recalcular el checksum del footer (últimos 2 bytes, LE).
- Verificación posterior: re-decodificar `rom_mod.wsc` en cada `off` y comparar con `es`.
- Salida de consola en UTF-8 (`compilar.py` y `extraer.py`) para que las tildes se vean bien también en Git Bash.
- Pruebas con `unittest`.

**Fuera de alcance (specs futuras):**

- Textos más largos que el original, reubicación en espacio libre, punteros.
- Glifos de acentos y `¿¡` (spec de fuente).
- Aplicador de lotes y glosario.
- Generación de parches BPS/IPS/xdelta.

## Modelo de datos

```python
# herramientas/compilar.py
RUTA_ROM_MOD = Path("rom_mod.wsc")

def espacio_disponible(entrada: dict) -> int          # bytes originales (objeto: 7)
def codificar_es(entrada: dict, sin_acentos: bool) -> bytes
def insertar(base: bytes, entradas: list[dict], sin_acentos: bool) -> tuple[bytes, list[str]]
    # -> (rom nueva, errores). Con algún error no se escribe nada.
def checksum(rom: bytes) -> int                       # suma 16 bits de todo salvo los 2 últimos bytes
```

- Espacio disponible: largo en bytes del `en` codificado (en objetos, 7 tiles).
- Relleno: el sobrante se rellena con **espacio** (`D9` en menú, `F9` en diálogo), nunca con terminadores. Así no cambia el número de cadenas si el juego las recorre contando `FF`/`00`.
- `es` igual a `en`: se escribe igual (no-op), sirve para pruebas.
- Entradas `dudoso` con `es`: se insertan, con aviso por consola.

## Plan de implementación

1. Añadir a `extraer.py` (o a un módulo común) lo que el compilador necesita reutilizar: región por `off` y largo original. Sin duplicar lógica.
2. Crear `herramientas/compilar.py`: cargar base y `texto.json`, codificar `es`, comprobar que cabe, rellenar, escribir en una copia en memoria.
3. Informe de errores: lista de `off` que no caben (`es` X bytes, disponible Y) o con glifo desconocido. Con cualquier error, salir con código 1 y no escribir. Forzar stdout/stderr a UTF-8 en los `main()` (helper común en `extraer.py`).
4. Añadir `--sin-acentos`.
5. Recalcular el checksum del footer y escribir `rom_mod.wsc`.
6. Verificación posterior: re-decodificar cada `off` en la ROM nueva y comparar con `es` (sin el relleno).
7. Pruebas `unittest`: cabe/no cabe, relleno, transliteración, checksum, que `original/` no se modifica.
8. Documentar en `CLAUDE.md` el uso del compilador y cómo probar en RetroArch.

## Criterios de aceptación

- [x] `python herramientas/compilar.py` desde la raíz genera `rom_mod.wsc` sin dependencias externas.
- [x] Con `texto.json` sin ningún `es`, `rom_mod.wsc` es idéntica a la base JP + v1.2 salvo el checksum (que debe quedar igual o válido).
- [x] Un `es` más largo que el original hace que el script termine con error, indique el `off` y no escriba nada.
- [x] Un `es` con glifo desconocido (p. ej. `á` sin `--sin-acentos`) termina con error y no escribe nada.
- [x] Con `--sin-acentos`, `Poción` se inserta como `Pocion`.
- [x] `0x394C20` con `es: "Elixir"` → la ROM nueva tiene en ese `off` los mismos 8 bytes del original.
- [x] Prueba manual: con `es` en `Welcome, friends.` (`0x354BA8`) y en un objeto visible, `rom_mod.wsc` arranca en RetroArch (Beetle Cygne) y muestra los textos nuevos.
- [x] Los archivos de `original/` no cambian (mismo CRC32 antes y después).
- [x] `python -m unittest discover herramientas` pasa.

## Decisiones

- **Sí:** inserción in situ con límite de largo. Es lo único seguro sin punteros.
- **No:** reubicar en espacio libre. Requiere punteros (spec aparte).
- **Sí:** rellenar con espacios. Mantiene el número de terminadores.
- **No:** rellenar con terminadores. Si el juego busca la cadena N contando `FF`/`00`, se desfasaría.
- **Sí:** `--sin-acentos` como puente hasta la spec de fuente.
- **Sí:** recalcular checksum. Opcional para emuladores, pero deja la ROM consistente.
- **Sí:** todo o nada: con un solo error no se escribe `rom_mod.wsc`.

## Riesgos

| Riesgo | Mitigación |
| --- | --- |
| El español es ~20-30 % más largo que el inglés; muchos diálogos no cabrán | Esta spec es para probar; textos largos esperan a la spec de punteros. El informe lista todo lo que no cabe. |
| Espacios de relleno visibles al final de cajas de diálogo | Aceptable en pruebas; se resuelve al reubicar con punteros. |
| Una entrada `dudoso` es en realidad código: escribir ahí rompe el juego | Solo se escribe si tiene `es`; aviso por consola. |
| Algoritmo de checksum distinto al supuesto | Criterio: con `texto.json` vacío el checksum debe coincidir con el de la base (`0x94F1` es el de la JP, v1.2 no lo recalcula: verificar cuál da). |

## Lo que **no** entra en esta spec

- Punteros, reubicación y textos más largos que el original.
- Fuente, glifos de acentos y censo de uso.
- Aplicador de lotes y glosario.
- Parches BPS/IPS/xdelta y documentación para jugadores.

Cada uno, si llega, va en su propia spec.
