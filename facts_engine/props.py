"""Biblioteca de objetos 3D falsos (sombreado suave, sin borde) para el mundo. Cada funcion devuelve (RGBA, (ancla_x, ancla_y)) con el ancla en el punto de apoyo."""
import math, random, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from .gfx import rgb, shade, canvas, mix, font, text_size

SS = 2


def _new(w, h):
    im = canvas(w * SS, h * SS)
    return im, ImageDraw.Draw(im), SS


def outline(img, px=5):
    """Contorno negro uniforme alrededor de la silueta (look cel-shaded)."""
    pad = px + 2
    big = canvas(img.width + pad * 2, img.height + pad * 2)
    big.alpha_composite(img, (pad, pad))
    a = big.split()[3].point(lambda v: 255 if v > 90 else 0)
    k = px * 2 + 1
    ring = a.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.GaussianBlur(0.7))
    out = Image.new("RGBA", big.size, (20, 20, 22, 0))
    out.putalpha(ring)
    out.alpha_composite(big)
    return out, pad


def _fin(im, anchor, ow=None):
    out = im.resize((im.width // SS, im.height // SS), Image.LANCZOS)
    px = ow if ow is not None else max(3, min(7, int(max(out.size) / 110)))
    if px > 0:
        out, pad = outline(out, px)
        return out, (anchor[0] / SS + pad, anchor[1] / SS + pad)
    return out, (anchor[0] / SS, anchor[1] / SS)


def grad_shape(im, draw_fn, c1, c2, vertical=True):
    """Rellena la forma dibujada por draw_fn(d) (sobre mascara L) con degradado c1->c2."""
    m = Image.new("L", im.size, 0)
    draw_fn(ImageDraw.Draw(m))
    bb = m.getbbox()
    if not bb:
        return
    x0, y0, x1, y1 = bb
    n = (y1 - y0) if vertical else (x1 - x0)
    t = np.linspace(0, 1, max(2, n))
    a, b = np.array(rgb(c1), np.float32), np.array(rgb(c2), np.float32)
    g = (a[None] + (b - a)[None] * t[:, None]).astype(np.uint8)
    if vertical:
        g = np.repeat(g[:, None, :], x1 - x0, axis=1)
    else:
        g = np.repeat(g[None, :, :], y1 - y0, axis=0)
    gi = Image.fromarray(g, "RGBA")
    layer = canvas(*im.size)
    layer.paste(gi, (x0, y0))
    layer.putalpha(Image.fromarray(np.minimum(np.array(layer.split()[3]), np.array(m)).astype(np.uint8)))
    im.alpha_composite(layer)


def contact_shadow(w, h, a=110):
    im = canvas(w, h)
    ImageDraw.Draw(im).ellipse([w * 0.1, h * 0.25, w * 0.9, h * 0.75], fill=(20, 40, 10, a))
    return im.filter(ImageFilter.GaussianBlur(max(2, h // 5)))


# ---------------------------------------------------------------- naturaleza
def tree(size=200, seed=0, kind="round"):
    rnd = random.Random(seed)
    w, h = int(size * 1.1), int(size * 1.45)
    im, d, s = _new(w, h)
    cx = w * s / 2
    base = h * s
    tw = size * s * 0.09
    grad_shape(im, lambda m: m.rectangle([cx - tw, base - size * s * 0.55, cx + tw, base], fill=255), "#8a5a33", "#5e3b20", vertical=False)
    greens = [("#7ccf4a", "#3f8f2a"), ("#8fd655", "#4b9a30"), ("#6cc046", "#367f24")]
    c1, c2 = greens[rnd.randrange(3)]
    blobs = [(0, -0.82, 0.36), (-0.25, -0.62, 0.28), (0.25, -0.6, 0.3), (0.02, -1.02, 0.26)]
    for bx, by, br in blobs:
        x, y, r = cx + bx * size * s, base + by * size * s, br * size * s * rnd.uniform(0.9, 1.1)
        grad_shape(im, lambda m, x=x, y=y, r=r: m.ellipse([x - r, y - r, x + r, y + r], fill=255), c1, c2)
        dd = ImageDraw.Draw(im)
        dd.ellipse([x - r * 0.55, y - r * 0.7, x + r * 0.05, y - r * 0.15], fill=shade(c1, 1.18, 120))
    return _fin(im, (cx, base))


def cloud(size=300, seed=0):
    rnd = random.Random(seed)
    w, h = int(size * 1.4), int(size * 0.75)
    im, d, s = _new(w, h)
    m = Image.new("L", im.size, 0); md = ImageDraw.Draw(m)
    base = h * s * 0.85
    for k in range(5):
        x = w * s * (0.18 + 0.16 * k)
        r = size * s * rnd.uniform(0.16, 0.3) * (1.25 if k in (1, 2) else 1)
        md.ellipse([x - r, base - r * 1.6, x + r, base], fill=255)
    md.rounded_rectangle([w * s * 0.08, base - size * s * 0.18, w * s * 0.92, base], int(size * s * 0.09), fill=255)
    g = Image.fromarray(np.repeat(np.linspace([255, 255, 255], [222, 232, 245], im.height)[:, None, :], im.width, axis=1).astype(np.uint8), "RGB").convert("RGBA")
    g.putalpha(m)
    im.alpha_composite(g)
    return _fin(im, (w * s / 2, base), 0)


def bird(size=60):
    im, d, s = _new(size, size)
    c = size * s / 2
    d.ellipse([c - size * s * 0.3, c - size * s * 0.15, c + size * s * 0.3, c + size * s * 0.2], fill=rgb("#f4f4f4"))
    d.ellipse([c + size * s * 0.15, c - size * s * 0.3, c + size * s * 0.42, c - size * s * 0.02], fill=rgb("#f4f4f4"))
    d.polygon([(c + size * s * 0.4, c - size * s * 0.18), (c + size * s * 0.52, c - size * s * 0.12), (c + size * s * 0.4, c - size * s * 0.08)], fill=rgb("#f2a33a"))
    d.polygon([(c - size * s * 0.1, c - size * s * 0.05), (c + size * s * 0.1, c), (c - size * s * 0.25, c + size * s * 0.1)], fill=rgb("#9aa3ad"))
    d.ellipse([c + size * s * 0.28, c - size * s * 0.2, c + size * s * 0.33, c - size * s * 0.15], fill=rgb("#222"))
    return _fin(im, (c, c + size * s * 0.3))


# ---------------------------------------------------------------- transporte
def plane(size=900, livery="#2e6fd8"):
    """Avion comercial de perfil (mirando a la derecha)."""
    w, h = int(size), int(size * 0.42)
    im, d, s = _new(w, h)
    L = w * s
    fy0, fy1 = h * s * 0.38, h * s * 0.62
    # cola
    grad_shape(im, lambda m: m.polygon([(L * 0.05, fy0 - h * s * 0.32), (L * 0.13, fy0 - h * s * 0.32), (L * 0.25, fy0 + 4), (L * 0.06, fy0 + 4)], fill=255), shade(livery, 1.1), shade(livery, 0.75))
    # ala trasera (lejana)
    grad_shape(im, lambda m: m.polygon([(L * 0.42, fy0 + h * s * 0.05), (L * 0.55, fy0 - h * s * 0.06), (L * 0.6, fy0 + h * s * 0.05)], fill=255), "#b9c2cc", "#8d97a3")
    # fuselaje
    grad_shape(im, lambda m: (m.rounded_rectangle([L * 0.06, fy0, L * 0.9, fy1], int((fy1 - fy0) / 2), fill=255), m.ellipse([L * 0.8, fy0, L * 0.98, fy1], fill=255)), "#ffffff", "#b8c1cc")
    d = ImageDraw.Draw(im)
    d.rectangle([L * 0.1, fy0 + (fy1 - fy0) * 0.62, L * 0.9, fy0 + (fy1 - fy0) * 0.72], fill=rgb(livery))
    for k in range(22):
        x = L * (0.22 + k * 0.028)
        d.rounded_rectangle([x, fy0 + (fy1 - fy0) * 0.3, x + L * 0.013, fy0 + (fy1 - fy0) * 0.48], int(L * 0.005), fill=rgb("#2b3a4f"))
    d.polygon([(L * 0.915, fy0 + (fy1 - fy0) * 0.22), (L * 0.955, fy0 + (fy1 - fy0) * 0.25), (L * 0.962, fy0 + (fy1 - fy0) * 0.42), (L * 0.92, fy0 + (fy1 - fy0) * 0.42)], fill=rgb("#1f2a3a"))
    # ala cercana + motor
    grad_shape(im, lambda m: m.polygon([(L * 0.38, fy0 + (fy1 - fy0) * 0.6), (L * 0.6, fy0 + (fy1 - fy0) * 0.6), (L * 0.47, fy1 + h * s * 0.2), (L * 0.42, fy1 + h * s * 0.2)], fill=255), "#d4dbe3", "#9aa4b0")
    grad_shape(im, lambda m: m.rounded_rectangle([L * 0.43, fy1 + h * s * 0.02, L * 0.58, fy1 + h * s * 0.13], int(h * s * 0.055), fill=255), "#eef1f5", "#8f99a5")
    d = ImageDraw.Draw(im)
    d.ellipse([L * 0.565, fy1 + h * s * 0.02, L * 0.59, fy1 + h * s * 0.13], fill=rgb("#3a4350"))
    # tren de aterrizaje
    for x in (0.3, 0.75):
        d.rectangle([L * x - 3 * s, fy1, L * x + 3 * s, fy1 + h * s * 0.22], fill=rgb("#555"))
        d.ellipse([L * x - h * s * 0.06, fy1 + h * s * 0.18, L * x + h * s * 0.06, fy1 + h * s * 0.3], fill=rgb("#222"))
    return _fin(im, (L * 0.5, fy1 + h * s * 0.3))


def car(size=360, color="#d63a32"):
    w, h = int(size), int(size * 0.5)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    grad_shape(im, lambda m: m.rounded_rectangle([L * 0.25, Hh * 0.12, L * 0.75, Hh * 0.55], int(Hh * 0.15), fill=255), shade(color, 1.1), shade(color, 0.8))
    grad_shape(im, lambda m: m.rounded_rectangle([L * 0.03, Hh * 0.4, L * 0.97, Hh * 0.8], int(Hh * 0.14), fill=255), shade(color, 1.05), shade(color, 0.7))
    d = ImageDraw.Draw(im)
    for x0, x1 in ((0.3, 0.48), (0.52, 0.7)):
        d.rounded_rectangle([L * x0, Hh * 0.18, L * x1, Hh * 0.4], int(Hh * 0.04), fill=rgb("#bfe3f5"))
    for x in (0.22, 0.78):
        d.ellipse([L * x - Hh * 0.17, Hh * 0.62, L * x + Hh * 0.17, Hh * 0.96], fill=rgb("#24262b"))
        d.ellipse([L * x - Hh * 0.08, Hh * 0.71, L * x + Hh * 0.08, Hh * 0.87], fill=rgb("#b8bec7"))
    d.rounded_rectangle([L * 0.9, Hh * 0.47, L * 0.97, Hh * 0.55], 4, fill=rgb("#fff3b0"))
    return _fin(im, (L / 2, Hh * 0.96))


def truck(size=560, color="#2e6fd8", cargo="#e9edf2"):
    w, h = int(size), int(size * 0.55)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    grad_shape(im, lambda m: m.rounded_rectangle([L * 0.02, Hh * 0.08, L * 0.68, Hh * 0.75], int(Hh * 0.03), fill=255), cargo, shade(cargo, 0.78))
    grad_shape(im, lambda m: m.rounded_rectangle([L * 0.7, Hh * 0.3, L * 0.97, Hh * 0.78], int(Hh * 0.08), fill=255), shade(color, 1.1), shade(color, 0.72))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([L * 0.78, Hh * 0.36, L * 0.93, Hh * 0.52], int(Hh * 0.03), fill=rgb("#bfe3f5"))
    for x in (0.14, 0.3, 0.84):
        d.ellipse([L * x - Hh * 0.13, Hh * 0.68, L * x + Hh * 0.13, Hh * 0.94], fill=rgb("#24262b"))
        d.ellipse([L * x - Hh * 0.06, Hh * 0.75, L * x + Hh * 0.06, Hh * 0.87], fill=rgb("#b8bec7"))
    return _fin(im, (L / 2, Hh * 0.94))


def bus(size=640, color="#f2c230"):
    w, h = int(size), int(size * 0.42)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    grad_shape(im, lambda m: m.rounded_rectangle([L * 0.02, Hh * 0.05, L * 0.98, Hh * 0.8], int(Hh * 0.12), fill=255), shade(color, 1.1), shade(color, 0.72))
    d = ImageDraw.Draw(im)
    for k in range(7):
        x = L * (0.06 + k * 0.125)
        d.rounded_rectangle([x, Hh * 0.15, x + L * 0.1, Hh * 0.42], int(Hh * 0.03), fill=rgb("#bfe3f5"))
    for x in (0.18, 0.82):
        d.ellipse([L * x - Hh * 0.14, Hh * 0.68, L * x + Hh * 0.14, Hh * 0.96], fill=rgb("#24262b"))
    return _fin(im, (L / 2, Hh * 0.96))


def tractor(size=420, color="#f2c230"):
    w, h = int(size), int(size * 0.75)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    grad_shape(im, lambda m: m.rounded_rectangle([L * 0.12, Hh * 0.45, L * 0.9, Hh * 0.75], int(Hh * 0.08), fill=255), shade(color, 1.1), shade(color, 0.7))
    grad_shape(im, lambda m: m.rounded_rectangle([L * 0.15, Hh * 0.1, L * 0.5, Hh * 0.5], int(Hh * 0.05), fill=255), shade(color, 1.05), shade(color, 0.75))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([L * 0.2, Hh * 0.15, L * 0.45, Hh * 0.42], int(Hh * 0.03), fill=rgb("#bfe3f5"))
    d.ellipse([L * 0.05, Hh * 0.45, L * 0.45, Hh * 0.98], fill=rgb("#24262b")); d.ellipse([L * 0.16, Hh * 0.6, L * 0.34, Hh * 0.83], fill=shade(color, 0.9))
    d.ellipse([L * 0.66, Hh * 0.68, L * 0.92, Hh * 0.98], fill=rgb("#24262b")); d.ellipse([L * 0.74, Hh * 0.77, L * 0.84, Hh * 0.89], fill=shade(color, 0.9))
    d.rectangle([L * 0.78, Hh * 0.2, L * 0.82, Hh * 0.45], fill=rgb("#444"))
    return _fin(im, (L / 2, Hh * 0.98))


def ship(size=800, color="#c0392b"):
    w, h = int(size), int(size * 0.55)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    grad_shape(im, lambda m: m.polygon([(L * 0.02, Hh * 0.55), (L * 0.98, Hh * 0.55), (L * 0.88, Hh * 0.92), (L * 0.1, Hh * 0.92)], fill=255), "#2b3a55", "#151d2c")
    d = ImageDraw.Draw(im)
    d.rectangle([L * 0.06, Hh * 0.78, L * 0.94, Hh * 0.92], fill=rgb(color))
    grad_shape(im, lambda m: m.rectangle([L * 0.55, Hh * 0.25, L * 0.85, Hh * 0.55], fill=255), "#ffffff", "#c9d1db")
    d = ImageDraw.Draw(im)
    for k in range(4):
        d.rectangle([L * (0.58 + k * 0.065), Hh * 0.32, L * (0.62 + k * 0.065), Hh * 0.38], fill=rgb("#2b3a4f"))
    d.rectangle([L * 0.66, Hh * 0.08, L * 0.72, Hh * 0.25], fill=rgb(color))
    for k in range(5):
        col = ["#e67e22", "#2e86de", "#27ae60", "#c0392b", "#f2c230"][k]
        d.rectangle([L * (0.1 + k * 0.085), Hh * 0.4, L * (0.18 + k * 0.085), Hh * 0.55], fill=rgb(col))
    return _fin(im, (L / 2, Hh * 0.8))


# ---------------------------------------------------------------- edificios y cosas
def terminal(size=1100):
    w, h = int(size), int(size * 0.32)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    grad_shape(im, lambda m: m.rectangle([0, Hh * 0.3, L, Hh], fill=255), "#e9edf1", "#b9c1ca")
    grad_shape(im, lambda m: m.rectangle([L * 0.03, Hh * 0.42, L * 0.97, Hh * 0.88], fill=255), "#9fd0ee", "#3f7fb0")
    d = ImageDraw.Draw(im)
    for k in range(1, 24):
        x = L * (0.03 + k * 0.94 / 24)
        d.line([(x, Hh * 0.42), (x, Hh * 0.88)], fill=rgb("#dfe6ec"), width=2 * s)
    d.polygon([(0, Hh * 0.3), (L * 0.5, Hh * 0.12), (L, Hh * 0.3)], fill=rgb("#cfd6de"))
    return _fin(im, (L / 2, Hh))


def tower(size=500):
    w, h = int(size * 0.4), int(size)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    grad_shape(im, lambda m: m.polygon([(L * 0.38, Hh), (L * 0.62, Hh), (L * 0.58, Hh * 0.3), (L * 0.42, Hh * 0.3)], fill=255), "#f0f2f5", "#b6bec8", vertical=False)
    grad_shape(im, lambda m: m.polygon([(L * 0.1, Hh * 0.12), (L * 0.9, Hh * 0.12), (L * 0.78, Hh * 0.3), (L * 0.22, Hh * 0.3)], fill=255), "#7cc6ee", "#2f6d9c")
    d = ImageDraw.Draw(im)
    d.rectangle([L * 0.12, Hh * 0.08, L * 0.88, Hh * 0.12], fill=rgb("#dfe4ea"))
    d.rectangle([L * 0.48, 0, L * 0.52, Hh * 0.08], fill=rgb("#999"))
    return _fin(im, (L / 2, Hh))


def building(size=500, seed=0, color=None):
    rnd = random.Random(seed)
    color = color or rnd.choice(["#e8d6b5", "#c9d6e3", "#e5b8a3", "#d7dfe6", "#b8c9a8", "#f0e0c0"])
    bw = size * rnd.uniform(0.45, 0.7)
    w, h = int(bw), int(size)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    grad_shape(im, lambda m: m.rectangle([0, 0, L, Hh], fill=255), shade(color, 1.05), shade(color, 0.85), vertical=False)
    d = ImageDraw.Draw(im)
    cols = max(2, int(bw / 70)); rows = int(size / 80)
    for r in range(rows):
        for c in range(cols):
            x0 = L * (0.1 + c * 0.8 / cols); y0 = Hh * (0.05 + r * 0.9 / rows)
            lit = rnd.random() < 0.25
            d.rectangle([x0, y0, x0 + L * 0.5 / cols, y0 + Hh * 0.5 / rows], fill=rgb("#fbe7a1" if lit else "#7fa9c9"))
    return _fin(im, (L / 2, Hh))


def house(size=360, color="#f0d9a8", roof="#c0392b"):
    w, h = int(size), int(size * 0.9)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    grad_shape(im, lambda m: m.rectangle([L * 0.1, Hh * 0.42, L * 0.9, Hh], fill=255), shade(color, 1.05), shade(color, 0.85), vertical=False)
    grad_shape(im, lambda m: m.polygon([(L * 0.02, Hh * 0.45), (L * 0.5, Hh * 0.05), (L * 0.98, Hh * 0.45)], fill=255), shade(roof, 1.1), shade(roof, 0.75))
    d = ImageDraw.Draw(im)
    d.rectangle([L * 0.42, Hh * 0.65, L * 0.58, Hh], fill=rgb("#7a4b2e"))
    for x in (0.18, 0.66):
        d.rectangle([L * x, Hh * 0.55, L * (x + 0.16), Hh * 0.72], fill=rgb("#bfe3f5"))
    return _fin(im, (L / 2, Hh))


def bridge(size=1100, color="#c0392b"):
    w, h = int(size), int(size * 0.5)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    for x in (0.25, 0.75):
        grad_shape(im, lambda m, x=x: m.rectangle([L * x - L * 0.025, Hh * 0.05, L * x + L * 0.025, Hh * 0.95], fill=255), shade(color, 1.1), shade(color, 0.7), vertical=False)
    d = ImageDraw.Draw(im)
    for x0, x1 in ((0, 0.25), (0.25, 0.75), (0.75, 1.0)):
        pts = [(L * (x0 + (x1 - x0) * t), Hh * (0.08 + 0.45 * (1 - (2 * t - 1) ** 2 if (x0, x1) == (0.25, 0.75) else (t if x0 == 0.75 else 1 - t)))) for t in np.linspace(0, 1, 30)]
        d.line(pts, fill=rgb(color), width=5 * s)
    grad_shape(im, lambda m: m.rectangle([0, Hh * 0.6, L, Hh * 0.68], fill=255), "#7f8a96", "#4f5863")
    return _fin(im, (L / 2, Hh * 0.95))


def suitcase(size=120, color="#7d4cc2"):
    w, h = int(size), int(size * 1.25)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    d.rounded_rectangle([L * 0.35, Hh * 0.02, L * 0.65, Hh * 0.2], int(L * 0.06), outline=rgb("#333"), width=int(L * 0.06))
    grad_shape(im, lambda m: m.rounded_rectangle([L * 0.05, Hh * 0.15, L * 0.95, Hh * 0.95], int(L * 0.12), fill=255), shade(color, 1.15), shade(color, 0.7), vertical=False)
    d = ImageDraw.Draw(im)
    for x in (0.3, 0.7):
        d.line([(L * x, Hh * 0.18), (L * x, Hh * 0.92)], fill=shade(color, 0.6), width=int(L * 0.04))
    return _fin(im, (L / 2, Hh * 0.97))


def carousel(size=1000):
    """Cinta de equipaje vista en perspectiva baja."""
    w, h = int(size), int(size * 0.32)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    grad_shape(im, lambda m: m.rounded_rectangle([0, Hh * 0.35, L, Hh], int(Hh * 0.2), fill=255), "#c8d0d9", "#8e98a3")
    grad_shape(im, lambda m: m.rounded_rectangle([L * 0.02, Hh * 0.2, L * 0.98, Hh * 0.55], int(Hh * 0.17), fill=255), "#3a3f47", "#23262b")
    d = ImageDraw.Draw(im)
    for k in range(40):
        x = L * (0.04 + k * 0.024)
        d.line([(x, Hh * 0.24), (x + L * 0.006, Hh * 0.52)], fill=rgb("#4a5059"), width=2 * s)
    return _fin(im, (L / 2, Hh))


def desk(size=520, color="#a8754a"):
    w, h = int(size), int(size * 0.55)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    grad_shape(im, lambda m: m.rectangle([0, Hh * 0.2, L, Hh * 0.32], fill=255), shade(color, 1.15), shade(color, 0.9))
    grad_shape(im, lambda m: m.rectangle([L * 0.04, Hh * 0.32, L * 0.96, Hh], fill=255), shade(color, 0.9), shade(color, 0.6))
    d = ImageDraw.Draw(im)
    d.rectangle([L * 0.55, Hh * 0.42, L * 0.9, Hh * 0.55], fill=shade(color, 0.75))
    grad_shape(im, lambda m: m.rounded_rectangle([L * 0.15, 0, L * 0.45, Hh * 0.18], 6, fill=255), "#3b4452", "#20262e")
    d = ImageDraw.Draw(im)
    d.rectangle([L * 0.28, Hh * 0.17, L * 0.32, Hh * 0.21], fill=rgb("#333"))
    for k in range(3):
        d.rectangle([L * (0.6 + k * 0.01), Hh * (0.12 + k * 0.025), L * (0.85 + k * 0.01), Hh * (0.14 + k * 0.025)], fill=rgb("#f6f6f6"))
    return _fin(im, (L / 2, Hh))


def plant(size=200):
    w, h = int(size * 0.6), int(size)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    for k in range(9):
        a = -math.pi / 2 + (k - 4) * 0.28
        x2, y2 = L / 2 + math.cos(a) * Hh * 0.55, Hh * 0.62 + math.sin(a) * Hh * 0.55
        d.line([(L / 2, Hh * 0.65), (x2, y2)], fill=rgb("#4c9a3a" if k % 2 else "#69b84a"), width=int(L * 0.09))
    grad_shape(im, lambda m: m.polygon([(L * 0.2, Hh * 0.62), (L * 0.8, Hh * 0.62), (L * 0.7, Hh), (L * 0.3, Hh)], fill=255), "#e07a4a", "#a54d26")
    return _fin(im, (L / 2, Hh))


def sign(size=360, text="", color="#2e6fd8"):
    w, h = int(size), int(size * 1.25)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    for x in (0.2, 0.8):
        d.rectangle([L * x - 5 * s, Hh * 0.2, L * x + 5 * s, Hh], fill=rgb("#6b4a2e"))
    grad_shape(im, lambda m: m.rounded_rectangle([0, 0, L, Hh * 0.32], int(Hh * 0.04), fill=255), shade(color, 1.1), shade(color, 0.8))
    if text:
        d = ImageDraw.Draw(im)
        f = font(int(Hh * 0.12))
        tw, th, b = text_size(text, f)
        if tw > L * 0.86:
            f = font(int(Hh * 0.12 * L * 0.86 / tw)); tw, th, b = text_size(text, f)
        d.text((L / 2 - tw / 2 - b[0], Hh * 0.16 - th / 2 - b[1]), text, font=f, fill=rgb("#ffffff"))
    return _fin(im, (L / 2, Hh))


def cone(size=90):
    w, h = int(size * 0.8), int(size)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    grad_shape(im, lambda m: m.polygon([(L * 0.5, 0), (L * 0.85, Hh * 0.9), (L * 0.15, Hh * 0.9)], fill=255), "#ff9a3c", "#d0581a", vertical=False)
    d = ImageDraw.Draw(im)
    d.polygon([(L * 0.36, Hh * 0.4), (L * 0.64, Hh * 0.4), (L * 0.7, Hh * 0.55), (L * 0.3, Hh * 0.55)], fill=rgb("#ffffff"))
    d.rectangle([L * 0.05, Hh * 0.9, L * 0.95, Hh], fill=rgb("#c2501a"))
    return _fin(im, (L / 2, Hh))


def parachute(size=500, c1="#f2c230", c2="#ffffff"):
    w, h = int(size), int(size * 1.2)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    n = 8
    for k in range(n):
        a0, a1 = 180 + k * 180 / n, 180 + (k + 1) * 180 / n
        d.pieslice([0, 0, L, Hh * 0.6], a0, a1, fill=rgb(c1 if k % 2 == 0 else c2))
    d.rectangle([0, Hh * 0.3, L, Hh * 0.33], fill=(0, 0, 0, 0))
    for k in range(n + 1):
        x = L * k / n
        d.line([(x, Hh * 0.3), (L / 2, Hh * 0.95)], fill=rgb("#555"), width=s)
    return _fin(im, (L / 2, Hh * 0.95))


def fence(width=1300, height=60):
    im, d, s = _new(width, height)
    L, Hh = width * s, height * s
    d.rectangle([0, Hh * 0.25, L, Hh * 0.35], fill=rgb("#f4f4f4"))
    d.rectangle([0, Hh * 0.6, L, Hh * 0.7], fill=rgb("#f4f4f4"))
    for x in range(0, int(L), int(70 * s)):
        d.rectangle([x, 0, x + 6 * s, Hh], fill=rgb("#ffffff"))
    return _fin(im, (L / 2, Hh))


def clock_wall(size=160):
    im, d, s = _new(size, size)
    L = size * s
    d.ellipse([0, 0, L, L], fill=rgb("#2b2f36")); d.ellipse([L * 0.07, L * 0.07, L * 0.93, L * 0.93], fill=rgb("#ffffff"))
    d.line([(L / 2, L / 2), (L / 2, L * 0.2)], fill=rgb("#222"), width=int(L * 0.05))
    d.line([(L / 2, L / 2), (L * 0.72, L * 0.6)], fill=rgb("#222"), width=int(L * 0.04))
    return _fin(im, (L / 2, L))


def bench(size=300):
    w, h = int(size), int(size * 0.45)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    grad_shape(im, lambda m: m.rectangle([0, Hh * 0.1, L, Hh * 0.3], fill=255), "#5d6b7a", "#3c4652")
    grad_shape(im, lambda m: m.rectangle([0, Hh * 0.45, L, Hh * 0.6], fill=255), "#6d7c8c", "#46515e")
    d = ImageDraw.Draw(im)
    for x in (0.08, 0.92):
        d.rectangle([L * x - 4 * s, Hh * 0.6, L * x + 4 * s, Hh], fill=rgb("#333"))
    return _fin(im, (L / 2, Hh))


def phone(size=120):
    w, h = int(size * 0.55), int(size)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    d.rounded_rectangle([0, 0, L, Hh], int(L * 0.18), fill=rgb("#1d1f24"))
    grad_shape(im, lambda m: m.rounded_rectangle([L * 0.08, Hh * 0.06, L * 0.92, Hh * 0.94], int(L * 0.12), fill=255), "#59b5ff", "#7d4cc2")
    return _fin(im, (L / 2, Hh))


def hole(size=700):
    """Agujero en el hielo con agua oscura y bordes rotos (vista en perspectiva)."""
    w, h = int(size), int(size * 0.34)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    rnd = random.Random(5)
    pts = []
    for k in range(28):
        a = 2 * math.pi * k / 28
        r = rnd.uniform(0.82, 1.0)
        pts.append((L / 2 + math.cos(a) * L * 0.48 * r, Hh / 2 + math.sin(a) * Hh * 0.45 * r))
    d.polygon(pts, fill=rgb("#0d3d66"))
    grad_shape(im, lambda m: m.polygon([(x, y) for x, y in pts if y > Hh * 0.35] or pts, fill=255), "#1d5f94", "#0a2c4d")
    d = ImageDraw.Draw(im)
    for _ in range(10):
        x = rnd.uniform(L * 0.15, L * 0.85); y = rnd.uniform(Hh * 0.3, Hh * 0.75)
        d.polygon([(x, y), (x + L * 0.05, y - Hh * 0.05), (x + L * 0.09, y + Hh * 0.03), (x + L * 0.03, y + Hh * 0.06)], fill=rgb("#e8f6fd"))
    return _fin(im, (L / 2, Hh * 0.75))


def pine(size=220, seed=0, snow=True):
    w, h = int(size * 0.7), int(size)
    im, d, s = _new(w, h)
    L, Hh = w * s, h * s
    d.rectangle([L * 0.45, Hh * 0.82, L * 0.55, Hh], fill=rgb("#6b4426"))
    for k in range(3):
        y0 = Hh * (0.05 + k * 0.24); y1 = Hh * (0.42 + k * 0.2)
        ww = L * (0.28 + k * 0.11)
        grad_shape(im, lambda m, y0=y0, y1=y1, ww=ww: m.polygon([(L / 2, y0), (L / 2 + ww, y1), (L / 2 - ww, y1)], fill=255), "#3f8f5a", "#245a38", vertical=False)
        if snow:
            d = ImageDraw.Draw(im)
            d.polygon([(L / 2, y0), (L / 2 + ww * 0.35, y0 + (y1 - y0) * 0.35), (L / 2 + ww * 0.1, y0 + (y1 - y0) * 0.3), (L / 2 - ww * 0.15, y0 + (y1 - y0) * 0.38), (L / 2 - ww * 0.32, y0 + (y1 - y0) * 0.33)], fill=rgb("#f5fbff"))
    return _fin(im, (L / 2, Hh))


PROPS = {
    "tree": lambda sz, **k: tree(sz, k.get("seed", 0)), "cloud": lambda sz, **k: cloud(sz, k.get("seed", 0)),
    "bird": lambda sz, **k: bird(sz), "plane": lambda sz, **k: plane(sz, k.get("color", "#2e6fd8")),
    "car": lambda sz, **k: car(sz, k.get("color", "#d63a32")), "truck": lambda sz, **k: truck(sz, k.get("color", "#2e6fd8")),
    "bus": lambda sz, **k: bus(sz, k.get("color", "#f2c230")), "tractor": lambda sz, **k: tractor(sz, k.get("color", "#f2c230")),
    "ship": lambda sz, **k: ship(sz, k.get("color", "#c0392b")), "terminal": lambda sz, **k: terminal(sz),
    "tower": lambda sz, **k: tower(sz), "building": lambda sz, **k: building(sz, k.get("seed", 0)),
    "house": lambda sz, **k: house(sz), "bridge": lambda sz, **k: bridge(sz, k.get("color", "#c0392b")),
    "suitcase": lambda sz, **k: suitcase(sz, k.get("color", "#7d4cc2")), "carousel": lambda sz, **k: carousel(sz),
    "desk": lambda sz, **k: desk(sz), "plant": lambda sz, **k: plant(sz), "sign": lambda sz, **k: sign(sz, k.get("text", ""), k.get("color", "#2e6fd8")),
    "cone": lambda sz, **k: cone(sz), "parachute": lambda sz, **k: parachute(sz), "fence": lambda sz, **k: fence(sz),
    "clock": lambda sz, **k: clock_wall(sz), "bench": lambda sz, **k: bench(sz), "phone": lambda sz, **k: phone(sz), "hole": lambda sz, **k: hole(sz), "pine": lambda sz, **k: pine(sz, k.get("seed", 0)),
}
# tamano base de cada objeto relativo a la altura de una persona (cabeza R): ancho en px por R
PROP_SCALE = {"plane": 14, "car": 4.6, "truck": 7.5, "bus": 8.5, "tractor": 5.2, "ship": 12, "terminal": 22, "tower": 7,
              "building": 9, "house": 5.5, "bridge": 18, "suitcase": 1.3, "carousel": 11, "desk": 5.2, "plant": 2.2,
              "sign": 2.8, "cone": 1.0, "parachute": 7, "fence": 20, "clock": 1.6, "bench": 3.6, "phone": 1.0, "hole": 9, "pine": 4, "tree": 5, "bird": 0.9, "cloud": 6}
