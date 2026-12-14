# SPEC 10 — Parcheador `.exe` de la traducción (estilo FF2) y release v1.0

> **Status:** Implementado
> **Depends on:** SPEC 02, SPEC 05, SPEC 06
> **Date:** 2026-12-13
> **Objective:** Crear un parcheador para Windows con menú Parchear / Léeme / Salir, copiado del de Final Fantasy II, que a partir de la ROM de WonderSwan Color del jugador (inglesa v1.2, inglesa 2011 o japonesa) genere una ROM nueva en español, y publicarlo en GitHub junto con los parches `.bps` sueltos.

## Por qué existe

- Hoy la ROM traducida solo se obtiene con el repo: `python herramientas/compilar.py` sobre `original/`. Un jugador no puede hacerlo y la ROM no se puede distribuir (copyright).
- CLAUDE.md fija la distribución: solo parches (BPS preferido), nunca la ROM.
- El usuario ya tiene un parcheador que funciona para FF II (PSP): `C:\Personal-Dev\Proyectos_Personales\Traduccion_Juegos\FF2_Traduccion\parche\` (SPEC 02 y 04 de ese repo; publicado como `FF2_Traduccion_ES_v1.0.zip`). Se quiere el mismo programa, con la misma ventana, estilo y estructura, adaptado a este juego.

## Hallazgos previos (análisis del parcheador de FF2)

| Pieza de FF2 | Qué hace | Aquí |
|---|---|---|
| `gui.py` | Ventana tkinter fija: logo de cabecera (`titulo_380.png`), subtítulo, botones Parchear / Léeme / Salir (ancho 24), barra de progreso (320 px, 0-1000) y línea de estado. Parchear: diálogo Abrir → Guardar como `<nombre> (Español).iso` → hilo aparte + `queue` + `after(100)` → mensaje de éxito o error. Léeme: `Toplevel` 640×520 con `LEEME.txt` (Consolas 10, solo lectura, scroll) y pie con logo redondo, «Hecho por **Saulolo**», correo y enlace PayPal. Salir: pregunta si hay un parcheo en curso. Botón «⏸ Música» / «▶ Música» arriba a la derecha | **Se copia**, cambiando textos, extensión (`.wsc`) y recursos |
| `musica.py` | MP3 en bucle con MCI de Windows (`winmm` vía `ctypes`); sin botón si falla | **Se copia** (alias propio) |
| `aplicar.py` | Validación por SHA-1, `PatchError` con mensajes para el usuario, `resource()` con `sys._MEIPASS`, callback `progress(fracción, texto)`, CLI `python parche/aplicar.py <entrada> <salida>`, borra la salida si falla | **Se copia la estructura**; la lógica se simplifica (ROM de 4 MB, sin ISO) |
| `isofs.py`, ARCV, `delta.py`, `FF2ESPAT` | Sistema de archivos ISO 9660, contenedor interno, delta propio | **No aplica**: la ROM es un único archivo de tamaño fijo; el parche es BPS |
| Comprobación de espacio libre (~1 GB) | Evita llenar el disco | **No aplica** (la salida mide 4 MB) |
| `make_icon.py` | `icono.png` → `icono.ico` multitamaño en círculo; logo de cabecera sin fondo blanco a 380 px; logo personal redondo (96 y 48 px); icono PayPal de 18 px. Pillow solo al empaquetar | **Se copia**, con los nombres de recurso de este juego |
| `build_exe.bat` | PyInstaller en `.venv`, `--onedir --windowed` (el `--onefile` lo marcaba Defender como `Sabsik.TE.A!ml`), `--add-data` de cada recurso, `.zip` con `tar -a` | **Se copia** (`--onedir` desde el principio) |
| `LEEME.txt` | Qué es, requisitos, cómo se usa, mensajes de error, notas, contacto, «Invítame un Éter», aviso legal | **Se adapta**: «Invítame una Poción» |
| `README.md`, `DESARROLLO.md` | Portada para jugadores en GitHub (logo, botones Descargar / Donar, pie centrado) y guía técnica | **Se crean** (hoy no existen en este repo, aunque CLAUDE.md los nombra) |

ROMs conocidas (CLAUDE.md): todas miden 4 MB (`0x400000`) y producen la misma ROM española.

| Entrada | SHA-1 | CRC32 |
|---|---|---|
| JP `[!]` limpia | `6b7a9b810c932974cbda4de7178cf0ea5a90e628` | `1B6F5F30` |
| JP + v1.2 (inglés de Tower Reversed) | `f800e5305292a81be738f15426269329a8d139b1` | `A4308378` |
| `[T+Eng]` 2011 (inglés antiguo, el que más circula) | `92c06eebbe04765d6babf371a8154b21502156b0` | `2F43F929` |

## Alcance

**Dentro:**

- Carpeta nueva `parche/` con todo el parcheador (excepción a «scripts en `herramientas/`», anotada en CLAUDE.md):
  - `parche/bps.py`: crear y aplicar BPS en Python puro (`crear_bps(origen, destino, metadatos="")`, `aplicar_bps(origen, parche)`), con validación de los CRC32 de origen, destino y parche.
  - `parche/build_patch.py`: genera la ROM española **en memoria** con la lógica de `compilar.py` (`cargar_base` + `insertar` + `verificar_insercion` + `con_checksum`, con acentos) y escribe en `parche/bps/` un `.bps` por cada ROM de entrada y `parche/bps/parches.json`. Sale con código 1 si `compilar` da errores o si alguna ROM de `original/` falta o no coincide en SHA-1.
  - `parche/aplicar.py`: lógica sin interfaz y CLI `python parche/aplicar.py <rom_entrada> <rom_salida>`.
  - `parche/gui.py`, `parche/musica.py`, `parche/make_icon.py`, `parche/build_exe.bat`: copiados de FF2 y adaptados.
  - `parche/LEEME.txt`: adaptado de FF2.
  - Recursos: `parche/icono.png`, `parche/titulo_saga.png` y `parche/saga_sound.mp3` los aporta el usuario; `parche/logo_saul.png` y `parche/paypal_logo.png` se copian de FF2. `make_icon.py` genera `icono.ico`, `titulo_380.png`, `logo_saul_redondo.png`, `logo_saul_48.png` y `paypal_18.png`.
  - Pruebas: `parche/test_bps.py` y `parche/test_aplicar.py` (`unittest`; las que usan las ROMs reales se saltan si falta `original/`).
- Ventana:
  - Título «Makai Toushi SaGa — Traducción al español v1.0»; cabecera con `titulo_380.png` (texto «Makai Toushi SaGa» si falta); subtítulo «WonderSwan Color — Traducción al español v1.0».
  - Parchear: «Elige la ROM de Makai Toushi SaGa (WonderSwan Color)» (filtro `*.wsc`, `*.ws`, todos) → «Guardar la ROM traducida como», con `<nombre original> (Español).wsc` en la misma carpeta → barra y estado («Comprobando la ROM…», «Aplicando el parche…», «Verificando…», «Escribiendo la ROM traducida…», «¡Listo!») → «ROM traducida creada: <ruta>» o el error.
  - Léeme y Salir como en FF2. Pie de Léeme: logo, «Hecho por **Saulolo**», `saulolo@gmail.com` y el enlace «Invítame una Poción» con el icono de PayPal; el logo y el enlace abren `https://paypal.me/sauloloDev`.
  - Música `saga_sound.mp3` en bucle al abrir, botón «⏸ Música» / «▶ Música».
- Validación de la ROM de entrada (por SHA-1 del archivo entero), mensajes:
  - Tamaño distinto de 4 MB: «El archivo no es una ROM de WonderSwan Color válida».
  - SHA-1 de la ROM española: «Esta ROM ya está traducida».
  - SHA-1 desconocido: «Esta no es una versión reconocida de Makai Toushi SaGa. Usa la ROM japonesa limpia o una de las traducciones inglesas (v1.2 de Tower Reversed o la de 2011), sin modificar».
  - Salida igual a la entrada: «La ROM de salida no puede ser la misma que la original».
  - La ROM de entrada nunca se modifica; si algo falla, la salida incompleta se borra.
- `build_exe.bat`: `--onedir --windowed`, `--add-data` de los tres `.bps`, `parches.json`, `LEEME.txt` e imágenes/música → `dist/MakaiToushiSaGa_Traduccion_ES_v1.0/` y `dist/MakaiToushiSaGa_Traduccion_ES_v1.0.zip`. Instala PyInstaller y Pillow en `.venv` si faltan.
- `.gitignore`: `build/`, `*.spec`, `parche/bps/`, `parche/icono.ico` (`dist/` y `*.zip` ya están).
- `README.md` (raíz, jugadores, estilo del de FF2): logo, botones «Descargar» (`releases/latest`) e «Invítame una Poción», versiones de ROM aceptadas, uso, emulador (RetroArch + Beetle Cygne), parches `.bps` sueltos para usuarios avanzados, notas (nombres propios en inglés, modo `ORIGINAL` sin traducir), aviso de antivirus, contacto, enlace a `DESARROLLO.md`, aviso legal y pie centrado con el logo redondo.
- `DESARROLLO.md` (raíz): requisitos, estructura (`herramientas/`, `lotes/`, `parche/`), flujo extraer → lotes → compilar → `build_patch.py` → `build_exe.bat`, pruebas y cómo publicar una release.
- `CLAUDE.md`: sección «Distribución (parcheador)» y la excepción de `parche/`.
- Release `v1.0` en GitHub (repo público `saulolo/fflegend-traduccion-esp`), **con confirmación previa del usuario**: tag `v1.0` en `main`, assets `MakaiToushiSaGa_Traduccion_ES_v1.0.zip` y los tres `.bps`.

**Fuera de alcance:**

- Versión sin acentos (`--sin-acentos`) en el parcheador.
- ROMs comprimidas (`.zip`, `.7z`) como entrada, o ROMs con otro tamaño/cabecera.
- Parche inverso o parchear la ROM en su sitio.
- IPS / xdelta (CLAUDE.md los admite; aquí solo BPS).
- Firma digital del `.exe`, instalador o auto-actualización.
- macOS / Linux (tkinter funcionaría, pero no se empaqueta ni se prueba; la música es solo Windows).
- Hardware real (WonderSwan Color con flash cart).
- Cambios en la traducción o en `herramientas/` salvo los que `build_patch.py` necesite importar.

## Modelo de datos

### Parches BPS (`parche/bps/`, generados, fuera de git)

| Archivo | Origen |
|---|---|
| `MakaiToushiSaGa_ES_v1.0_desde_ingles_v1.2.bps` | JP + v1.2 |
| `MakaiToushiSaGa_ES_v1.0_desde_ingles_2011.bps` | `[T+Eng]` 2011 |
| `MakaiToushiSaGa_ES_v1.0_desde_japones.bps` | JP `[!]` |

Formato BPS estándar (`BPS1`, tamaños y metadatos como varint, acciones `SourceRead` / `TargetRead` / `SourceCopy` / `TargetCopy`, pie con CRC32 de origen, destino y parche). El codificador solo necesita `SourceRead` (tramos iguales) y `TargetRead` (tramos distintos): origen y destino miden lo mismo y la traducción es *in situ*. Metadatos: `"Makai Toushi SaGa (WSC) - Traducción al español v1.0 - Saulolo"`.

### Manifiesto `parche/bps/parches.json`

```json
{
  "version": "1.0",
  "tamano": 4194304,
  "destino_sha1": "<SHA-1 de la ROM española>",
  "entradas": {
    "f800e5305292a81be738f15426269329a8d139b1": {"nombre": "inglesa v1.2 (Tower Reversed)", "bps": "MakaiToushiSaGa_ES_v1.0_desde_ingles_v1.2.bps"},
    "92c06eebbe04765d6babf371a8154b21502156b0": {"nombre": "inglesa 2011", "bps": "MakaiToushiSaGa_ES_v1.0_desde_ingles_2011.bps"},
    "6b7a9b810c932974cbda4de7178cf0ea5a90e628": {"nombre": "japonesa", "bps": "MakaiToushiSaGa_ES_v1.0_desde_japones.bps"}
  }
}
```

`aplicar.py`: lee la entrada → tamaño → SHA-1 → busca en `entradas` (o coincide con `destino_sha1`) → `aplicar_bps` → comprueba `destino_sha1` → escribe.

### `.zip` de la release

```text
MakaiToushiSaGa_Traduccion_ES_v1.0.zip
└── MakaiToushiSaGa_Traduccion_ES_v1.0/
    ├── MakaiToushiSaGa_Traduccion_ES_v1.0.exe
    └── _internal/   # Python, tkinter, .bps, parches.json, LEEME.txt, imágenes, música
```

## Plan de implementación

1. **`parche/bps.py` + `test_bps.py`.** Crear y aplicar BPS. Prueba: ida y vuelta con datos sintéticos (iguales, todo distinto, cambios sueltos, cambio en el último byte); `aplicar_bps` rechaza origen con CRC distinto y parche corrupto.
2. **`parche/build_patch.py`.** ROM española en memoria (misma lógica que `compilar.py`), tres `.bps` y `parches.json`. Prueba: cada `.bps` aplicado a su ROM de `original/` da la ROM española; el SHA-1 coincide con el de `rom_mod.wsc` recién compilado; cada `.bps` mide una fracción pequeña de 4 MB.
3. **`parche/aplicar.py` + `test_aplicar.py`.** Validación, aplicación, verificación, escritura, borrado si falla, CLI. Prueba: las tres ROMs dan el mismo SHA-1; los cuatro errores salen con su mensaje y sin crear salida; la entrada no cambia.
4. **Recursos y `make_icon.py`.** El usuario deja `icono.png`, `titulo_saga.png` y `saga_sound.mp3` en `parche/`; se copian `logo_saul.png` y `paypal_logo.png` de FF2. Prueba: `python parche/make_icon.py` genera los cinco derivados.
5. **`parche/gui.py`, `musica.py`, `LEEME.txt`.** Copiar de FF2 y adaptar. Prueba manual: `python parche/gui.py` abre la ventana con cabecera, música y botones; Parchear genera la ROM; Léeme muestra el texto con acentos y el pie.
6. **`parche/build_exe.bat` y `.gitignore`.** Prueba: genera la carpeta y el `.zip`; descomprimido en el Escritorio, Defender no lo detecta y la ventana abre con imágenes, música y Léeme.
7. **Prueba en el emulador.** La ROM generada por el `.exe` arranca en RetroArch (Beetle Cygne) con la intro, el título y los menús en español (usuario). Un `.bps` suelto con el softpatch de RetroArch (mismo nombre que la ROM, junto a ella) también da el juego en español.
8. **`README.md`, `DESARROLLO.md`, `CLAUDE.md`.**
9. **Release `v1.0`.** Tras merge a `main` y confirmación del usuario: tag, release con el `.zip` y los tres `.bps`. Prueba: `gh release view v1.0` lista los cuatro assets y `releases/latest/download/MakaiToushiSaGa_Traduccion_ES_v1.0.zip` descarga el `.zip`.

## Criterios de aceptación

- [x] `python -m unittest discover parche` y `python -m unittest discover herramientas` pasan.
- [x] `aplicar_bps(origen, crear_bps(origen, destino)) == destino` en las pruebas sintéticas y para las tres ROMs de `original/`.
- [x] `python parche/build_patch.py` genera los tres `.bps` y `parches.json`; ningún `.bps` contiene la ROM entera (cada uno < 1 MB).
- [x] `python parche/aplicar.py <rom> salida.wsc` con cualquiera de las tres ROMs da un archivo con el mismo SHA-1 que `rom_mod.wsc` compilado sin `--sin-acentos`, y la ROM de entrada conserva su SHA-1.
- [x] Con un archivo de otro tamaño sale «El archivo no es una ROM de WonderSwan Color válida» y no se crea salida.
- [x] Con una ROM de 4 MB desconocida sale «Esta no es una versión reconocida de Makai Toushi SaGa…» y no se crea salida.
- [x] Con la ROM ya traducida sale «Esta ROM ya está traducida» y no se crea salida.
- [x] Con salida igual a la entrada sale el rechazo y la entrada no cambia.
- [x] Si la aplicación falla a mitad (p. ej. `.bps` dañado), la salida incompleta se borra.
- [x] `parche\build_exe.bat` genera `dist/MakaiToushiSaGa_Traduccion_ES_v1.0/` y el `.zip` con esa carpeta como raíz.
- [x] El `.exe`, descomprimido fuera del repo en un equipo sin Python, abre la ventana con la cabecera del juego, el icono en el Explorador y la barra de tareas, y los botones Parchear, Léeme y Salir.
- [x] Al abrir suena `saga_sound.mp3` en bucle; el botón la pausa y la reanuda; al salir se detiene.
- [x] Parchear desde el `.exe` propone `<nombre> (Español).wsc`, muestra la barra de progreso y termina con el mensaje de éxito.
- [x] Léeme muestra `LEEME.txt` con los acentos bien y el pie con el logo, «Hecho por Saulolo», el correo y «Invítame una Poción»; el clic en el logo o en el enlace abre `paypal.me/sauloloDev`.
- [x] Microsoft Defender no detecta el `.zip` descomprimido al escanearlo ni al ejecutarlo.
- [x] La ROM generada por el `.exe` arranca en RetroArch (Beetle Cygne) con la intro, el título, los menús y el primer diálogo en español.
- [x] Un `.bps` suelto aplicado con el softpatch de RetroArch da el juego en español.
- [x] `README.md` se ve en GitHub con el logo, los botones Descargar / Invítame una Poción y el pie centrado; enlaza a `DESARROLLO.md`.
- [x] `git ls-files` no incluye `.bps`, `.wsc`, `icono.ico`, `build/` ni `dist/`.
- [x] La release `v1.0` es pública, su tag apunta a `main` y tiene el `.zip` y los tres `.bps`.

## Decisiones

- **Sí:** copiar el parcheador de FF2 (ventana, estilo, flujo, mensajes, empaquetado). Pedido por el usuario («tal cual»).
- **Sí:** aceptar las tres ROMs (JP, inglesa v1.2, inglesa 2011), un `.bps` por cada una. El jugador no tiene que saber qué versión inglesa tiene ni aplicar antes `tsaga12.ips`. Elegido por el usuario.
- **Sí:** BPS estándar en vez del delta propio de FF2. Lo prefiere CLAUDE.md, trae CRC32 de origen y destino, y los mismos archivos sirven sueltos (Floating IPS, softpatch de RetroArch). Elegido por el usuario.
- **No:** `isofs.py`, contenedor ARCV, `FF2ESPAT` ni comprobación de espacio en disco. No hay ISO ni archivos internos; la salida mide 4 MB.
- **Sí:** codificador BPS solo con `SourceRead` / `TargetRead`. Basta para cambios *in situ* del mismo tamaño y es fácil de verificar; el formato sigue siendo estándar.
- **Sí:** `build_patch.py` compila la ROM española en memoria. Evita generar el parche desde un `rom_mod.wsc` viejo.
- **Sí:** validación por SHA-1 del archivo entero (manifiesto) además del CRC32 de BPS. Distingue «ya traducida» y da mensajes claros.
- **Sí:** solo con acentos. Un único resultado, el que se prueba en RetroArch. Elegido por el usuario.
- **Sí:** código en `parche/` como FF2, con la excepción anotada en CLAUDE.md. Elegido por el usuario.
- **Sí:** nombre `MakaiToushiSaGa_Traduccion_ES_v1.0`, versión 1.0. Elegido por el usuario.
- **Sí:** recursos propios del usuario (icono, logo del juego, música propia, sin copyright de Square); `logo_saul.png` y `paypal_logo.png` de FF2. Elegido por el usuario.
- **Sí:** «Invítame una Poción» en vez de «Invítame un Éter» (la Poción es objeto de este juego). Elegido por el usuario.
- **Sí:** `--onedir` + `.zip` desde el principio. Lección de la SPEC 04 de FF2 (`--onefile` → falso positivo de Defender).
- **Sí:** README, DESARROLLO y release en esta spec (en FF2 fueron tres specs). Elegido por el usuario.
- **Sí:** Pillow y PyInstaller solo al empaquetar (en `.venv`). El parcheador y los scripts siguen sin dependencias externas en ejecución.
- **Sí:** publicar también los `.bps` sueltos en la release. Para quien no use Windows o prefiera softpatch.
- **Sí:** RetroArch + Beetle Cygne como plataforma de aceptación. Es donde se prueba la traducción.

## Riesgos

| Riesgo | Mitigación |
|---|---|
| El jugador tiene otra ROM inglesa (otro volcado, cabecera, versión parcheada a medias). | Mensaje que nombra las tres versiones aceptadas; el README da los CRC32/SHA-1. |
| Un `.bps` propio no lo lee bien otro programa. | Probar el softpatch de RetroArch en el paso 7; formato estándar, sin extensiones. |
| Defender u otro antivirus marca el `.exe`. | `--onedir`; aviso en LEEME y README. Firma fuera de alcance. |
| El jugador saca el `.exe` de su carpeta y no arranca. | Aviso en LEEME, README y notas de la release (como FF2). |
| Cambios posteriores en la traducción dejan los `.bps` viejos. | `build_patch.py` compila en memoria; DESARROLLO.md fija el orden compilar → `build_patch.py` → `build_exe.bat`. |
| Faltan los recursos del usuario al implementar. | `gui.py` ya funciona sin imagen ni música (como FF2); el paso 4 espera los archivos. |
| Publicar la release es una acción pública e irreversible en la práctica. | Solo con confirmación explícita del usuario en el paso 9. |
