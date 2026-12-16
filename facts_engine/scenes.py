"""Escenarios 2.5D: cielo, colinas, arboles low-poly, suelo con textura y pasto en primer plano.
build(name, seed) -> dict(back=RGBA (fondo opaco), fg=RGBA|None, hy=horizonte, kind)"""
import math, random, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from . import props as P
from .gfx import rgb, shade, canvas, vgrad, mix

LW, LH = 1296, 2304  # capa del mundo (20 % mas grande que el cuadro para mover la camara)
SETTINGS = ["ice", "field", "airport", "terminal", "office", "city", "sea", "road", "desert", "factory", "farm", "beach", "mountain"]


def _sky(img, hy, top="#2f7fd6", bot="#a8d8f5"):
    img.alpha_composite(vgrad(LW, int(hy) + 40, [(0, top), (0.7, mix(top, bot, 0.65)), (1, bot)]), (0, 0))


def _clouds(img, hy, rnd, n=4):
    for k in range(n):
        c, a = P.cloud(rnd.randint(220, 420), seed=rnd.randint(0, 999))
        x = rnd.uniform(-0.1, 1.0) * LW
        y = rnd.uniform(0.06, 0.55) * hy
        img.alpha_composite(c, (int(x - a[0]), int(y - a[1])))


def _hills(img, hy, rnd, cols=("#a9cf86", "#8fc26a"), amp=(60, 90), blur=3):
    for i, c in enumerate(cols):
        lay = canvas(LW, LH)
        d = ImageDraw.Draw(lay)
        ph = rnd.uniform(0, 6.28); ph2 = rnd.uniform(0, 6.28)
        pts = [(x, hy - amp[i] * (0.55 + 0.45 * math.sin(x / LW * 3.1 + ph)) - 25 * math.sin(x / LW * 7.3 + ph2) + i * 25) for x in range(0, LW + 9, 8)]
        d.polygon(pts + [(LW, hy + 10), (0, hy + 10)], fill=rgb(c))
        d.line(pts, fill=(20, 20, 22, 255), width=5)
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur)))


def _tree_row(img, y, rnd, n=7, size=(90, 150), blur=1.2):
    lay = canvas(LW, LH)
    xs = sorted(rnd.uniform(0, LW) for _ in range(n))
    for x in xs:
        t, a = P.tree(rnd.randint(*size), seed=rnd.randint(0, 99))
        lay.alpha_composite(t, (int(x - a[0]), int(y - a[1] + rnd.uniform(-6, 6))))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur)) if blur else lay)


def _ground(img, y0, top="#bfe07a", bot="#5ea42c", rnd=None, blades=True, stripes=False):
    h = LH - int(y0)
    g = vgrad(LW, h, [(0, top), (0.35, mix(top, bot, 0.5)), (1, bot)])
    arr = np.array(g).astype(np.int16)
    noise = np.random.default_rng(rnd.randint(0, 9999) if rnd else 1).normal(0, 7, (h, LW, 1))
    arr[..., :3] = np.clip(arr[..., :3] + noise, 0, 255)
    g = Image.fromarray(arr.astype(np.uint8), "RGBA")
    if stripes:
        d = ImageDraw.Draw(g)
        for k in range(-8, 9):
            xb = LW / 2 + k * 260
            d.polygon([(LW / 2 + k * 30, 0), (LW / 2 + k * 30 + 15, 0), (xb + 130, h), (xb, h)], fill=(255, 255, 255, 14))
    if blades:
        d = ImageDraw.Draw(g)
        r = rnd or random.Random(3)
        for _ in range(5000):
            yy = r.uniform(0, h) ** 1.0
            x = r.uniform(0, LW)
            ln = 3 + yy / h * 26
            c = shade(mix(top, bot, yy / h), r.uniform(0.85, 1.25))
            d.line([(x, yy), (x + r.uniform(-4, 4), yy - ln)], fill=c, width=max(1, int(1 + yy / h * 3)))
    img.alpha_composite(g, (0, int(y0)))


def fg_grass(seed, top_frac=0.8, density=1.0, sides_only=False, palette=None):
    """Pasto alto en primer plano (desenfocado) que tapa las piernas, como en las referencias."""
    rnd = random.Random(seed)
    S = 2
    top = int(LH * top_frac)
    h = LH - top + 40
    im = Image.new("RGBA", (LW * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pal = palette or ["#9fcf3a", "#b6db4a", "#cfe35e", "#87c034", "#e0e874", "#76b02c", "#a9d444"]
    n = int(1900 * density)
    items = []
    for _ in range(n):
        x = rnd.uniform(-40, LW + 40)
        if sides_only and abs(x - LW / 2) < LW * 0.3:
            continue
        yb = h + rnd.uniform(0, 40)
        ht = rnd.uniform(0.35, 1.0) * h * 0.95
        items.append((yb - ht, x, yb, ht))
    items.sort()
    for _, x, yb, ht in items:
        lean = rnd.uniform(-0.35, 0.35) * ht
        w = rnd.uniform(5, 11)
        c = rgb(rnd.choice(pal))
        c = shade(c, rnd.uniform(0.8, 1.15))
        pts_l, pts_r = [], []
        for k in range(9):
            t = k / 8
            px = x + lean * t * t
            py = yb - ht * t
            ww = w * (1 - t) + 0.6
            pts_l.append(((px - ww / 2) * S, py * S)); pts_r.append(((px + ww / 2) * S, py * S))
        d.polygon(pts_l + pts_r[::-1], fill=c)
    for _ in range(int(40 * density)):  # florecitas
        x, y = rnd.uniform(0, LW), rnd.uniform(h * 0.3, h)
        if sides_only and abs(x - LW / 2) < LW * 0.3:
            continue
        r = rnd.uniform(4, 8)
        d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=rgb(rnd.choice(["#ffffff", "#fff27a", "#ff8fb1", "#c9a3ff"])))
    im = im.resize((LW, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.6))
    out = canvas(LW, LH)
    out.alpha_composite(im, (0, top - 40))
    return out


def _perspective_strip(img, hy, w_far, w_near, color, x_far=None, lines=True, dash="#ffffff"):
    d = ImageDraw.Draw(img)
    xf = LW / 2 if x_far is None else x_far
    d.polygon([(xf - w_far / 2, hy), (xf + w_far / 2, hy), (LW / 2 + w_near / 2, LH), (LW / 2 - w_near / 2, LH)], fill=rgb(color))
    if lines:
        for side in (-1, 1):
            d.line([(xf + side * w_far * 0.45, hy), (LW / 2 + side * w_near * 0.45, LH)], fill=rgb("#f4f4f4"), width=6)
            d.line([(xf + side * w_far * 0.5, hy), (LW / 2 + side * w_near * 0.5, LH)], fill=(20, 20, 22, 255), width=7)
        # discontinua central con perspectiva
        z = 0.0
        while z < 1:
            z2 = z + 0.04 + z * 0.08
            y1 = hy + (LH - hy) * (z ** 1.8); y2 = hy + (LH - hy) * (min(1, z + (z2 - z) * 0.5) ** 1.8)
            wd = 2 + 18 * z
            x1 = xf + (LW / 2 - xf) * z ** 1.8
            d.polygon([(x1 - wd / 2, y1), (x1 + wd / 2, y1), (x1 + wd / 2, y2), (x1 - wd / 2, y2)], fill=rgb(dash))
            z = z2


def _interior(img, hy, wall="#eef1f4", floor=("#dfe4e9", "#a9b2bc"), window=True, ceiling="#d7dde3", rnd=None, tiles=True):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, LW, LH], fill=rgb(wall))
    img.alpha_composite(vgrad(LW, int(hy * 0.12), [(0, shade(ceiling, 0.85)), (1, ceiling)]), (0, 0))
    if window:
        wy0, wy1 = hy * 0.22, hy * 0.92
        sky = vgrad(LW, int(wy1 - wy0), [(0, "#4a98e0"), (0.75, "#bfe4f8"), (0.76, "#9aa3ad"), (1, "#8c949d")])
        img.alpha_composite(sky, (0, int(wy0)))
        c, a = P.cloud(300, seed=rnd.randint(0, 99)); img.alpha_composite(c, (int(LW * 0.6), int(wy0 + 60)))
        pl, pa = P.plane(620); pl = pl.filter(ImageFilter.GaussianBlur(1.5))
        img.alpha_composite(pl, (int(LW * 0.15), int(wy0 + (wy1 - wy0) * 0.75 - pa[1])))
        for k in range(0, 8):
            x = k * LW / 7
            d.rectangle([x - 9, wy0, x + 9, wy1], fill=rgb("#c9d0d7"))
        d.rectangle([0, wy0 - 14, LW, wy0], fill=rgb("#c9d0d7")); d.rectangle([0, wy1, LW, wy1 + 18], fill=rgb("#b9c1c9"))
    fl = vgrad(LW, LH - int(hy), [(0, floor[0]), (1, floor[1])])
    img.alpha_composite(fl, (0, int(hy)))
    d = ImageDraw.Draw(img)
    if tiles:
        for k in range(-12, 13):
            d.line([(LW / 2 + k * 60, hy), (LW / 2 + k * 420, LH)], fill=shade(floor[1], 0.93), width=3)
        z = 0.02
        while z < 1:
            y = hy + (LH - hy) * z ** 1.6
            d.line([(0, y), (LW, y)], fill=shade(floor[1], 0.93), width=3)
            z += 0.07 + z * 0.12
    # reflejo suave
    d.rectangle([0, hy, LW, hy + 6], fill=shade(wall, 0.8))


@functools.lru_cache(maxsize=24)
def build(name, seed=0, blur_bg=0):
    rnd = random.Random(f"{name}-{seed}")
    img = canvas(LW, LH)
    fg = None
    hy = LH * 0.42
    kind = "out"
    if name in ("field", "farm", "airport", "road", "mountain"):
        _sky(img, hy)
        _clouds(img, hy, rnd, 4)
        if name == "mountain":
            d = ImageDraw.Draw(img)
            for k in range(4):
                x = rnd.uniform(0, LW); hh = rnd.uniform(380, 620)
                d.polygon([(x - 420, hy), (x, hy - hh), (x + 420, hy)], fill=rgb(rnd.choice(["#7f93ad", "#8ea2bb", "#6f84a0"])))
                d.polygon([(x - 110, hy - hh * 0.74), (x, hy - hh), (x + 110, hy - hh * 0.74), (x + 30, hy - hh * 0.7), (x - 40, hy - hh * 0.76)], fill=rgb("#f6f8fb"))
        _hills(img, hy, rnd)
        if name == "airport":
            t, a = P.terminal(900); img.alpha_composite(t.filter(ImageFilter.GaussianBlur(1)), (int(LW * 0.05), int(hy - a[1] + 8)))
            tw, ta = P.tower(330); img.alpha_composite(tw.filter(ImageFilter.GaussianBlur(1)), (int(LW * 0.82 - ta[0]), int(hy - ta[1] + 8)))
            _tree_row(img, hy + 6, rnd, 4, (70, 110))
        elif name == "farm":
            hs, ha = P.house(300); img.alpha_composite(hs.filter(ImageFilter.GaussianBlur(1)), (int(LW * 0.68 - ha[0]), int(hy - ha[1] + 10)))
            _tree_row(img, hy + 8, rnd, 6)
        else:
            _tree_row(img, hy + 8, rnd, 8)
        _ground(img, hy, rnd=rnd, stripes=name == "airport")
        if name == "airport":
            _perspective_strip(img, hy, 380, 2600, "#6d737b")
            fg = fg_grass(seed, 0.86, 0.6, sides_only=True)
        elif name == "road":
            _perspective_strip(img, hy, 80, 1500, "#5b6068", dash="#f2c230")
            fg = fg_grass(seed, 0.84, 0.7, sides_only=True)
        else:
            if name == "farm":
                f, fa = P.fence(LW + 200, 70); img.alpha_composite(f, (-100, int(hy + 60)))
            fg = fg_grass(seed, 0.78, 1.0)
    elif name == "ice":
        _sky(img, hy, "#4f8fd0", "#dcefff")
        d = ImageDraw.Draw(img)
        for k in range(5):
            x = rnd.uniform(-100, LW + 100); hh = rnd.uniform(300, 560)
            pts = [(x - 460, hy), (x, hy - hh), (x + 460, hy)]
            d.polygon(pts, fill=rgb(rnd.choice(["#7d92ad", "#8aa0bb", "#6f86a3"])), outline=(20, 20, 22, 255), width=5)
            d.polygon([(x - 120, hy - hh * 0.74), (x, hy - hh), (x + 120, hy - hh * 0.74), (x + 35, hy - hh * 0.68), (x - 40, hy - hh * 0.77)], fill=rgb("#f6f8fb"))
        lay = canvas(LW, LH)
        for _ in range(14):
            t, a = P.pine(rnd.randint(70, 130), rnd.randint(0, 99)); lay.alpha_composite(t, (int(rnd.uniform(0, LW) - a[0]), int(hy + 4 - a[1])))
        img.alpha_composite(lay)
        ice = vgrad(LW, int(LH - hy), [(0, "#e9f6fd"), (0.5, "#bfe0f2"), (1, "#8cc3e3")])
        img.alpha_composite(ice, (0, int(hy)))
        d = ImageDraw.Draw(img)
        d.line([(0, hy), (LW, hy)], fill=(20, 20, 22, 255), width=5)
        for _ in range(70):
            z = rnd.random(); y = hy + (LH - hy) * z ** 1.4; x = rnd.uniform(0, LW); ln = 20 + 160 * z
            d.line([(x, y), (x + ln, y + rnd.uniform(-8, 8))], fill=(255, 255, 255, 170), width=max(2, int(5 * z)))
        d = ImageDraw.Draw(img)
        wf, wn = 150, 1250
        d.polygon([(LW / 2 - wf / 2, hy), (LW / 2 + wf / 2, hy), (LW / 2 + wn / 2, LH), (LW / 2 - wn / 2, LH)], fill=rgb("#a7c3d6"))
        for side in (-1, 1):
            for off, col, wd in ((0.5, "#ffffff", 26), (0.53, "#e3f1fa", 16)):
                d.line([(LW / 2 + side * wf * off, hy), (LW / 2 + side * wn * off, LH)], fill=rgb(col), width=wd)
            for tr in (0.22, 0.3):
                d.line([(LW / 2 + side * wf * tr, hy), (LW / 2 + side * wn * tr, LH)], fill=rgb("#93b2c7"), width=10)
        lay = canvas(LW, LH)
        for side in (-1, 1):
            for k in range(6):
                z = (k + 1.5) / 8
                y = hy + (LH - hy) * z ** 1.6
                x = LW / 2 + side * (wf / 2 + (wn / 2 - wf / 2) * z ** 1.6 + 120 + 260 * z)
                t, a = P.pine(int(140 + 520 * z ** 1.6), k + (side > 0) * 10)
                lay.alpha_composite(t, (int(x - a[0]), int(y - a[1])))
        img.alpha_composite(lay)
    elif name == "beach" or name == "sea":
        _sky(img, hy, "#2b86dc", "#bfe6fa")
        _clouds(img, hy, rnd, 3)
        sea = vgrad(LW, int(LH - hy), [(0, "#5cc0ea"), (0.5, "#1f86c9"), (1, "#0f5c9a")])
        img.alpha_composite(sea, (0, int(hy)))
        d = ImageDraw.Draw(img)
        for _ in range(260):
            z = rnd.random()
            y = hy + (LH - hy) * z ** 1.5
            x = rnd.uniform(0, LW); ln = 8 + 70 * z
            d.line([(x, y), (x + ln, y)], fill=(255, 255, 255, int(70 + 120 * z)), width=max(1, int(1 + 4 * z)))
        if name == "beach":
            sand = canvas(LW, LH); sd = ImageDraw.Draw(sand)
            pts = [(x, LH * 0.66 + 40 * math.sin(x / 210.0)) for x in range(0, LW + 9, 9)]
            sd.polygon(pts + [(LW, LH), (0, LH)], fill=rgb("#f2dca2"))
            img.alpha_composite(sand)
            img.alpha_composite(vgrad(LW, int(LH * 0.3), [(0, (242, 220, 162, 0)), (1, (214, 182, 120, 255))]), (0, int(LH * 0.7)))
        else:
            dock = canvas(LW, LH); dd = ImageDraw.Draw(dock)
            for k in range(9):
                y = LH * 0.74 + k * 70
                dd.rectangle([0, y, LW, y + 64], fill=shade("#b07a4a", 1.0 - k * 0.03))
                dd.line([(0, y + 64), (LW, y + 64)], fill=rgb("#6e4526"), width=6)
            img.alpha_composite(dock)
    elif name == "desert":
        _sky(img, hy, "#3b8fd9", "#f8dfa8")
        d = ImageDraw.Draw(img)
        d.ellipse([LW * 0.65, hy * 0.25, LW * 0.65 + 180, hy * 0.25 + 180], fill=rgb("#fff1b8"))
        _hills(img, hy, rnd, ("#e8c48a", "#ddb06c"), (90, 120), 2)
        _ground(img, hy, "#f1d49a", "#d5a35c", rnd, blades=False)
    elif name == "city":
        _sky(img, hy, "#3a86d6", "#cfe7f6")
        _clouds(img, hy, rnd, 3)
        far = canvas(LW, LH)
        for k in range(14):
            b, a = P.building(rnd.randint(260, 520), seed=rnd.randint(0, 999), color=rnd.choice(["#b8c6d6", "#a9b9cb", "#c4cfdb"]))
            far.alpha_composite(b, (int(k * LW / 12 - 60), int(hy - a[1] + 5)))
        img.alpha_composite(far.filter(ImageFilter.GaussianBlur(2)))
        for side in (0, 1):
            for k in range(2):
                b, a = P.building(rnd.randint(700, 1000), seed=rnd.randint(0, 999))
                x = (-b.width * 0.45 + k * 170) if side == 0 else (LW - b.width * 0.55 - k * 170)
                img.alpha_composite(b, (int(x), int(hy + 60 - a[1])))
        _ground(img, hy, "#c9ccd1", "#9ea4ac", rnd, blades=False)
        _perspective_strip(img, hy, 240, 1900, "#4d535b", dash="#f4f4f4")
        kind = "street"
    elif name == "terminal":
        hy = LH * 0.5
        _interior(img, hy, rnd=rnd)
        s, a = P.sign(380, "EQUIPAJE", "#f2c230")
        s = s.crop((0, 0, s.width, int(s.height * 0.52)))
        img.alpha_composite(s, (int(LW * 0.6), int(hy * 0.08)))
        kind = "in"
    elif name == "office":
        hy = LH * 0.52
        _interior(img, hy, wall="#f1e4cc", floor=("#c99a6a", "#8f6237"), rnd=rnd, tiles=False)
        d = ImageDraw.Draw(img)
        for k in range(12):
            y = hy + (LH - hy) * (k / 12) ** 1.4
            d.line([(0, y), (LW, y)], fill=rgb("#7e532c"), width=3)
        c, a = P.clock_wall(150); img.alpha_composite(c, (int(LW * 0.1), int(hy * 0.05)))
        kind = "in"
    elif name == "factory":
        hy = LH * 0.5
        _interior(img, hy, wall="#c7ccd2", floor=("#9aa1a9", "#6c737b"), window=False, rnd=rnd, tiles=False)
        d = ImageDraw.Draw(img)
        for k in range(0, LW, 80):
            d.polygon([(k, hy - 40), (k + 40, hy - 40), (k + 80, hy), (k + 40, hy)], fill=rgb("#f2c230"))
        for k in range(4):
            x = 120 + k * 320
            d.rectangle([x, hy * 0.35, x + 200, hy - 40], fill=rgb("#8e979f"))
            d.rectangle([x + 20, hy * 0.4, x + 180, hy * 0.55], fill=rgb("#5d666e"))
        kind = "in"
    else:
        return build("field", seed, blur_bg)
    return dict(back=img, fg=fg, hy=hy, kind=kind, name=name)


def blurred_back(name, seed, radius):
    sc = build(name, seed)
    if radius <= 0:
        return sc["back"]
    return _blur_cache(name, seed, radius)


@functools.lru_cache(maxsize=24)
def _blur_cache(name, seed, radius):
    return build(name, seed)["back"].filter(ImageFilter.GaussianBlur(radius))
