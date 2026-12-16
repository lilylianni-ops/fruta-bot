"""Utilidades de dibujo 2.5D (Pillow + numpy). Todo procedural, sin assets externos salvo las fuentes OFL en fonts/."""
import math, random, functools
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
W, H = 1080, 1920
INK = (28, 28, 34, 255)
EMOJI_FONT = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"


def rgb(c, a=255):
    if isinstance(c, (tuple, list)):
        return tuple(c[:3]) + ((c[3],) if len(c) > 3 else (a,))
    c = c.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), a)


def shade(c, k, a=None):
    r, g, b, aa = rgb(c)
    if k >= 1:
        f = k - 1
        r, g, b = r + (255 - r) * f, g + (255 - g) * f, b + (255 - b) * f
    else:
        r, g, b = r * k, g * k, b * k
    return (int(max(0, min(255, r))), int(max(0, min(255, g))), int(max(0, min(255, b))), aa if a is None else a)


def mix(c1, c2, t):
    a, b = rgb(c1), rgb(c2)
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(4))


@functools.lru_cache(maxsize=64)
def font(size, weight="ExtraBold"):
    return ImageFont.truetype(str(HERE / "fonts" / f"Poppins-{weight}.ttf"), int(size))


def canvas(w, h):
    return Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))


def vgrad(w, h, stops):
    """stops: [(pos 0..1, color)] -> RGBA Image."""
    ys = np.linspace(0, 1, h)[:, None]
    out = np.zeros((h, 1, 4), np.float32)
    pos = [p for p, _ in stops]
    cols = np.array([rgb(c) for _, c in stops], np.float32)
    for ch in range(4):
        out[:, 0, ch] = np.interp(ys[:, 0], pos, cols[:, ch])
    return Image.fromarray(np.repeat(out, w, axis=1).astype(np.uint8), "RGBA")


def ss_draw(w, h, ss=3):
    im = canvas(w * ss, h * ss)
    return im, ImageDraw.Draw(im)


def down(im, ss=3):
    return im.resize((im.width // ss, im.height // ss), Image.LANCZOS)


def ell(d, cx, cy, rx, ry, fill, outline=None, ow=0):
    if outline is not None and ow > 0:
        d.ellipse([cx - rx - ow, cy - ry - ow, cx + rx + ow, cy + ry + ow], fill=outline)
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=fill)


def thick_line(d, pts, width, fill, outline=None, ow=0):
    """Linea gruesa con puntas redondas (y borde opcional)."""
    layers = ([(outline, width + 2 * ow)] if outline is not None and ow > 0 else []) + [(fill, width)]
    for col, wd in layers:
        d.line(pts, fill=col, width=int(wd), joint="curve")
        for (x, y) in pts:
            d.ellipse([x - wd / 2, y - wd / 2, x + wd / 2, y + wd / 2], fill=col)


def rrect(d, box, r, fill, outline=None, ow=0):
    x0, y0, x1, y1 = box
    if outline is not None and ow > 0:
        d.rounded_rectangle([x0 - ow, y0 - ow, x1 + ow, y1 + ow], r + ow, fill=outline)
    d.rounded_rectangle([x0, y0, x1, y1], r, fill=fill)


def poly(d, pts, fill, outline=None, ow=0):
    if outline is not None and ow > 0:
        d.polygon(pts, fill=fill, outline=outline, width=int(ow))
    else:
        d.polygon(pts, fill=fill)


def shadow_blob(w, h, alpha=90):
    im = canvas(w, h)
    ImageDraw.Draw(im).ellipse([0, 0, w - 1, h - 1], fill=(0, 0, 0, alpha))
    return im.filter(ImageFilter.GaussianBlur(max(1, h // 4)))


def text_size(txt, f, stroke=0):
    b = ImageDraw.Draw(canvas(4, 4)).textbbox((0, 0), txt, font=f, stroke_width=stroke)
    return b[2] - b[0], b[3] - b[1], b


def outlined_text(txt, size, fill="#ffffff", stroke_col="#141414", stroke=None, weight="ExtraBold", shadow=True):
    f = font(size, weight)
    stroke = int(size * 0.13) if stroke is None else stroke
    tw, th, b = text_size(txt, f, stroke)
    pad = stroke + 12
    im = canvas(tw + pad * 2, th + pad * 2 + 8)
    d = ImageDraw.Draw(im)
    if shadow:
        d.text((pad - b[0] + 3, pad - b[1] + 7), txt, font=f, fill=(0, 0, 0, 110), stroke_width=stroke, stroke_fill=(0, 0, 0, 110))
    d.text((pad - b[0], pad - b[1]), txt, font=f, fill=rgb(fill), stroke_width=stroke, stroke_fill=rgb(stroke_col))
    return im


@functools.lru_cache(maxsize=64)
def _emoji_raw(ch):
    try:
        f = ImageFont.truetype(EMOJI_FONT, 109)
        im = canvas(160, 160)
        ImageDraw.Draw(im).text((8, 8), ch, font=f, embedded_color=True)
        bb = im.getbbox()
        return im.crop(bb) if bb else None
    except Exception:
        return None


def emoji(ch, size):
    raw = _emoji_raw(ch)
    if raw is None:
        return None
    k = size / max(raw.size)
    return raw.resize((max(1, int(raw.width * k)), max(1, int(raw.height * k))), Image.LANCZOS)


def paste(dst, src, x, y, anchor="mm"):
    """Pega RGBA src en dst con anclaje (mm centro, mb centro-abajo, lt arriba-izq)."""
    w, h = src.size
    ox = {"l": 0, "m": w / 2, "r": w}[anchor[0]]
    oy = {"t": 0, "m": h / 2, "b": h}[anchor[1]]
    dst.alpha_composite(src, (int(round(x - ox)), int(round(y - oy)))) if 0 <= x - ox and 0 <= y - oy and x - ox + w <= dst.width and y - oy + h <= dst.height else _safe_paste(dst, src, int(round(x - ox)), int(round(y - oy)))


def _safe_paste(dst, src, x, y):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dst.width, x + src.width), min(dst.height, y + src.height)
    if x1 <= x0 or y1 <= y0:
        return
    dst.alpha_composite(src.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))


def np_over(dst, src, x, y):
    """Composicion alfa rapida de src (np uint8 RGBA) sobre dst (np uint8 RGB) en (x,y) arriba-izq."""
    h, w = src.shape[:2]
    H_, W_ = dst.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W_, x + w), min(H_, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    a = s[..., 3:4].astype(np.uint16)
    region = dst[y0:y1, x0:x1]
    region[:] = ((s[..., :3].astype(np.uint16) * a + region.astype(np.uint16) * (255 - a)) // 255).astype(np.uint8)
