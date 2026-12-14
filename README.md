<p align="center">
  <img src="parche/titulo_380.png" width="380" alt="The Final Fantasy Legend">
</p>

<h1 align="center">Makai Toushi SaGa — Traducción al español</h1>

<p align="center">
  <em>WonderSwan Color · 2002 · versión 1.0</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/WonderSwan-Color-1E3A8A?style=for-the-badge" alt="WonderSwan Color">
  <a href="https://www.retroarch.com/"><img src="https://img.shields.io/badge/RetroArch-Beetle%20Cygne-555555?style=for-the-badge&logo=retroarch&logoColor=white" alt="RetroArch con Beetle Cygne"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3"></a>
  <img src="https://img.shields.io/badge/Versi%C3%B3n-1.0-8A2BE2?style=for-the-badge" alt="Versión 1.0">
  <img src="https://img.shields.io/badge/Idioma-espa%C3%B1ol-C8102E?style=for-the-badge" alt="Idioma: español">
</p>

<p align="center">
  <a href="https://github.com/saulolo/fflegend-traduccion-esp/releases/latest"><img src="https://img.shields.io/badge/Descargar-parche%20v1.0-2ea44f?style=for-the-badge&logo=windows&logoColor=white" alt="Descargar parche v1.0"></a>
  <a href="https://paypal.me/sauloloDev"><img src="https://img.shields.io/badge/Inv%C3%ADtame%20una-Poci%C3%B3n-003087?style=for-the-badge&logo=paypal&logoColor=white" alt="Invítame una Poción"></a>
</p>

<p align="center">
  <a href="#capturas">Capturas</a> ·
  <a href="#descarga">Descarga</a> ·
  <a href="#cómo-se-usa">Cómo se usa</a> ·
  <a href="#parches-bps-para-usuarios-avanzados">Parches .bps</a> ·
  <a href="#para-desarrolladores">Para desarrolladores</a> ·
  <a href="#autor">Autor</a>
</p>

## Sobre la traducción

Traducción al español latino de *Makai Toushi SaGa* para WonderSwan Color, la nueva versión de 2002 de *The Final Fantasy Legend* (Game Boy, 1989). Parte de la traducción inglesa **v1.2 de Tower Reversed**.

| Parte del juego | Qué se tradujo |
| :-------------- | :------------- |
| Intro y título | Las frases de la intro sobre las nubes (redibujadas a mano en su fuente), «PULSA UN BOTÓN», `INICIAR` / `CONTINUAR`, el prólogo y la selección de personajes |
| Menús | Menú principal, objetos, habilidades, equipo, orden, galería de monstruos, opciones, guardar y cargar, tiendas, posada, castillo y gremio |
| Objetos y técnicas | Nombres y descripciones de objetos, armas, armaduras, técnicas y habilidades de monstruos |
| Combate | Mensajes de ataque, daño, golpes críticos y fallos, con tildes |
| Diálogos | Todos los diálogos de la historia: los cuatro mundos, la torre, los cofres y el final |
| Pantallas especiales | Pantalla de comer carne y la pantalla final de guardar la galería |

La fuente del juego tiene ahora **`á é í ó ú ñ ¿ ¡`** y **`Á É Ó Ú`**, dibujadas píxel a píxel en su mismo estilo (`Í`, `Ñ` y `Ü` no caben: se escriben `I`, `N` y `U`).

> [!NOTE]
> Los nombres propios (personajes, lugares, monstruos, música y moneda) se mantienen como en inglés. El modo **ORIGINAL** del título (el juego de Game Boy incluido) sigue en inglés, salvo sus mensajes de combate.

## Capturas

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/capturas/intro.png" width="400" alt="Frase de la intro sobre las nubes: La torre que se alza en el centro"><br>
      <sub>Intro: las frases sobre las nubes, redibujadas en español.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/capturas/titulo.png" width="400" alt="Pantalla de título con INICIAR, CONTINUAR y ORIGINAL"><br>
      <sub>Título: <code>INICIAR</code>, <code>CONTINUAR</code> y <code>ORIGINAL</code>.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/capturas/menu.png" width="400" alt="Menú principal con Obj., Habil., Equi., Orden, Galería, Opc. y Guardar"><br>
      <sub>Menú principal: razas, opciones y tiempo de juego.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/capturas/cargar.png" width="400" alt="Pantalla de Cargar con las tres partidas"><br>
      <sub>Cargar partida, con tildes en «¿Cargar cuál?» y «Atrás».</sub>
    </td>
  </tr>
  <tr>
    <td align="center" colspan="2">
      <img src="docs/capturas/combate.png" width="400" alt="Combate contra Dragon Prince y Titan con la descripción Espada legendaria"><br>
      <sub>Combate: objetos (<code>LibFuego</code>) y su descripción («Espada legendaria»).</sub>
    </td>
  </tr>
</table>

## Descarga

1. Ve a **[Releases](https://github.com/saulolo/fflegend-traduccion-esp/releases/latest)** y descarga `MakaiToushiSaGa_Traduccion_ES_v1.0.zip`.
2. *(Recomendado)* Clic derecho en el `.zip` → **Propiedades** → marca **Desbloquear** → **Aceptar**. Así Windows no mostrará el aviso de SmartScreen al abrir el parcheador.
3. Descomprímelo (clic derecho → **Extraer todo**). Se crea la carpeta `MakaiToushiSaGa_Traduccion_ES_v1.0`.
4. Dentro de esa carpeta está `MakaiToushiSaGa_Traduccion_ES_v1.0.exe`: no necesita instalación ni Python.

> [!IMPORTANT]
> No saques el `.exe` de su carpeta: necesita la carpeta `_internal` que lo acompaña para funcionar.

El parche solo contiene diferencias. No incluye el juego: necesitas tu propia copia de la ROM.

## Requisitos

- La ROM del juego (`.wsc`, 4 MB), sin modificar, en **cualquiera** de estas versiones. Todas dan exactamente la misma ROM en español:

  | Versión | Nombre habitual | CRC32 |
  | :------ | :-------------- | :---- |
  | Inglesa v1.2 (Tower Reversed) | `Makai Toushi Sa-Ga (J)` + `tsaga12.ips` | `A4308378` |
  | Inglesa de 2011 | `Makai Toushi Sa-Ga (J) [T+Eng].wsc` | `2F43F929` |
  | Japonesa | `Makai Toushi Sa-Ga (J) [!].wsc` | `1B6F5F30` |

  Si la ROM está comprimida (`.zip`, `.7z`), descomprímela antes.
- Windows para ejecutar el parcheador.
- Para jugar: [RetroArch](https://www.retroarch.com/) con el núcleo **Beetle Cygne** (es donde se ha probado). No se ha probado en una WonderSwan Color real.

## Cómo se usa

<p align="center">
  <img src="docs/capturas/parcheador.png" width="380" alt="Ventana del parcheador con los botones Parchear, Léeme y Salir">
</p>

1. En la carpeta descomprimida, abre `MakaiToushiSaGa_Traduccion_ES_v1.0.exe`. Suena una versión propia del tema del mapa; el botón **⏸ Música** de arriba a la derecha la pausa.
2. Pulsa **Parchear** y elige la ROM del juego.
3. Elige dónde guardar la ROM traducida. Por defecto se propone `<nombre original> (Español).wsc`, en la misma carpeta.
4. Espera a que la barra llegue al final y aparezca el mensaje de confirmación.
5. Abre la ROM traducida con RetroArch (núcleo Beetle Cygne).

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/capturas/parcheador_listo.png" width="320" alt="Parcheador con la barra de progreso completa y el estado Listo"><br>
      <sub>Al terminar, la barra se llena y el estado dice «¡Listo!».</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/capturas/leeme.png" width="400" alt="Ventana Léeme con las instrucciones y el pie Hecho por Saulolo"><br>
      <sub><strong>Léeme</strong>: instrucciones, versiones aceptadas, errores y contacto.</sub>
    </td>
  </tr>
</table>

### Qué hace el parcheador por dentro

```mermaid
flowchart LR
    ROM["Tu ROM<br>(.wsc)"] --> T{"¿Mide 4 MB?"}
    T -- no --> E1["«No es una ROM de<br>WonderSwan Color válida»"]
    T -- sí --> H{"SHA-1 de la ROM"}
    H -- "ya traducida" --> E2["«Esta ROM ya<br>está traducida»"]
    H -- desconocida --> E3["«No es una versión<br>reconocida»"]
    H -- "v1.2 / 2011 / japonesa" --> B["Aplica su parche .bps"]
    B --> V{"¿SHA-1 del resultado<br>= ROM española?"}
    V -- sí --> OUT["ROM traducida<br>(Español).wsc"]
    V -- no --> E4["Error: no se escribe nada"]
```

1. **Comprueba la ROM**: que mida 4 MB y que su huella (SHA-1) sea una de las tres versiones conocidas. Si ya está traducida, lo avisa.
2. **Aplica el parche** que corresponde a esa versión. Dentro van tres parches `.bps` (35-82 KB cada uno), uno por versión.
3. **Verifica el resultado**: la ROM nueva debe ser idéntica, byte a byte, a la ROM española de referencia.
4. **Escribe la ROM nueva**. Si algo falla a mitad, borra el archivo incompleto.

> [!NOTE]
> La ROM original **no se modifica**: siempre se crea un archivo nuevo.

### Mensajes de error

| Mensaje | Qué pasa |
| :------ | :------- |
| «El archivo no es una ROM de WonderSwan Color válida» | El archivo no mide 4 MB: puede estar comprimido o ser de otro juego. |
| «Esta no es una versión reconocida de Makai Toushi SaGa…» | La ROM es de otra versión o está modificada. Usa una de las tres de [Requisitos](#requisitos). |
| «Esta ROM ya está traducida» | Elegiste una ROM ya parcheada. |
| «La ROM de salida no puede ser la misma que la original» | Elige otro nombre o carpeta para la ROM traducida. |

## Parches .bps para usuarios avanzados

En cada [release](https://github.com/saulolo/fflegend-traduccion-esp/releases/latest) también están los parches sueltos, por si no usas Windows o prefieres aplicarlos tú:

| Parche | Se aplica sobre |
| :----- | :-------------- |
| `MakaiToushiSaGa_ES_v1.0_desde_ingles_v1.2.bps` | ROM inglesa v1.2 (`A4308378`) |
| `MakaiToushiSaGa_ES_v1.0_desde_ingles_2011.bps` | ROM inglesa de 2011 (`2F43F929`) |
| `MakaiToushiSaGa_ES_v1.0_desde_japones.bps` | ROM japonesa (`1B6F5F30`) |

- **Floating IPS** (o cualquier programa BPS): aplica el parche que toca a tu ROM y guarda el resultado con otro nombre.
- **Softpatch de RetroArch**: copia el `.bps` junto a la ROM con **el mismo nombre** (`Makai Toushi Sa-Ga.wsc` + `Makai Toushi Sa-Ga.bps`) y abre la ROM. RetroArch aplica el parche en memoria sin tocar el archivo.

## Notas

- Los nombres propios se mantienen como en inglés: `Saul`, `Genbu`, `Seiryu`, `Ashura`, los monstruos y la moneda.
- Algunos objetos legendarios también se quedan en inglés: `Elixir`, `Excalibur`, `Masamune`, `Katana`, `Magnum`, `Bazooka`…
- Si Windows muestra «Windows protegió su PC», no es un virus: es SmartScreen, que avisa de cualquier programa sin firma digital y con pocas descargas. Pulsa **Más información → Ejecutar de todas formas**, o evita el aviso desbloqueando el `.zip` antes de descomprimirlo (paso 2 de [Descarga](#descarga)). Si algún antivirus lo marca como sospechoso, es un falso positivo: el código fuente está en este repositorio.

## 🧪 Invítame una Poción

Esta traducción es gratis y lo seguirá siendo. Nadie te va a pedir GP para jugar.

Eso sí: traducir más de 1.100 textos, meter «Espadón» en 7 casillas, dibujar tildes píxel por píxel en una fuente de 8×8 y ver a Byakko hablar con restos de kana más veces de las que me gustaría admitir dejó a este traductor con el HP en rojo.

Si el parche te sacó una sonrisa y quieres devolverle algo de vida, puedes invitarme un café (o una Poción, que en la Torre sale más cara):

- 🏦 **Desde Colombia:** Bancolombia, cuenta de ahorros n.º `23015881151` (Saul Echeverri)
- 🌎 **Desde otros países:** [paypal.me/sauloloDev](https://paypal.me/sauloloDev)

Es totalmente voluntario. Si no puedes o no quieres, igual eres bienvenido: comparte el parche, reporta errores o simplemente disfruta el juego. Eso también cuenta como XPoción. ❤️

## Para desarrolladores

Este repositorio también contiene las herramientas con las que se hizo la traducción: extracción y compilación de textos, fuente con tildes, gráficos de la intro y el propio parcheador. La guía completa está en **[DESARROLLO.md](DESARROLLO.md)** y las notas técnicas (direcciones, codificación, formatos) en **[CLAUDE.md](CLAUDE.md)**.

<details>
<summary><strong>Estado del proyecto</strong></summary>

- [x] Extracción de textos a `texto.json` (objetos, descripciones, monstruos, diálogos, menús, combate)
- [x] Compilador con inserción *in situ* y verificación
- [x] Fuente del juego con `á é í ó ú ñ ¿ ¡ Á É Ó Ú`
- [x] Intro, título, prólogo y pantalla final de la galería (gráficos)
- [x] Menús, objetos, técnicas y descripciones
- [x] Combate (con tildes)
- [x] Diálogos de los cuatro mundos y del final
- [x] Cofres, inventario lleno y pantalla de comer carne
- [x] Parcheador `.exe` para Windows y parches `.bps`
- [ ] Probar en una WonderSwan Color real
- [ ] Modo ORIGINAL (juego de Game Boy), fuera de alcance por ahora

</details>

<details>
<summary><strong>Estructura del proyecto</strong></summary>

```text
fflegend-traduccion-esp/
├── texto.json            # Todos los textos {off, tipo, en, es}: fuente de verdad
├── lotes/                # Lotes de traducción (NN.json) y glosario_es.json
├── herramientas/         # extraer, aplicar_lote, compilar, tabla, fuente, gráficos…
├── fuente/acentos.txt    # Glifos de las tildes (dibujo # / .)
├── graficos/             # Frases de la intro y glifos del título y la galería
├── parche/               # Parcheador: BPS, interfaz tkinter, build_patch.py, build_exe.bat
├── docs/capturas/        # Imágenes del README
└── specs/                # Especificaciones de cada tarea
```

Detalle de cada ruta en [DESARROLLO.md](DESARROLLO.md#estructura). Las ROMs (`original/`) no están en el repositorio.

</details>

<details>
<summary><strong>Flujo de traducción</strong></summary>

```mermaid
flowchart LR
    ROM["ROM japonesa<br>+ tsaga12.ips"] --> X["extraer.py"]
    X --> TJ["texto.json"]
    L["lotes/NN.json"] --> A["aplicar_lote.py"]
    A --> TJ
    TJ --> C["compilar.py"]
    C --> RM["rom_mod.wsc<br>(pruebas)"]
    TJ --> P["build_patch.py"]
    P --> BPS["3 parches .bps"]
    BPS --> EXE["build_exe.bat<br>MakaiToushiSaGa_Traduccion_ES_v1.0.zip"]
    U["ROM del jugador"] --> EXE
    EXE --> OUT["ROM traducida"]
```

Comandos de cada etapa en [DESARROLLO.md](DESARROLLO.md) y formatos internos en [CLAUDE.md](CLAUDE.md).

</details>

<details>
<summary><strong>Flujo de trabajo (SDD) y commits</strong></summary>

El proyecto sigue *Spec-Driven Development*:

1. Cada tarea se define en `specs/NN-slug.md` (objetivo, alcance, plan, criterios de aceptación).
2. Cuando la spec está **Aprobada**, se implementa paso a paso en la rama `spec-NN-slug`.
3. Se verifican los criterios de aceptación, la spec pasa a **Implementado** y la rama se fusiona en `main`.

Los commits usan un emoji y un tipo, con la spec como referencia:

```text
✨feat(SPEC-10-P3): add CLI patcher that validates the ROM and applies its BPS
```

Tipos: `✨feat`, `🐛fix`, `📝docs`, `♻️refactor`, `💄style`, `🚀build`, `🔧config`, `🧪test`, `⚡️perf`, `👷ci`. Más contexto en [DESARROLLO.md](DESARROLLO.md) y [CLAUDE.md](CLAUDE.md).

</details>

## Autor

<p align="center">
  <img src="parche/logo_saul_redondo.png" width="96" alt="Logo personal de Saul Echeverri"><br>
  <strong>Saul Echeverri Duque (Saulolo)</strong><br>
  <sub>Traductor, desarrollador de software y gamer</sub>
</p>

<p align="center">
  <a href="https://github.com/saulolo"><img src="https://img.shields.io/badge/GitHub-saulolo-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub saulolo"></a>
  <a href="mailto:saulolo@gmail.com"><img src="https://img.shields.io/badge/Correo-saulolo%40gmail.com-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Correo saulolo@gmail.com"></a>
  <a href="https://www.linkedin.com/in/saul-echeverri-duque"><img src="https://img.shields.io/badge/LinkedIn-saul--echeverri--duque-0A66C2?style=flat-square" alt="LinkedIn saul-echeverri-duque"></a>
</p>

¡Hola! Soy Saul 👋. De día escribo código; de noche, cuando el trabajo lo permite, sigo subiendo de nivel en algún RPG. Después de *Final Fantasy II* tocaba volver al origen de la saga SaGa: la torre del primer juego, ahora en WonderSwan Color, y en mi idioma.

Traducir una ROM de 4 MB resultó ser su propia torre: textos sin punteros que no podían crecer ni un byte, nombres de 7 casillas, una fuente de 8×8 en la que hubo que buscar casillas libres para cada tilde, frases de la intro que eran dibujos y diálogos mezclados con el código de los eventos. Cada piso se subió igual que en el trabajo: entendiendo el problema, probando y sin rendirse.

**🎓 Formación**

- Ingeniero de Software (Universidad de Antioquia y SENA, Colombia).

**💼 Trayectoria**

Más de 7 años desarrollando microservicios con Java, Spring Boot y Angular, programando desde 2019:

- [IAS Software](https://www.ias.com.co/): Desarrollador de Software Full Stack
- [Cidenet](https://cidenet.net/): Analista de Desarrollo
- Convertic: Analista de Desarrollo

¿Encontraste un error o tienes una sugerencia? Abre un *issue* en este repositorio. Y si quieres hablar de código o de juegos, escríbeme: las dos conversaciones me gustan igual. 🎮

## Créditos y contacto

- **Square** (hoy Square Enix), por *Makai Toushi SaGa* y *The Final Fantasy Legend*.
- **Tower Reversed**, por la traducción inglesa v1.2 en la que se basa esta.

Traducción al español hecha por [Saul Echeverri](https://github.com/saulolo). Si quieres escribirme:

- GitHub: [github.com/saulolo](https://github.com/saulolo) 🌐
- Correo electrónico: [saulolo@gmail.com](mailto:saulolo@gmail.com) 📧
- LinkedIn: [linkedin.com/in/saul-echeverri-duque](https://www.linkedin.com/in/saul-echeverri-duque/) 💼

## Aviso legal

*Makai Toushi SaGa* es propiedad de Square Enix. Esta es una traducción hecha por un fan y para fans, sin ánimo de lucro y sin relación con Square Enix. No distribuyas ROMs del juego, ni originales ni traducidas.

## Metadatos del documento

| Campo | Valor |
| :---- | :---- |
| Título | Makai Toushi SaGa — Traducción al español |
| Autor | Saul Echeverri (Saulolo) |
| Versión | 1.0 |
| Última actualización | Diciembre de 2026 |
| Notas | Guía técnica en [DESARROLLO.md](DESARROLLO.md). Las capturas del juego están tomadas en RetroArch (Beetle Cygne). |

---

<p align="center">
  Hecho por <strong>Saulolo</strong><br>
  saulolo@gmail.com
</p>

<p align="center">
  <img src="parche/logo_saul_redondo.png" width="48" align="middle" alt="Logo personal de Saul Echeverri">
</p>
