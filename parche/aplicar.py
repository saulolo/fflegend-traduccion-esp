"""Aplica la traducción a la ROM del jugador y genera una ROM nueva (SPEC 10).

Uso: python parche/aplicar.py <rom_entrada> <rom_salida>

No depende del repo: solo de bps.py, parches.json y los .bps (en parche/bps/ o
incrustados por PyInstaller en _internal/). La ROM de entrada nunca se modifica.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bps  # noqa: E402

MANIFIESTO = "parches.json"


class PatchError(Exception):
    """Error con mensaje para el usuario."""


def resource(name):
    """Ruta a un recurso junto al script o dentro del .exe de PyInstaller."""
    base = getattr(sys, "_MEIPASS", HERE)
    return os.path.join(base, name)


def carpeta_parches():
    """Carpeta con parches.json y los .bps: _internal/ en el .exe, parche/bps/ en el repo."""
    if hasattr(sys, "_MEIPASS"):
        return sys._MEIPASS
    return os.path.join(HERE, "bps")


def load_manifest(carpeta=None):
    carpeta = carpeta or carpeta_parches()
    try:
        with open(os.path.join(carpeta, MANIFIESTO), encoding="utf-8") as f:
            manifest = json.load(f)
        manifest["tamano"], manifest["destino_sha1"], manifest["entradas"]  # noqa: B018
    except (OSError, ValueError, KeyError):
        raise PatchError("Faltan los archivos del parche o están dañados. "
                         "Vuelve a descomprimir el programa completo.")
    return manifest, carpeta


def _sub(progress, x, text):
    if progress:
        progress(x, text)


def apply_patch(rom_in, rom_out, progress=None, carpeta=None):
    """Genera rom_out traducida a partir de rom_in. Lanza PatchError con un mensaje claro."""
    manifest, carpeta = load_manifest(carpeta)
    if not os.path.isfile(rom_in):
        raise PatchError("No se encuentra la ROM de entrada")
    if os.path.abspath(rom_out).lower() == os.path.abspath(rom_in).lower() or (
            os.path.exists(rom_out) and os.path.samefile(rom_in, rom_out)):
        raise PatchError("La ROM de salida no puede ser la misma que la original")

    # 1) Comprobar (0 – 30 %)
    _sub(progress, 0.0, "Comprobando la ROM…")
    if os.path.getsize(rom_in) != manifest["tamano"]:
        raise PatchError("El archivo no es una ROM de WonderSwan Color válida")
    with open(rom_in, "rb") as f:
        origen = f.read()
    sha = hashlib.sha1(origen).hexdigest()
    if sha == manifest["destino_sha1"]:
        raise PatchError("Esta ROM ya está traducida")
    entrada = manifest["entradas"].get(sha)
    if entrada is None:
        raise PatchError("Esta no es una versión reconocida de Makai Toushi SaGa. Usa la ROM "
                         "japonesa limpia o una de las traducciones inglesas (v1.2 de Tower "
                         "Reversed o la de 2011), sin modificar")

    # 2) Aplicar (30 – 70 %)
    _sub(progress, 0.3, f"Aplicando el parche (ROM {entrada['nombre']})…")
    try:
        with open(os.path.join(carpeta, entrada["bps"]), "rb") as f:
            parche = f.read()
        destino = bps.aplicar_bps(origen, parche)
    except (OSError, bps.BpsError):
        raise PatchError("El parche está dañado o falta. Vuelve a descomprimir el programa completo.")

    # 3) Verificar (70 – 85 %)
    _sub(progress, 0.7, "Verificando…")
    if hashlib.sha1(destino).hexdigest() != manifest["destino_sha1"]:
        raise PatchError("Error al aplicar el parche: el resultado no es el esperado")

    # 4) Escribir (85 – 100 %)
    created = False
    try:
        _sub(progress, 0.85, "Escribiendo la ROM traducida…")
        with open(rom_out, "wb") as f:
            created = True  # desde aquí, un fallo deja un archivo a medias: se borra
            f.write(destino)
        _sub(progress, 1.0, "¡Listo!")
    except BaseException:
        if created and os.path.exists(rom_out):
            os.remove(rom_out)
        raise


def main(argv):
    for stream in (sys.stdout, sys.stderr):  # consola de Windows: acentos en UTF-8
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if len(argv) != 3:
        print("Uso: python parche/aplicar.py <rom_entrada> <rom_salida>")
        return 2

    def progress(x, text):
        print(f"{int(x * 100):3d} % {text}")

    try:
        apply_patch(argv[1], argv[2], progress)
    except PatchError as e:
        print(f"[-] {e}")
        return 1
    print(f"[+] ROM traducida: {argv[2]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
