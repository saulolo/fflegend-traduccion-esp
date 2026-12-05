"""Aplica lotes de traducción (`lotes/NN.json`, `{off: es}`) a `texto.json`.

Valida cada entrada antes de escribir; con un solo error no se toca `texto.json`.

Uso (desde la raíz del proyecto):
    python herramientas/aplicar_lote.py lotes/01.json [lotes/02.json ...]
"""

import argparse
import json
import re
import sys
from pathlib import Path

from compilar import codificar_es, quitar_acentos, validar_entrada
from extraer import (RUTA_TEXTO, a_json, consola_utf8, crece, fmt_off, largo_original, leer_json,
                     region_de_off)
from tabla import codificar, decodificar

RUTA_GLOSARIO = Path("lotes/glosario_es.json")

_ETIQUETA = re.compile(r"\{([^{}]*)\}")
# Líneas de diálogo: las separan el salto y la caja nueva.
_FIN_DE_LINEA = re.compile(r"\{BR\}|\{ESPERA\}")
# Con --sin-acentos `¿¡` desaparecen; se valida con `?!` para que la entrada también
# quepa y codifique en esa compilación.
_PEOR_CASO = str.maketrans("¿¡", "?!")
# Modos con bytecode de eventos dentro del texto (controles fijos, líneas de caja).
MODOS_CON_CONTROLES = ("dialogo", "original")


def leer_mapa(ruta: Path) -> dict[str, str]:
    """Objeto JSON `{clave: texto}` de `ruta`. ValueError si no lo es."""
    try:
        crudo = ruta.read_bytes()
        # `> lotes/NN.json` en PowerShell escribe con BOM (UTF-16 o UTF-8).
        codif = "utf-16" if crudo[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
        datos = json.loads(crudo.decode(codif))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as err:
        raise ValueError(f"{ruta}: no se pudo leer: {err}") from err
    if not isinstance(datos, dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in datos.items()):
        raise ValueError(f"{ruta}: se esperaba un objeto {{texto: texto}}")
    return datos


def normalizar_off(off: str) -> str:
    """`0x394be0` -> `0x394BE0` (formato de `texto.json`). Si no es hex, lo deja igual."""
    try:
        return fmt_off(int(off, 16))
    except ValueError:
        return off


def leer_lote(ruta: Path) -> dict[str, str]:
    """Lote `{off: es}` con los `off` normalizados. ValueError si está mal formado."""
    lote: dict[str, str] = {}
    for off, es in leer_mapa(ruta).items():
        clave = normalizar_off(off)
        if clave in lote:
            raise ValueError(f"{ruta}: off repetido {clave}")
        lote[clave] = es
    return lote


def leer_glosario(ruta: Path = RUTA_GLOSARIO) -> dict[str, str]:
    """Glosario `{en: es}`, o {} si no existe."""
    return leer_mapa(ruta) if ruta.is_file() else {}


def etiquetas_fijas(texto: str, modo: str) -> list[str]:
    """Etiquetas que el `es` debe conservar en el mismo orden (diálogo y `original`).

    Fijas: `{ESPERA}`, `{NOMBRE:xx}`, `{13 xx}`, hex `< 0x20` y `{FF}`.
    Libres: `{BR}` y el resto de hex (ligaduras, iconos).
    """
    if modo not in MODOS_CON_CONTROLES:
        return []
    fijas = []
    for m in _ETIQUETA.finditer(texto):
        contenido = m.group(1)
        if contenido == "ESPERA" or contenido.startswith("NOMBRE:"):
            fijas.append(m.group(0))
            continue
        tokens = contenido.split(" ")
        if all(re.fullmatch(r"[0-9A-F]{2}", t) for t in tokens):
            primero = int(tokens[0], 16)
            if primero < 0x20 or primero == 0xFF:
                fijas.append(m.group(0))
    return fijas


def canonico(texto: str, modo: str) -> str:
    """Texto con las etiquetas en su forma canónica (`{13 0E}` -> `{ESPERA}`). ValueError si no codifica."""
    return decodificar(codificar(texto, modo), modo)


def lineas_dialogo(texto: str, modo: str) -> list[int]:
    """Bytes de cada línea de diálogo (separadas por `{BR}` / `{ESPERA}`)."""
    return [len(codificar(linea, modo)) for linea in _FIN_DE_LINEA.split(texto)]


def _quitar_etiquetas(texto: str) -> str:
    return _ETIQUETA.sub("|", texto)


def validar_lote(lote: dict[str, str], entradas: dict[str, dict], glosario: dict[str, str]
                 ) -> tuple[list[str], list[str]]:
    """(errores, avisos), cada uno `off: mensaje`. `entradas` indexadas por `off`.

    Los `es` vacíos se ignoran (plantilla de `pendientes.py` sin traducir).
    """
    errores: list[str] = []
    avisos: list[str] = []
    for off, es in lote.items():
        if not es:
            continue
        entrada = entradas.get(off)
        if entrada is None:
            errores.append(f"{off}: no existe en {RUTA_TEXTO}")
            continue
        modo = region_de_off(int(off, 16))["modo"]
        # Codifica y cabe con los glifos de acentos y también con --sin-acentos.
        peor = es.translate(_PEOR_CASO)
        error = (validar_entrada({**entrada, "es": es})
                 or validar_entrada({**entrada, "es": peor}, sin_acentos=True))
        if error:
            errores.append(f"{off}: {error}")
            continue
        peor_sin_acentos = canonico(quitar_acentos(peor), modo)
        en = canonico(entrada["en"], modo)
        fijas_en = etiquetas_fijas(en, modo)
        fijas_es = etiquetas_fijas(peor_sin_acentos, modo)
        if fijas_en != fijas_es:
            errores.append(f"{off}: etiquetas de control alteradas "
                           f"(en {' '.join(fijas_en) or '-'}, es {' '.join(fijas_es) or '-'})")
            continue
        if entrada.get("tipo") == "dudoso":
            avisos.append(f"{off}: entrada 'dudoso' (posible código)")
        if crece(region_de_off(int(off, 16))):
            tiles_es = len(codificar_es({**entrada, "es": es}, sin_acentos=False))
            tiles_en = largo_original(entrada)
            if tiles_es > tiles_en:
                avisos.append(f"{off}: ocupa {tiles_es} tiles, el inglés {tiles_en} "
                              f"(comprobar en el emulador que no se sale de la ventana)")
        if modo in MODOS_CON_CONTROLES:
            max_en = max(lineas_dialogo(en, modo))
            max_es = max(lineas_dialogo(peor_sin_acentos, modo))
            if max_es > max_en:
                avisos.append(f"{off}: línea de {max_es} bytes, la más larga del original "
                              f"tiene {max_en} (la caja podría cortarla)")
        en_plano = _quitar_etiquetas(entrada["en"])
        for termino, traduccion in glosario.items():
            if (re.search(rf"\b{re.escape(termino)}\b", en_plano)
                    and traduccion.casefold() not in es.casefold()):
                avisos.append(f"{off}: glosario: '{termino}' -> '{traduccion}' no aparece en el 'es'")
        previo = entrada.get("es", "")
        if previo and previo != es:
            avisos.append(f"{off}: sobrescribe {previo!r} -> {es!r}")
    return errores, avisos


def aplicar(lote: dict[str, str], entradas: list[dict]) -> list[dict]:
    """Copia de `entradas` con los `es` no vacíos del lote puestos en su `off`."""
    return [{**e, "es": lote[e["off"]]} if lote.get(e["off"]) else e for e in entradas]


def resumen(lote: dict[str, str], entradas: dict[str, dict]) -> dict[str, int]:
    """Cuenta por resultado: nuevas, sobrescritas, sin cambios y vacías (omitidas)."""
    cuenta = {"nuevas": 0, "sobrescritas": 0, "sin cambios": 0, "vacías": 0}
    for off, es in lote.items():
        previo = entradas.get(off, {}).get("es", "")
        if not es:
            cuenta["vacías"] += 1
        elif previo == es:
            cuenta["sin cambios"] += 1
        elif previo:
            cuenta["sobrescritas"] += 1
        else:
            cuenta["nuevas"] += 1
    return cuenta


def _por_off(mensajes: list[str]) -> list[str]:
    """Mensajes `off: ...` ordenados por `off` (orden estable dentro de cada `off`)."""
    return sorted(mensajes, key=lambda m: m.split(":", 1)[0])


def main(argv: list[str] | None = None) -> int:
    consola_utf8()
    parser = argparse.ArgumentParser(description="Aplica lotes {off: es} a texto.json.")
    parser.add_argument("lotes", nargs="+", type=Path, help="lotes/NN.json")
    args = parser.parse_args(argv)
    try:
        entradas = leer_json(RUTA_TEXTO)
        glosario = leer_glosario(RUTA_GLOSARIO)
        lote: dict[str, str] = {}
        for ruta in args.lotes:
            for off, es in leer_lote(ruta).items():
                if off in lote and es and lote[off] and lote[off] != es:
                    raise ValueError(f"{ruta}: {off} ya tiene otro 'es' en un lote anterior")
                if es or off not in lote:
                    lote[off] = es
    except ValueError as err:
        print(f"ERROR: {err}", file=sys.stderr)
        print(f"No se modificó {RUTA_TEXTO}.", file=sys.stderr)
        return 1
    if not entradas:
        print(f"ERROR: {RUTA_TEXTO} no existe o está vacío.", file=sys.stderr)
        return 1
    por_off = {e["off"]: e for e in entradas}
    errores, avisos = validar_lote(lote, por_off, glosario)
    for aviso in _por_off(avisos):
        print(f"AVISO: {aviso}", file=sys.stderr)
    for err in _por_off(errores):
        print(f"ERROR: {err}", file=sys.stderr)
    con_es = sum(1 for es in lote.values() if es)
    if errores:
        offs = {e.split(":", 1)[0] for e in errores}
        print(f"{len(errores)} errores en {len(offs)} de {con_es} entradas. "
              f"No se modificó {RUTA_TEXTO}.", file=sys.stderr)
        return 1
    cuenta = resumen(lote, por_off)
    RUTA_TEXTO.write_text(a_json(aplicar(lote, entradas)), encoding="utf-8")
    print(f"{RUTA_TEXTO}: {cuenta['nuevas']} aplicadas, {cuenta['sobrescritas']} sobrescritas, "
          f"{cuenta['sin cambios']} sin cambios, {cuenta['vacías']} vacías omitidas; "
          f"{len(avisos)} avisos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
