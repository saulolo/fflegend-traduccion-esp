# SPEC 08 — Diálogos de los mundos 1 y 2 y recorte de bytecode

> **Status:** Implementado
> **Depends on:** SPEC 04, SPEC 05, SPEC 07
> **Date:** 2026-11-30
> **Objective:** Limpiar el bytecode que queda pegado al texto de los diálogos y traducir todos los diálogos pendientes del mundo 1 (Genbu) y del mundo 2 (océano, Seiryu) en el lote 05.

## Por qué existe

- Tras la SPEC 07 quedan 201 de 255 entradas `dialogo` sin traducir. El lote 01 cubrió parte del primer mundo (`0x354AAD`-`0x355400` y `0x35C133`-`0x35D600`).
- Muchas entradas de `dialogos-1` empiezan o terminan con bytecode de eventos que `recortar_dialogo` no separa porque sus bytes caen en el rango de glifos: `P ,:{ee}c{ee}g{6F}{ee}L CSeiry{6B} is living in…`, `…the Hero's Statue.{11}G`. Traducir encima de eso obliga a copiar el prefijo a mano y es fácil romper un evento.
- El orden de las cadenas en la ROM sigue al del juego, así que los diálogos se pueden traducir por mundo.

## Hallazgos previos

- `11 30 xx` aparece como comando de 3 bytes al final de muchos textos (`…seawater.` `11 30 B1` `00`); su `30` se decodifica como `G` y por eso sale `{11}G`.
- `14` va antes de casi todos los textos con hablante (`{14}Genbu:`, `{14}This way!`, `Gd{1A}{14}Seiry{6B}:`).
- En el prefijo aparecen pares `22 xx` (`22 39`, `22 50`, `22 54`) y bytes sueltos que se decodifican como letras (`2C` = `C` antes de `Seiry{6B}`).
- Reparto provisional por mundo (confirmado y ajustado en el paso 3, ver «Límites de los mundos 1 y 2»):

| Mundo | `dialogos-1` | `dialogos-2` |
|---|---|---|
| 1 (Genbu): resto | — | `0x35D600`-`0x35D750` (`Sword Castle…`, Genbu jefe, `Four devils rule this world.`…) |
| 2 (océano, Seiryu, AirSeed, Rey Dragón) | `0x355400`-`0x355817` | `0x35D750`-`0x35DC38` |
| 3 (cielo, Byakko) en adelante | desde `0x355817` | desde `0x35DC38` |

## Reglas del censo (paso 1)

`python herramientas/censo_bytecode.py [--desde --hasta] [--detalle]`: 414 cadenas en `dialogos-1`/`dialogos-2`, 149 sin texto real (solo bytecode o kana sueltos). El censo separa prefijo y sufijo con una heurística de palabras (no la del extractor) y estima el largo de cada comando releyendo el bytecode con los largos supuestos hasta que no cambian (acierto: tras el comando viene otro byte `< 0x20` o el final).

| Byte | Largo | Evidencia |
|---|---|---|
| `01` | 3 | 388/393 aciertos con L3 (`01 09 16` tras `Blue Orb`, `16 08 01 22 02 16 08 01 22 03…`) |
| `02` | 3 | 49/49 con L3 (`a rock` `02 09 0D`, `02 0F 02`, `02 06 DB` antes de `{14}`) |
| `11` | 3 | 164/166 con L3 (`…seawater.` `11 30 B1`, `11 08 05`) |
| `13` | 2; `13 01` y `13 11`: 4 | `13 0E` (200), `13 15` (96) de 2 B; `13 01 xx yy` (23: `13 01 08 87 14`) y `13 11 30 xx` (13: `{13 11}G5` al final) |
| `14` | 1 | 47/62 con L1; va antes del texto con hablante (`{14}Genbu:`, `{14}This way!`) |
| `16` | 2 | 72/72 con L2 |
| `19` | 2 | `{NOMBRE:xx}` (en el censo sale L1 porque el argumento `00` corta la cadena) |
| `1A` | 1 | 44/44 con L1 |

Los demás bytes `< 0x20` salen pocas veces o solo como argumento: siguen como bytes sueltos (1 B).

Reglas para `recortar_dialogo` (modo `dialogo`), en este orden:

1. **`INICIOS_TEXTO`**: si el inicio de la cadena está en la lista, el texto empieza en el offset anotado (restos de kana del japonés sin código de control que los separe: `P ,:{ee}c…L CSeiry{6B}`, `OImmerse`).
2. **Comandos**: la cadena se lee por comandos con los largos de la tabla (`COMANDOS_DIALOGO`, `COMANDOS_13`); sus argumentos no cuentan como glifos. Así el sufijo `11 30 xx` (`{11}G`) y `02 09 0D` quedan fuera.
3. **`14`**: si hay un comando `14` antes de la primera palabra (3 letras seguidas o `{NOMBRE:xx}`), el texto empieza después del último de ellos (`Gd{1A}{14}Seiry{6B}:` → `Seiry{6B}:`).
4. Después, el recorte actual: el texto empieza y termina en un glifo, espacio, `{BR}`, `{ESPERA}` o `{NOMBRE:xx}`.

Otros hallazgos del censo (no se tocan en esta spec):

- `19 00` (`{NOMBRE:00}`): su argumento `00` corta la cadena. Por eso hay entradas que acaban en `{19}` (fuera de la entrada) y la siguiente empieza por `: …` (`0x354FA3`, `0x35D462`). Se traducen tal cual, cada trozo por separado.
- Los prefijos de `dialogos-1` son en su mayoría restos de kana japoneses (decodifican como letras sueltas: `OJ{ee}P`, `EThe`); los de `dialogos-2` son relleno `FF` + comandos.

## Límites de los mundos 1 y 2 (paso 3)

Fijados por contenido sobre las entradas recortadas. El orden de las cadenas sigue al del juego en los dos bloques.

| Mundo | `dialogos-1` | `dialogos-2` | Primera / última entrada |
|---|---|---|---|
| 1 (Continente, reyes, Genbu) | `0x354AAD`-`0x355418` | `0x35C100`-`0x35D750` | `{NOMBRE:02}: Dead.` … `I have brothers in a town…` (`0x3553D8`); `If you lose all your hearts…` … `The pain, the suffering…` (`0x35D720`) |
| 2 (océano, AirSeed, Seiryu, Rey Dragón) | `0x355418`-`0x355817` | `0x35D750`-`0x35DC38` | `The AirSeed extracts…` (`0x355423`) … `Seiryu: Who stole my orb?` (`0x3557EC`); `I saw an island sailing…` (`0x35D750`) … `XPotion` (`0x35DC14`) |
| 3 en adelante | desde `0x355817` (`Statue: The flow of time…`, piso de la torre) | desde `0x35DC38` (`There's a greater devil…`) | — |

- Decisión del usuario (2026-11-30): las 16 entradas del mundo 1 traducidas en el lote 01 con restos de kana copiados en el `es` (`OJ{ee}P There's…`, `ZBHey!`, `LKWhen…`, `RFew ships…`) también van a `INICIOS_TEXTO`. Su `es` migra sin el prefijo y la ROM compilada no cambia (CRC32 `54682072` antes y después).
- `INICIOS_TEXTO` queda con 22 cadenas: 16 del mundo 1, 4 del mundo 2 y 2 excepciones de la regla de comandos (`0x354DF5` `Thank you…`, `0x3559BE` `Betray m`, donde `01 xx yy` se comería la primera letra).

Excepciones anotadas (entradas `dialogo` de estos rangos que siguen empezando o acabando con algo que no es texto):

| `off` | `en` | Motivo |
|---|---|---|
| `0x354CFF`, `0x355107` | `j{ee}a{BR}VLH…`, `,?uK CaFnC` | Solo restos de kana, sin inglés (ya anotadas en el lote 01). No se traducen. |
| `0x35550D`, `0x3555E2` | ` L{dl}G!…SSSS`, `A{27}I{BR}ZULG…` | Solo restos de kana. No se traducen. |
| `0x35DC14` | `XPotion` | Mensaje de objeto obtenido (`01 0A 01 14` + `41` + nombre). El `41` (`X`) va siempre tras el `14` de estos mensajes (como `0E` antes de `I.C. Board`): probablemente un icono. Se conserva en el `es`. |
| `0x354FA3`, `0x354FBA`, `0x35D462`, `0x35D4D8` | `: The king!`… | Empiezan por `: ` porque el `00` de `{NOMBRE:00}` corta la cadena (hallazgo del paso 1). Es texto real. |

## Lote 05 (paso 5)

`lotes/05.json` (64 entradas, referencia en `lotes/05.ref.json`): 41 traducidas (39 `dialogo` + 2 `dudoso` legibles), 23 vacías con motivo. `aplicar_lote.py` sin errores; 13 avisos revisados:

- Glosario esperado: `AirSeed`/`Blue Orb`/`Red Orb` abreviados en los mensajes de objeto (abajo); `Semilla{BR}de aire` partido por el salto; `Dragon Palace` (lugar, en inglés) contiene `Dragon`; `Sword Castle` (lugar) contiene `Sword` y `Castle`.
- Líneas largas en `0x35579F` y `0x35D64F`: cuentan el relleno y el bytecode antes del cambio de caja (`{13 15}`/`{13 01}`), no se ven. `0x35D9D0` usa 24 tiles, como otras líneas del original (`0x35D600`, `0x35DA20`).
- `0x355667` y `0x35DB4E`: `dudoso` legibles (`, you`, `: Aah!`), traducidos.

Decisiones:

- **Sí (usuario, 2026-11-30):** en los mensajes de objeto obtenido (nombre en un tramo fijo, seguido de ` obtenido.`) se abrevia ya, justo al tamaño: `AirSeed` → `SemAire`, `Blue Orb` → `OrbeAzul`, `Red Orb` → `OrbRojo`, `XPotion` → `XPoción`. La spec de objetos las alinea con el inventario.
- Acertijo del anciano: la frase compartida `Oh! {NOMBRE:00}` + `, you` (`0x355667`) + final (`0x355674`, `0x35DA91`, `0x35DAB9`, `0x35DAE1`) se traduce como `¡Oh! {nombre}, con` + `una roca.` / `el arma Seiryūtō` / `una aguja de oro.` / `las manos vacías.…` para que el mismo `, con` sirva con los cuatro finales.
- `0x35D8C0` (`…del pobre Rey Dragón`) y `0x35DA91` (`…Seiry{6B}t`) miden exactamente lo mismo que el inglés: los sigue texto que queda en la ROM (`‥‥` y `ō`) y un relleno con espacios se vería en medio.
- Los controles internos (`0x355693`, `0x35579F`, `0x35D64F`) quedan en el mismo byte que en el inglés (relleno con espacios antes de cada uno).

Ampliación (paso 8, usuario, 2026-11-30), también en `lotes/05.json` (237 entradas en total, 214 traducidas):

| Qué | `en` → `es` |
|---|---|
| Objetos (7 tiles) | `Str.-Up` → `Fuerza`, `Ag{il}.-Up` → `Ag{il}{id}ad` (ligaduras de menú; no hay glifo `+`), `Longsw{d.}` → `Espadón`, `Ba{tt}{le}axe` → `Segur` (hacha grande; `Axe` ya es otro objeto), `Rapier` → `Estoque`. `HP200` igual. |
| Descripciones (26 tiles) | `Sube Fuerza a un humano`, `Sube Agilidad a un humano`, `Humano: 5-20 HP{2C}máx.200`, `Espada de combate`, `Hacha de combate`, `Espada larga y fina` |
| Menú de tienda | `B`/`S`/`E` → `C`/`V`/`S` (comprar, vender, salir) |
| Sello de la torre | color (`A black`, `A blue`, `A white`, `A red`, `A fourfold`) + ` seal protects{BR}the door.` → `  Negro`/`  Azul`/` Blanco`/` Rojo`/` Cuádruple` + ` es el sello{BR}del portal.`; `{NOMBRE:02}: ¡El sello{BR}cedió!` |

- El color es un tramo fijo seguido del final compartido: el `es` mide justo lo del inglés con el relleno **delante** (sangría), para que no quede un doble espacio en medio de la frase.
- **Combate** (usuario, 2026-12-01): regiones nuevas en `REGIONES` (`extraer.py`): `combate` (`0x32B503`-`0x32B85F`, 55 mensajes de batalla, codificación `original`), `combate-menu` (`0x32EC8C`-`0x32EC9A`, `Fight`/`Run`) y `combate-objetos` (`0x381961`-`0x3819CE`, `EMPTY` de las fichas y avisos de objetos, codificación menú). Son los del modo ORIGINAL (el juego normal usa `combate-v12`, abajo); `combate-objetos` sí es común.
  - El combate pinta con la fuente de menú (VRAM `0x100`-`0x1FF` idéntica), pero la conversión `original` → tile no está localizada (no hay tabla en la ROM): sin tildes ni `ñ` (se translitera, como el banco `0x33`). Se eligieron palabras que no las necesitan: `damage` → `puntos`, `No damage!` → `¡Ileso!`, `has died` → `muere`.
  - Los huecos (`{2D}` actor, `{2E}` objetivo, `{2F}` arma u objeto, `{30}`, `{31}` cifra, `{38}`/`{39}` nombres) quedan fuera de la entrada o en el mismo orden: la frase española sigue al inglés (`{2D} ataca` / `{2E} con` / `{2F}!` / `{2E}/{31} puntos`).
  - `Fight`/`Run` → `Pega`/`Huir` (8 letras para las dos; `Lucha`/`Huir` no cabe). `EMPTY` → `Vacío`. Los nombres de monstruos siguen en inglés (regla del proyecto).
  - **El juego normal no usa esos mensajes** (la captura seguía en inglés): los suyos están en `0x385010`-`0x385D60` como palabras de 16 bits (tile de menú × 2, fin `FF FF`, ranuras alineadas a 16 B). Se localizaron con un save state del combate (`original/states/combate_mensaje.state`) y el parche v1.2 (registros IPS en `0x385000`+). Región `combate-v12`, modo nuevo `palabra` en `tabla.py`; 91 piezas traducidas **con acentos**. Los mensajes del banco `0x32` quedan para el modo ORIGINAL.
  - Las piezas se unen a nombres y cifras: `Saul` + ` ataca a ` + `Goblin` / `con ` + `Estoque` + `!`; `Goblin/10` + ` daño`. Con `relleno_fin`, lo que sobra se rellena con `FF FF` (si fuera con espacios quedaría `con  Estoque`).
  - `{49}` es la ligadura `'s`: `'s team wins!!` → ` y cía. ganan!!`, `'s` + `body is unusual` → ` tiene` + `un cuerpo raro`, `'s ` + `meat found` → ` deja ` + `carne`.
  - La tabla abreviada de `0x383010` (`atk.`, `dmg.`, empaquetada, sin relleno) no se vio en pantalla: queda sin extraer.
  - `0x32B5B8` empieza con un resto (`Z UVeLUF`) que se conserva tal cual delante de ` responde{BR}con {30}!`.
- `longsword` pasa a `espadón` en el glosario y en el acertijo (`0x35D9D0`: `2 espadones, 3 yelmos de oro y 4 pociones`), igual que el objeto.

Sin traducir (con motivo):

| `off` | Motivo |
|---|---|
| `0x354CFF`, `0x355107`, `0x35550D`, `0x3555E2` (`dialogo`) | Solo restos de kana, sin inglés (ver «Límites»). |
| `0x354B60`, `0x354B99`, `0x354BA0`, `0x354E4B`, `0x354F87`, `0x354F97`, `0x35505B`, `0x355154`, `0x3551F4`, `0x3552C0`, `0x355333`, `0x355386`, `0x355418`, `0x3554A6`, `0x355561`, `0x35566D`, `0x355715`, `0x35D645`, `0x35DBA8` (`dudoso`) | Bytecode o restos de kana sin texto legible (`X.`, `F`, `Eg!N`, `kU`…). |

## Alcance

**Dentro:**

- Censo del bytecode que rodea el texto de los diálogos: script `herramientas/censo_bytecode.py`, que agrupa los prefijos y sufijos recortados y propone longitudes de comando.
- Recorte mejorado **solo en modo `dialogo`** (`dialogos-1`, `dialogos-2`):
  - reglas por código de control (longitud de cada comando, texto tras `{14}`, sufijo `11 30 xx`);
  - una lista manual `INICIOS_TEXTO` para los casos que las reglas no resuelvan.
- Re-extracción con migración de los `es` existentes: prefijo, como hoy, y también sufijo recortado. Sin huérfanos.
- Límites exactos de los mundos 1 y 2 fijados por contenido (lugares, personajes) y anotados en esta spec.
- **Lote 05**: todos los `dialogo` pendientes del resto del mundo 1 y del mundo 2, más los `dudoso` de esos rangos con texto legible, revisados uno a uno.
- Glosario: nombres de objetos que salen en esos diálogos (`AirSeed`, `longsword`, `gold helm`…), traducidos, y términos nuevos de los mundos 1 y 2.
- Pruebas `unittest`, prueba en RetroArch con una lista de diálogos clave y documentación.
- **Ampliación (usuario, 2026-11-30): tienda del mundo 1.** Lo que sigue en inglés en las capturas de la tienda de objetos y la armería: los nombres `Str.-Up`, `Agil.-Up`, `Longswd.`, `Battleaxe`, `Rapier` (`HP200` queda igual), sus descripciones (`Raise a human's Str.`, `Combat-style sword`…) y el menú `B`/`S`/`E` (comprar, vender, salir). Además, el mensaje del sello en la puerta de la torre (`A black seal protects the door.`, `0x35FC06`-`0x35FC56`, y `The seal is broken!`, `0x35FC80`). Además (2026-12-01), el combate: mensajes de batalla, `Fight`/`Run` y `EMPTY`. El resto de objetos y descripciones sigue para la spec de objetos.

**Fuera de alcance:**

- Diálogos de los mundos 3 en adelante, torre, Ashura y final (specs siguientes).
- Banco `0x33` (modo `ORIGINAL`): ni recorte nuevo ni traducción.
- Nombres de objetos en la región `objetos`: solo se fija su traducción en el glosario, salvo la ampliación de la tienda (abajo).
- Ligaduras dentro de los diálogos.
- Reubicar texto o localizar punteros: lo que no quepa se condensa.
- Entender el intérprete de eventos más allá de lo necesario para recortar.

## Modelo de datos

```python
# herramientas/tabla.py: longitudes de comando del bytecode de diálogo (del censo, paso 1)
COMANDOS_DIALOGO = {0x11: 3, 0x13: 2, 0x19: 2, 0x14: 1, ...}   # byte -> largo total

# herramientas/extraer.py: excepciones revisadas a mano (paso 2)
INICIOS_TEXTO = {0x355463: 0x355471, ...}   # inicio de cadena (tras el 00) -> primer byte de texto
```

- `recortar_dialogo(datos, modo)` conserva su firma. En modo `dialogo` aplica:
  1. `INICIOS_TEXTO`;
  2. las reglas de `COMANDOS_DIALOGO`;
  3. el recorte actual.
  
  En modo `original` no cambia.
- `texto.json` mantiene el formato `{off, tipo, en, es}`. Los `off` que se muevan conservan su `es` por migración (aviso `MIGRADA`).
- `lotes/05.json` (`{off: es}`) y entradas nuevas en `lotes/glosario_es.json`.

## Plan de implementación

1. **Censo de bytecode**:
   - `herramientas/censo_bytecode.py` lista, para cada entrada de `dialogos-1`/`dialogos-2`, el prefijo y el sufijo en hex hasta el primer y el último texto real, agrupados por patrón y con su frecuencia.
   - Con eso se fija `COMANDOS_DIALOGO` en `tabla.py` y se anotan las reglas en esta spec.
2. **Recorte mejorado**:
   - Las reglas y `INICIOS_TEXTO` en `recortar_dialogo` (solo modo `dialogo`).
   - Migración del sufijo en `fusionar`.
   - Re-extraer: `verificar` pasa, los `es` de los lotes 01, 04 y de prueba se conservan (0 huérfanos) y las entradas de `original` no cambian.
   - Pruebas.
3. **Límites de los mundos 1 y 2**: leer las entradas recortadas, fijar los rangos exactos y anotarlos en esta spec y en `CLAUDE.md`.
4. **Glosario**: objetos y términos de los mundos 1 y 2. Los nombres propios (personajes, lugares, monstruos) se quedan en inglés.
5. **Lote 05**:
   - `pendientes.py --tipo dialogo` y `--tipo dudoso` en los rangos del paso 3.
   - Traducir: condensar si no cabe; como último recurso, sin `¿`/`¡` en esa entrada.
   - `aplicar_lote.py lotes/05.json` sin errores y con los avisos revisados.
   - Los `dudoso` y los `dialogo` sin texto legible que no se traduzcan se anotan con su motivo.
6. **Compilar y probar en RetroArch** la lista de diálogos clave (abajo); corregir lo que se corte o se vea mal.
7. **Documentación**: `CLAUDE.md` (recorte, `COMANDOS_DIALOGO`, `INICIOS_TEXTO`, rangos por mundo, lote 05, conteos) y decisiones finales en esta spec.
8. **Ampliación: tienda y sello de la torre** (usuario, 2026-11-30): los objetos de las capturas, sus 6 descripciones, `B`/`S`/`E` los 7 trozos del sello y el combate (3 regiones nuevas) en `lotes/05.json`; nombres al glosario; compilar, probar en RetroArch y documentar.

Diálogos clave para RetroArch (`off` recortados, paso 3):

| Mundo | Diálogo |
|---|---|
| 1 | `Sword Castle is in the south-western mountains.` (`0x35D600`) |
| 1 | Genbu jefe: `Genbu: So, another fool has collected the three items!` (`0x35D64F`) |
| 1 | `Four devils rule this world.` (`0x35D700`) |
| 2 | `The AirSeed extracts oxygen when it's immersed in seawater.` (`0x355423`) |
| 2 | `Seiryu is living in the underwater Dragon Palace…` (`0x355470`) |
| 2 | Acertijos: `Riddle me this:` (`0x35556A`), `What costs as much as 2 longswords…` (`0x35D9D0`), `What is small when found near the sea…` (`0x35DA20`) |
| 2 | `You can breathe even underwater, thanks to the AirSeed.` (`0x355758`) |
| 2 | Seiryu: `Who stole my orb?` (`0x3557EC`) y `This isn't the right one! It's a replica!!` (`0x35DBB1`) |
| 2 | `Seiryu has driven the Dragon King into exile.` (`0x35D778`) |

## Criterios de aceptación

- [x] `herramientas/censo_bytecode.py` existe y sus reglas están anotadas en esta spec y en `COMANDOS_DIALOGO`.
- [x] `python herramientas/extraer.py` pasa `verificar`, conserva todos los `es` previos (0 huérfanos) y no cambia ninguna entrada de la región `original`.
- [x] En los rangos de los mundos 1 y 2, ninguna entrada `dialogo` empieza ni termina con bytecode que se lea como letras (`{11}G`, `P ,:{ee}…`), salvo las anotadas con su motivo.
- [x] Las pruebas cubren las reglas de recorte, `INICIOS_TEXTO` y la migración de prefijo y sufijo.
- [x] Los rangos exactos de los mundos 1 y 2 están anotados en esta spec y en `CLAUDE.md`.
- [x] `lotes/05.json` se aplica sin errores. Todo `dialogo` de esos rangos tiene `es` o un motivo anotado, y los `dudoso` legibles están revisados.
- [x] El glosario incluye los objetos y términos de los diálogos de los mundos 1 y 2.
- [x] En RetroArch, los diálogos clave de la tabla se ven en español, sin cortes ni bytecode visible.
- [x] `--sin-acentos` sigue generando una ROM válida.
- [x] `python -m unittest discover herramientas` pasa.
- [x] En RetroArch, la tienda de objetos y la armería del mundo 1 muestran en español los objetos, sus descripciones y el menú `C`/`V`/`S`; el sello de la torre sale en español (`Negro es el sello del portal.`); en combate, `Vacío` y los mensajes del juego (`Saul ataca a Goblin` / `con Estoque!`, `Goblin/10 daño`). (`Pega`/`Huir` es del banco `0x32`, modo ORIGINAL: sin comprobar en pantalla.)

## Decisiones

- **Sí (usuario, 2026-11-30):** SPEC 08 = resto del mundo 1 + mundo 2. Cada spec siguiente toma uno o dos mundos.
- **Sí (usuario, 2026-11-30):** el bytecode pegado al texto se resuelve mejorando el recorte (reglas del censo + lista manual `INICIOS_TEXTO`), no copiando prefijos a mano en los lotes.
- **Sí (usuario, 2026-11-30):** el recorte nuevo solo se aplica en modo `dialogo`; el banco `0x33` no cambia.
- **Sí (usuario, 2026-11-30):** para que el español quepa se condensa la frase y, como último recurso, se quitan `¿`/`¡` en esa entrada (las tildes no ahorran bytes). **No** se usan ligaduras en los diálogos.
- **Sí (usuario, 2026-11-30):** los `dudoso` con texto legible de esos rangos se traducen, revisados uno a uno.
- **Sí (usuario, 2026-11-30):** los nombres de objetos que salen en los diálogos se traducen y van al glosario. La futura spec de objetos los sigue (abreviados si no caben en 7 tiles).
- **Sí (usuario, 2026-11-30):** la verificación en RetroArch es una lista de diálogos clave, con states guardados en `original/states/`.
- **Sí:** los límites de cada mundo se fijan por contenido (lugares, personajes), no por bloques fijos de offsets.
- **No:** reubicar texto ni buscar punteros (fuera de alcance; ver SPEC 02).
- **Sí (usuario, 2026-11-30):** el mundo 1 se limpia entero: las 16 entradas del lote 01 con restos de kana copiados van a `INICIOS_TEXTO` (ver «Límites»).
- **Sí (usuario, 2026-11-30):** nombres en los mensajes de objeto obtenido abreviados justo al tamaño (`SemAire`, `OrbeAzul`, `OrbRojo`, `XPoción`).
- **Sí:** `COMANDOS_13` aparte de `COMANDOS_DIALOGO` (`13 01` y `13 11` miden 4 B; el resto de `13 xx`, 2 B). `recortar_dialogo` gana un argumento opcional `off` para consultar `INICIOS_TEXTO`; las llamadas sin él funcionan igual.
- **Sí:** `lotes/01.json`, `lotes/01.ref.json` y `lotes/04.json` se actualizan al recorte nuevo (24 + 1 entradas con `off` y `es` migrados, igual que en `texto.json`), para que se puedan volver a aplicar. Aplicar los lotes 01-05 deja `texto.json` igual.
- Verificación en RetroArch (paso 6, usuario, 2026-11-30): los diálogos clave de la tabla se ven bien, sin cortes ni bytecode.

## Riesgos

| Riesgo | Mitigación |
|---|---|
| Una regla recorta texto real (un `C` o un `G` que sí se muestra) | Censo antes de las reglas; revisar en el paso 2 el diff de `texto.json` (`en` que cambian) y usar `INICIOS_TEXTO` para las excepciones; diálogos clave en RetroArch. |
| La migración pierde un `es` de los lotes 01/04 | Criterio de 0 huérfanos; la migración de sufijo solo quita lo que coincide exactamente con lo recortado. |
| El español no cabe en muchas entradas largas | Condensar; quitar `¿`/`¡` como último recurso; las que no queden bien se anotan. |
| Los bytes de control internos se desplazan | `aplicar_lote.py` ya exige las mismas etiquetas fijas en el mismo orden; se rellena con espacios antes de cada control para mantener su offset. |
| Un nombre de objeto traducido aquí no cabe luego en 7 tiles | El glosario guarda el nombre completo; la spec de objetos decide la abreviatura. |
