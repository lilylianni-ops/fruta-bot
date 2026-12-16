"""Graficos emergentes (calendario, numeros gigantes, flechas, cortes transversales, globos de dialogo) y subtitulos palabra a palabra."""
import math, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from .gfx import rgb, shade, canvas, font, text_size, outlined_text, emoji, INK, W, H

OUT = (20, 20, 22, 255)


def ease_pop(t, dur=0.28):
    """Escala con rebote: 0 -> 1.18 -> 1."""
    if t <= 0:
        return 0.0
    if t >= dur:
        return 1.0
    x = t / dur
    return 1 + 0.18 * math.sin(math.pi * x) if x > 0.5 else (x / 0.5) * 1.18 ** (x / 0.5)


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def _wrap(txt, f, maxw):
    words, lines, cur = txt.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if text_size(t, f)[0] <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


@functools.lru_cache(maxsize=256)
def bubble(text, maxw=620, tail="down", tail_x=0.5):
    f = font(46, "Bold")
    lines = _wrap(text, f, maxw - 70)
    lh = 58
    tw = max(text_size(l, f)[0] for l in lines)
    bw, bh = tw + 70, lh * len(lines) + 46
    im = canvas(bw + 20, bh + 70)
    d = ImageDraw.Draw(im)
    o = 7
    tx = 10 + bw * tail_x
    d.rounded_rectangle([10 - o, 10 - o, 10 + bw + o, 10 + bh + o], 34 + o, fill=OUT)
    d.polygon([(tx - 34, 10 + bh - 4), (tx + 26, 10 + bh - 4), (tx - 6, 10 + bh + 56)], fill=OUT)
    d.rounded_rectangle([10, 10, 10 + bw, 10 + bh], 34, fill=(255, 255, 255, 255))
    d.polygon([(tx - 22, 10 + bh - 8), (tx + 14, 10 + bh - 8), (tx - 6, 10 + bh + 40)], fill=(255, 255, 255, 255))
    for i, l in enumerate(lines):
        lw, _, b = text_size(l, f)
        d.text((10 + bw / 2 - lw / 2 - b[0], 10 + 23 + i * lh - b[1] + 6), l, font=f, fill=OUT)
    return im


@functools.lru_cache(maxsize=128)
def calendar(title, value, color="#e03b33"):
    w, h = 330, 330
    im = canvas(w + 30, h + 50)
    d = ImageDraw.Draw(im)
    x0, y0 = 15, 30
    d.rounded_rectangle([x0 + 8, y0 + 12, x0 + w + 8, y0 + h + 12], 26, fill=(0, 0, 0, 70))
    d.rounded_rectangle([x0 - 6, y0 - 6, x0 + w + 6, y0 + h + 6], 30, fill=OUT)
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], 26, fill=(255, 255, 255, 255))
    d.rounded_rectangle([x0, y0, x0 + w, y0 + 100], 26, fill=rgb(color))
    d.rectangle([x0, y0 + 70, x0 + w, y0 + 100], fill=rgb(color))
    d.line([(x0, y0 + 100), (x0 + w, y0 + 100)], fill=OUT, width=6)
    for k in (0.28, 0.72):
        d.rounded_rectangle([x0 + w * k - 10, 4, x0 + w * k + 10, y0 + 30], 10, fill=rgb("#555b63"), outline=OUT, width=4)
    ft = font(54 if len(title) < 8 else int(54 * 8 / len(title)))
    tw, th, b = text_size(title, ft)
    d.text((x0 + w / 2 - tw / 2 - b[0], y0 + 50 - th / 2 - b[1]), title, font=ft, fill=(255, 255, 255, 255))
    sz = 150 if len(value) <= 3 else max(60, int(150 * 3 / len(value)))
    fv = font(sz, "Black")
    tw, th, b = text_size(value, fv)
    d.text((x0 + w / 2 - tw / 2 - b[0], y0 + 100 + (h - 100) / 2 - th / 2 - b[1]), value, font=fv, fill=rgb("#26282e"))
    return im


@functools.lru_cache(maxsize=128)
def big_text(value, color="#ffd23f", icon=None, size=150):
    t = outlined_text(value, size, fill=color, stroke=int(size * 0.12), weight="Black")
    if icon:
        e = emoji(icon, int(size * 1.05))
        if e is not None:
            im = canvas(t.width + e.width + 20, max(t.height, e.height))
            im.alpha_composite(e, (0, (im.height - e.height) // 2))
            im.alpha_composite(t, (e.width + 20, (im.height - t.height) // 2))
            return im
    return t


@functools.lru_cache(maxsize=64)
def label(text, icon=None, bg="#ffffff", fg="#26282e"):
    f = font(64, "Black")
    tw, th, b = text_size(text, f)
    e = emoji(icon, 90) if icon else None
    ew = (e.width + 20) if e is not None else 0
    w, h = tw + ew + 80, 130
    im = canvas(w + 20, h + 24)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([16, 20, w + 16, h + 20], 40, fill=(0, 0, 0, 70))
    d.rounded_rectangle([4, 4, w + 4, h + 4], 44, fill=OUT)
    d.rounded_rectangle([11, 11, w - 3, h - 3], 38, fill=rgb(bg))
    if e is not None:
        im.alpha_composite(e, (40, int(h / 2 + 4 - e.height / 2)))
    d.text((40 + ew - b[0], h / 2 + 4 - th / 2 - b[1]), text, font=f, fill=rgb(fg))
    return im


def cross(icon=None, text=None, prog=1.0):
    base = emoji(icon, 300) if icon else None
    if base is None:
        base = big_text(text or "X", "#ffffff", None, 120) if text else canvas(300, 300)
    im = canvas(max(base.width, 300) + 40, max(base.height, 300) + 40)
    im.alpha_composite(base, ((im.width - base.width) // 2, (im.height - base.height) // 2))
    d = ImageDraw.Draw(im)
    w, h = im.size
    for (a, b), p in (((((30, 30), (w - 30, h - 30))), min(1, prog * 2)), ((((w - 30, 30), (30, h - 30))), max(0, prog * 2 - 1))):
        if p <= 0:
            continue
        e = (a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p)
        d.line([a, e], fill=OUT, width=58)
        d.line([a, e], fill=rgb("#e5322d"), width=40)
    return im


@functools.lru_cache(maxsize=32)
def check(text=""):
    im = canvas(260, 260)
    d = ImageDraw.Draw(im)
    d.ellipse([8, 8, 252, 252], fill=OUT); d.ellipse([18, 18, 242, 242], fill=rgb("#34c25a"))
    d.line([(70, 135), (115, 180), (195, 85)], fill=OUT, width=40, joint="curve")
    d.line([(70, 135), (115, 180), (195, 85)], fill=(255, 255, 255, 255), width=26, joint="curve")
    if not text:
        return im
    t = big_text(text, "#ffffff", None, 90)
    out = canvas(max(im.width, t.width), im.height + t.height)
    out.alpha_composite(im, ((out.width - im.width) // 2, 0)); out.alpha_composite(t, ((out.width - t.width) // 2, im.height - 10))
    return out


def arrow(direction="right", color="#ff8a1f", length=520, prog=1.0, text=""):
    """Flecha plana gigante con borde negro (para las explicaciones)."""
    L = max(60, int(length * ease_out(prog)))
    th, hw, hl = 70, 150, 150
    im = canvas(L + 40, hw + 60)
    d = ImageDraw.Draw(im)
    cy = im.height / 2
    body_end = max(20, L - hl)
    pts = [(20, cy - th / 2), (body_end, cy - th / 2), (body_end, cy - hw / 2), (20 + L, cy), (body_end, cy + hw / 2), (body_end, cy + th / 2), (20, cy + th / 2)]
    d.polygon(pts, fill=rgb(color), outline=OUT, width=9)
    rot = {"right": 0, "up": 90, "left": 180, "down": 270}.get(direction, 0)
    if rot:
        im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    if text:
        t = big_text(text, "#ffffff", None, 80)
        out = canvas(max(im.width, t.width), im.height + t.height + 10)
        out.alpha_composite(t, ((out.width - t.width) // 2, 0)); out.alpha_composite(im, ((out.width - im.width) // 2, t.height + 10))
        return out
    return im


def bars(items, prog=1.0):
    """items: [(etiqueta, valor, emoji)] -> panel con barras que crecen."""
    n = len(items)
    w, rowh = 900, 170
    im = canvas(w + 30, rowh * n + 60)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([6, 6, w + 18, rowh * n + 48], 40, fill=OUT)
    d.rounded_rectangle([14, 14, w + 10, rowh * n + 40], 34, fill=(255, 255, 255, 245))
    mx = max(float(v) for _, v, _ in items) or 1
    cols = ["#3b82f6", "#e5322d", "#34c25a", "#f2a516"]
    f = font(54, "Black")
    for i, (lab, v, ic) in enumerate(items):
        y = 40 + i * rowh
        e = emoji(ic, 80) if ic else None
        if e is not None:
            im.alpha_composite(e, (40, y + 10))
        d.text((140, y + 2), str(lab), font=font(44, "Bold"), fill=OUT)
        bw = int((w - 200) * (float(v) / mx) * ease_out(prog - i * 0.15))
        if bw > 10:
            d.rounded_rectangle([140, y + 70, 140 + bw, y + 130], 18, fill=rgb(cols[i % 4]), outline=OUT, width=6)
    return im


def cross_section(top="#cfeaf7", bottom="#1f6fb8", label_top="", label_bottom="", wave=0.0, phase=0.0, crack=0.0, obj=None):
    """Vista de corte (rayos X): capa superior + capa inferior + onda + grieta, con objeto encima."""
    w, h = 960, 640
    im = canvas(w + 20, h + 20)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 4, w + 16, h + 16], 36, fill=OUT)
    d.rounded_rectangle([12, 12, w + 8, h + 8], 30, fill=rgb("#bfe4f8"))
    surf = 300
    def ice_y(x):
        return surf + wave * 38 * math.sin((x / w) * 2 * math.pi * 1.5 - phase)
    pts = [(x, ice_y(x)) for x in range(12, w + 9, 8)]
    d.polygon([(12, h + 8), *[(x, y + 70) for x, y in pts], (w + 8, h + 8)], fill=rgb(bottom))
    d.polygon([*pts, *[(x, y + 70) for x, y in reversed(pts)]], fill=rgb(top), outline=OUT, width=6)
    if crack > 0:
        cx = w * 0.62
        zz = [(cx, ice_y(cx)), (cx + 18, ice_y(cx) + 25 * crack), (cx - 10, ice_y(cx) + 48 * crack), (cx + 8, ice_y(cx) + 72 * crack)]
        d.line(zz, fill=OUT, width=8)
    if obj is not None:
        ow, oh = obj.size
        k = 360 / ow
        o2 = obj.resize((int(ow * k), int(oh * k)), Image.LANCZOS)
        ox = int(w * 0.62 - o2.width / 2)
        im.alpha_composite(o2, (ox, int(ice_y(w * 0.62) - o2.height + 6)))
    for txt, y, col in ((label_top, surf + 22, "#26282e"), (label_bottom, h - 90, "#ffffff")):
        if txt:
            t = outlined_text(txt, 52, fill=col if col == "#ffffff" else "#ffffff", stroke=7, weight="Black", shadow=False)
            im.alpha_composite(t, (40, int(y)))
    return im


@functools.lru_cache(maxsize=512)
def caption(text, size=74):
    return outlined_text(text, size, fill="#ffffff", stroke=int(size * 0.15), weight="ExtraBold", shadow=False)


def chunk_words(words, max_words=3, max_chars=15):
    """words: [(start, end, text)] -> [(start, end, texto)] en grupos de 1-3 palabras."""
    out, cur = [], []
    for w in words:
        t = " ".join(x[2] for x in cur + [w])
        if cur and (len(cur) >= max_words or len(t) > max_chars or cur[-1][2][-1:] in ",.?!;:"):
            out.append(cur); cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    res = []
    for i, g in enumerate(out):
        end = out[i + 1][0][0] if i + 1 < len(out) else g[-1][1] + 0.3
        res.append((g[0][0], end, " ".join(x[2] for x in g)))
    return res
