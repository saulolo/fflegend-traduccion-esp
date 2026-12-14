# Desarrollo

Guía para regenerar la traducción, los parches y el parcheador. Para jugar no hace falta nada de esto: descarga el `.zip` desde *Releases* (ver [README.md](README.md)).

## Requisitos

- Python 3 (los scripts no tienen dependencias externas).
- Tus propias ROMs. **No están en el repositorio** (copyright de Square Enix); van en `original/` (en `.gitignore`):

  | Ruta | Qué es | CRC32 |
  | ---- | ------ | ----- |
  | `original/jp/Makai Toushi Sa-Ga (J) [!].wsc` | ROM japonesa limpia | `1B6F5F30` |
  | `original/parche_ing/tsaga12.ips` | Traducción inglesa v1.2 de Tower Reversed | — |
  | `original/eng/Makai Toushi Sa-Ga (J) [T+Eng].wsc` | Traducción inglesa de 2011 (solo para generar su `.bps`) | `2F43F929` |

  La base de trabajo es la japonesa + `tsaga12.ips`, aplicado en memoria (CRC32 `A4308378`).
- Solo para empaquetar el `.exe`: Windows. `parche/build_exe.bat` crea `.venv` e instala PyInstaller y Pillow.
- Para probar: RetroArch con el núcleo Beetle Cygne.

Todos los scripts se ejecutan desde la raíz: `python herramientas/<script>.py`. **La ROM original nunca se modifica**: las salidas son archivos nuevos.

## Estructura

| Ruta | Qué es |
| ---- | ------ |
| `texto.json` | Todos los textos: `{off, tipo, en, es}` (`es` vacío = sin traducir). Fuente de verdad. |
| `lotes/` | Lotes de traducción `NN.json` (`{off: es}`) y `glosario_es.json` con los términos fijados. |
| `herramientas/` | Extracción (`extraer.py`, `tabla.py`), lotes (`pendientes.py`, `aplicar_lote.py`), compilación (`compilar.py`), fuente (`fuente.py`), gráficos (`graficos.py`), censos e ingeniería inversa (`censo*.py`, `vram.py`). |
| `fuente/acentos.txt` | Glifos de las tildes, dibujados con `#` / `.`. |
| `graficos/` | Frases de la intro y glifos del título y de la galería (`.txt` con cabecera + dibujo). |
| `parche/` | Parcheador: `bps.py`, `build_patch.py`, `aplicar.py`, `gui.py`, `musica.py`, `make_icon.py`, `build_exe.bat`, `LEEME.txt` y sus recursos. |
| `docs/capturas/` | Imágenes del README. |
| `specs/` | Especificaciones de cada tarea. |
| `CLAUDE.md` | Notas técnicas detalladas: direcciones, codificación, formatos. |

## 1. Textos

```bash
python herramientas/extraer.py                                   # (re)genera texto.json conservando lo traducido
python herramientas/pendientes.py --tipo dialogo > lotes/NN.json # plantilla {off: ""} con lo pendiente
python herramientas/aplicar_lote.py lotes/NN.json                # valida y escribe los `es` en texto.json
```

`aplicar_lote.py` es todo o nada: si una traducción no cabe, tiene un carácter sin glifo o cambia los códigos de control, no escribe nada. Detalle de cada comprobación en [CLAUDE.md](CLAUDE.md#lotes-y-glosario-flujo-de-traducción).

## 2. Compilar y probar

```bash
python herramientas/compilar.py      # → rom_mod.wsc (con acentos)
python -m unittest discover herramientas
python -m unittest discover parche
```

Abre `rom_mod.wsc` en RetroArch con Beetle Cygne. `compilar.py` dibuja las tildes en la fuente, escribe los gráficos de `graficos/`, inserta cada `es` en su sitio, lo vuelve a leer para verificarlo y recalcula el checksum.

## 3. Distribución

```bash
python parche/build_patch.py                        # → parche/bps/*.bps + parche/bps/parches.json
python parche/aplicar.py <rom> "<rom> (Español).wsc"  # prueba por línea de comandos
parche\build_exe.bat                                # → dist/MakaiToushiSaGa_Traduccion_ES_v1.0/ y su .zip
```

- `build_patch.py` compila la ROM española **en memoria** (misma lógica que `compilar.py`, con acentos) y genera un `.bps` por cada ROM de entrada: inglesa v1.2, inglesa 2011 y japonesa. Comprueba el SHA-1 de cada ROM de `original/` y que cada parche reproduzca la ROM española. No usa `rom_mod.wsc`, así que nunca parte de una compilación vieja.
- `parches.json` asocia el SHA-1 de cada ROM de entrada con su `.bps`, y guarda el SHA-1 de la ROM española (para detectar «ya traducida» y verificar el resultado).
- `aplicar.py` es la lógica del parcheador sin ventana: la usa `gui.py` y se puede llamar a mano.
- `build_exe.bat` regenera antes los iconos e imágenes con `parche/make_icon.py` y usa PyInstaller `--onedir` (carpeta con el `.exe` + `_internal/`) comprimida en `.zip`. No uses `--onefile`: Microsoft Defender lo marca como `Trojan:Win32/Sabsik.TE.A!ml` (falso positivo, visto en el parcheador de FF II).
- **Orden** al cambiar la traducción: `aplicar_lote.py` → `build_patch.py` → `build_exe.bat`.

### Publicar una release

1. Fusiona la rama en `main` y genera los parches y el `.zip` (arriba).
2. Crea la release con el tag `vX.Y` y sube como assets `dist/MakaiToushiSaGa_Traduccion_ES_vX.Y.zip` y los tres `parche/bps/*.bps`:

   ```bash
   gh release create v1.0 dist/MakaiToushiSaGa_Traduccion_ES_v1.0.zip parche/bps/*.bps --title "v1.0" --notes-file <notas.md>
   ```

3. Nada de eso se sube al repositorio: `dist/`, `build/` y `parche/bps/` están en `.gitignore`.

Al cambiar de versión, actualiza `VERSION` en `parche/build_patch.py`, el nombre en `parche/build_exe.bat`, los títulos de `parche/gui.py` y `parche/LEEME.txt`, y el README.

## Reglas de la traducción

- Español latino («ustedes», nunca «vosotros»).
- Los nombres propios (personajes, lugares, monstruos, música, moneda) no se traducen.
- Respeta `lotes/glosario_es.json`.
- Una traducción no puede ocupar más bytes que el inglés (no hay punteros para reubicar), salvo en las regiones con ranura o `hasta` (ver [CLAUDE.md](CLAUDE.md#compilación-rom_modwsc)).
