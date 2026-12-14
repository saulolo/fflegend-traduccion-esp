"""Genera los recursos gráficos del parcheador (SPEC 10, paso 4; adaptado de FF2).

- icono.png (256 px, círculo con fondo transparente) → icono.ico multitamaño.
- titulo_saga.png (logo del juego, letras claras sobre fondo negro) → titulo_380.png:
  el logo sobre una franja azul noche de 380 px de ancho con esquinas redondeadas.
- logo_saul.png → logo_saul_redondo.png (96 px, README) y logo_saul_48.png (Léeme).
- paypal_logo.png → paypal_18.png (la «P», 18 px de alto, fondo transparente).

Requiere Pillow (solo al empaquetar; va en .venv). No es dependencia del parcheador.

Uso: python parche/make_icon.py
"""
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SUPERSAMPLE = 4

ICON_SRC = os.path.join(HERE, "icono.png")
ICON_OUT = os.path.join(HERE, "icono.ico")
SIZES = [16, 24, 32, 48, 64, 128, 256]


def make_icon():
    im = Image.open(ICON_SRC).convert("RGBA")
    im = im.crop(im.getchannel("A").getbbox())
    side = max(im.size)
    sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    sq.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
    sq.resize((256, 256), Image.LANCZOS).save(ICON_OUT, format="ICO", sizes=[(s, s) for s in SIZES])
    print(f"[+] {ICON_OUT}: {os.path.getsize(ICON_OUT):,} B ({', '.join(map(str, SIZES))} px)")


LOGO_SRC = os.path.join(HERE, "logo_saul.png")
LOGO_README = os.path.join(HERE, "logo_saul_redondo.png")  # README.md (se muestra a 48 px)
LOGO_GUI = os.path.join(HERE, "logo_saul_48.png")          # ventana Léeme del .exe


def round_image(im, size):
    """Recorte cuadrado centrado + círculo transparente con antialiasing."""
    side = min(im.size)
    x0, y0 = (im.width - side) // 2, (im.height - side) // 2
    im = im.convert("RGBA").crop((x0, y0, x0 + side, y0 + side))
    im = im.resize((size, size), Image.LANCZOS)
    n = size * SUPERSAMPLE
    mask = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, n - 1, n - 1), fill=255)
    im.putalpha(mask.resize((size, size), Image.LANCZOS))
    return im


def make_logo():
    src = Image.open(LOGO_SRC)
    round_image(src, 96).save(LOGO_README)
    round_image(src, 48).save(LOGO_GUI)
    print(f"[+] {LOGO_README} (96 px), {LOGO_GUI} (48 px)")


PAYPAL_SRC = os.path.join(HERE, "paypal_logo.png")  # logo PayPal completo, fondo blanco
PAYPAL_GUI = os.path.join(HERE, "paypal_18.png")     # icono «P» del enlace de donación


def white_to_alpha(im):
    """Fondo blanco → transparente: alfa según la distancia al blanco y color
    despremultiplicado para que los bordes no queden con halo blanco."""
    im = im.convert("RGB")
    out = Image.new("RGBA", im.size)
    src, dst = im.load(), out.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b = src[x, y]
            a = 255 - min(r, g, b)
            if a == 0:
                dst[x, y] = (0, 0, 0, 0)
            else:
                k = 255 / a
                dst[x, y] = tuple(max(0, min(255, round(255 - (255 - c) * k))) for c in (r, g, b)) + (a,)
    return out


def make_paypal(size=18):
    """Recorta la «P» doble del logo de PayPal, fondo blanco → transparente."""
    im = Image.open(PAYPAL_SRC).convert("RGB")
    px = im.load()
    # La «P» es el primer bloque de columnas con tinta; el hueco la separa del texto
    ink = [x for x in range(im.width) if any(sum(px[x, y]) < 700 for y in range(im.height))]
    x1 = ink[0]
    while x1 + 1 in ink:
        x1 += 1
    p = im.crop((ink[0], 0, x1 + 1, im.height))
    p = p.crop(p.convert("L").point(lambda v: 255 if v < 240 else 0).getbbox())
    out = white_to_alpha(p)
    w = round(out.width * size / out.height)
    out.resize((w, size), Image.LANCZOS).save(PAYPAL_GUI)
    print(f"[+] {PAYPAL_GUI} ({w}x{size} px)")


TITLE_SRC = os.path.join(HERE, "titulo_saga.png")  # logo del juego, letras claras sobre negro
TITLE_GUI = os.path.join(HERE, "titulo_380.png")   # cabecera de la ventana principal
# Franja azul noche (mismos tonos que el icono): centro más claro, bordes más oscuros
BAND_CENTER, BAND_EDGE = (40, 68, 130), (10, 18, 40)


def make_title(width=380, height=190, logo_h=164, radius=14):
    """Logo del juego (fondo negro → transparente) sobre una franja azul noche redondeada."""
    logo = Image.open(TITLE_SRC).convert("RGB")
    logo = logo.crop(logo.convert("L").point(lambda v: 255 if v > 40 else 0).getbbox())
    lw = round(logo.width * logo_h / logo.height)
    logo = logo.resize((lw, logo_h), Image.LANCZOS)
    mask = logo.convert("L")  # la luminancia hace de alfa: el negro desaparece

    s = SUPERSAMPLE
    band = Image.new("RGB", (width, height))
    d = ImageDraw.Draw(band)
    for y in range(height):  # degradado vertical: centro claro, bordes oscuros
        t = abs(y - height / 2) / (height / 2)
        d.line([(0, y), (width, y)], fill=tuple(round(c + (e - c) * t) for c, e in zip(BAND_CENTER, BAND_EDGE)))
    band.paste(logo, ((width - lw) // 2, (height - logo_h) // 2), mask)

    alpha = Image.new("L", (width * s, height * s), 0)
    ImageDraw.Draw(alpha).rounded_rectangle((0, 0, width * s - 1, height * s - 1), radius * s, fill=255)
    out = band.convert("RGBA")
    out.putalpha(alpha.resize((width, height), Image.LANCZOS))
    out.save(TITLE_GUI)
    print(f"[+] {TITLE_GUI} ({width}x{height} px)")


if __name__ == "__main__":
    make_logo()
    make_paypal()
    make_title()
    make_icon()
