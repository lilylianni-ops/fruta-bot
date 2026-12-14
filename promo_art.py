"""Motor de arte del video promocional (1080x1920): tarjetas brillantes con sombra, texto 3D, telefono con chat en perspectiva,
robot, reloj, logo de WhatsApp, QR y fondos con parallax. 100 % numpy + OpenCV + PIL: gratis, sin IA, en CPU."""
import math, random, json, subprocess
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
_c = {}


def font(sz, bold=True):
    k = ("f", sz, bold)
    if k not in _c:
        _c[k] = ImageFont.truetype(FONT_B if bold else FONT_R, sz)
    return _c[k]


def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def mix(c1, c2, t):
    return tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3)) + (255,)


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def pop(x):
    """0 -> 1 con rebote (overshoot)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    c1 = 1.9
    return 1 + (c1 + 1) * (x - 1) ** 3 + c1 * (x - 1) ** 2


def to_bgra_pm(im):
    a = np.asarray(im.convert("RGBA"), dtype=np.uint8)
    pm = a.astype(np.uint16)
    pm[..., :3] = pm[..., :3] * pm[..., 3:4] // 255
    out = np.empty_like(a)
    out[..., 0], out[..., 1], out[..., 2], out[..., 3] = pm[..., 2], pm[..., 1], pm[..., 0], a[..., 3]
    return out


def _comp(fr, patch, x0, y0):
    h, w = patch.shape[:2]
    x1, y1 = x0 + w, y0 + h
    cx0, cy0, cx1, cy1 = max(x0, 0), max(y0, 0), min(x1, fr.shape[1]), min(y1, fr.shape[0])
    if cx1 <= cx0 or cy1 <= cy0:
        return
    p = patch[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]
    roi = fr[cy0:cy1, cx0:cx1]
    a = 255 - p[..., 3:4].astype(np.uint16)
    roi[:] = np.minimum(255, p[..., :3].astype(np.uint16) + roi.astype(np.uint16) * a // 255).astype(np.uint8)


def blit(fr, spr, cx, cy, scale=1.0, angle=0.0, alpha=1.0, anchor=(0.5, 0.5)):
    if scale <= 0.01 or alpha <= 0.01:
        return
    h, w = spr.shape[:2]
    ax, ay = w * anchor[0], h * anchor[1]
    M = cv2.getRotationMatrix2D((ax, ay), angle, scale)
    M[0, 2] += cx - ax; M[1, 2] += cy - ay
    cs = np.array([[0, 0, 1], [w, 0, 1], [w, h, 1], [0, h, 1]], np.float32).T
    d = M @ cs
    x0, y0 = max(int(math.floor(d[0].min())), 0), max(int(math.floor(d[1].min())), 0)
    x1, y1 = min(int(math.ceil(d[0].max())), fr.shape[1]), min(int(math.ceil(d[1].max())), fr.shape[0])
    if x1 <= x0 or y1 <= y0:
        return
    M[0, 2] -= x0; M[1, 2] -= y0
    p = cv2.warpAffine(spr, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    if alpha < 1:
        p = (p.astype(np.float32) * alpha).astype(np.uint8)
    _comp(fr, p, x0, y0)


def warp3d(fr, spr, cx, cy, ry=0.0, rx=0.0, rz=0.0, scale=1.0, alpha=1.0, f=1500.0):
    """Sprite rectangular girado en 3D (perspectiva) alrededor de su centro."""
    h, w = spr.shape[:2]
    pts = np.array([[-w / 2, -h / 2, 0], [w / 2, -h / 2, 0], [w / 2, h / 2, 0], [-w / 2, h / 2, 0]], np.float32) * scale
    a, b, c = math.radians(ry), math.radians(rx), math.radians(rz)
    Ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    P = pts @ (Rz @ Rx @ Ry).T
    dst = np.stack([cx + P[:, 0] * f / (f + P[:, 2]), cy + P[:, 1] * f / (f + P[:, 2])], 1).astype(np.float32)
    x0, y0 = max(int(dst[:, 0].min()) - 2, 0), max(int(dst[:, 1].min()) - 2, 0)
    x1, y1 = min(int(dst[:, 0].max()) + 2, fr.shape[1]), min(int(dst[:, 1].max()) + 2, fr.shape[0])
    if x1 <= x0 or y1 <= y0:
        return
    src = np.array([[0, 0], [w, 0], [w, h], [0, h]], np.float32)
    M = cv2.getPerspectiveTransform(src, dst - np.array([x0, y0], np.float32))
    p = cv2.warpPerspective(spr, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    if alpha < 1:
        p = (p.astype(np.float32) * alpha).astype(np.uint8)
    _comp(fr, p, x0, y0)


# ---------------------------------------------------------------- sprites
def grad_img(w, h, c1, c2, vertical=True):
    t = np.linspace(0, 1, h if vertical else w, dtype=np.float32)
    a = np.array(c1[:3], np.float32)[None, :] * (1 - t[:, None]) + np.array(c2[:3], np.float32)[None, :] * t[:, None]
    arr = np.repeat(a[:, None, :], w, 1) if vertical else np.repeat(a[None, :, :], h, 0)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def shadow_of(mask, blur=18, off=(0, 16), opacity=110):
    sh = Image.new("L", mask.size, 0)
    sh.paste(mask.point(lambda v: v * opacity // 255), off)
    return sh.filter(ImageFilter.GaussianBlur(blur))


def card(w, h, r, c1, c2, gloss=True, border=None, pad=44, shadow=True):
    key = ("card", w, h, r, c1, c2, gloss, border, pad, shadow)
    if key in _c:
        return _c[key]
    S = 2
    big = Image.new("RGBA", ((w + 2 * pad) * S, (h + 2 * pad) * S), (0, 0, 0, 0))
    m = Image.new("L", big.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([pad * S, pad * S, (pad + w) * S, (pad + h) * S], r * S, fill=255)
    if shadow:
        big.paste((0, 0, 0, 255), (0, 0), shadow_of(m, 16 * S, (0, 14 * S), 120))
    g = grad_img(big.size[0], big.size[1], c1, c2).convert("RGBA")
    big.paste(g, (0, 0), m)
    d = ImageDraw.Draw(big)
    if gloss:
        gl = Image.new("RGBA", big.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(gl)
        gd.rounded_rectangle([(pad + 6) * S, (pad + 6) * S, (pad + w - 6) * S, (pad + h * 0.46) * S], max(r - 6, 4) * S, fill=(255, 255, 255, 70))
        gm = Image.new("L", big.size, 0); ImageDraw.Draw(gm).rounded_rectangle([pad * S, pad * S, (pad + w) * S, (pad + h) * S], r * S, fill=255)
        gl.putalpha(Image.composite(gl.getchannel("A"), Image.new("L", big.size, 0), gm))
        big = Image.alpha_composite(big, gl)
        d = ImageDraw.Draw(big)
    if border:
        d.rounded_rectangle([pad * S, pad * S, (pad + w) * S, (pad + h) * S], r * S, outline=border, width=4 * S)
    out = to_bgra_pm(big.resize((w + 2 * pad, h + 2 * pad), Image.LANCZOS))
    _c[key] = out
    return out


def wrap_text(txt, f, maxw):
    words, lines, cur = txt.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if f.getbbox(t)[2] <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w_
    if cur:
        lines.append(cur)
    return lines


def text3d(txt, size, top=(255, 255, 255), bot=(255, 220, 80), depth=None, outline=None, maxw=None, line_gap=1.08, align="center", extrude=(60, 30, 110), wrap=False):
    depth = depth if depth is not None else max(6, size // 9)
    outline = outline if outline is not None else max(4, size // 16)
    key = ("t3", txt, size, top, bot, depth, outline, maxw, align, extrude, wrap)
    if key in _c:
        return _c[key]
    f = font(size)
    if maxw and wrap:
        lines = wrap_text(txt, f, maxw)
    else:
        lines = txt.split("\n")
        while maxw and size > 30 and max(f.getbbox(l_)[2] for l_ in lines) + 80 > maxw:
            size -= 3; f = font(size)
            depth = max(6, size // 9) if depth is None else depth
    lh = int(size * line_gap)
    tw = max(f.getbbox(l_)[2] for l_ in lines)
    pad = depth + outline + 36
    w, h = tw + 2 * pad, lh * len(lines) + 2 * pad
    m_fill = Image.new("L", (w, h), 0); m_out = Image.new("L", (w, h), 0)
    df, do = ImageDraw.Draw(m_fill), ImageDraw.Draw(m_out)
    for i, l_ in enumerate(lines):
        lw = f.getbbox(l_)[2]
        x = pad + ((tw - lw) // 2 if align == "center" else 0)
        y = pad + i * lh
        df.text((x, y), l_, font=f, fill=255)
        do.text((x, y), l_, font=f, fill=255, stroke_width=outline)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    im.paste((0, 0, 0, 255), (0, 0), shadow_of(m_out, 10, (0, depth + 8), 150))
    ex = Image.new("RGBA", (w, h), (*extrude, 255))
    for k in range(depth, 0, -1):
        im.paste(ex, (int(k * 0.35), k), m_out)
    im.paste((18, 18, 28, 255), (0, 0), m_out)
    g = grad_img(w, h, top, bot).convert("RGBA")
    im.paste(g, (0, 0), m_fill)
    gl = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    gm = Image.new("L", (w, h), 0)
    ImageDraw.Draw(gm).rectangle([0, pad, w, pad + lh * len(lines) * 0.42], fill=70)
    gl.putalpha(Image.composite(gm, Image.new("L", (w, h), 0), m_fill))
    im = Image.alpha_composite(im, gl)
    out = to_bgra_pm(im)
    _c[key] = out
    return out


def emoji_pil(ch, size=200):
    k = ("emp", ch, size)
    if k not in _c:
        import tempfile
        import captions
        p = Path(tempfile.gettempdir()) / f"promo_em_{abs(hash(ch)) % 10**8}_{size}.png"
        try:
            png = captions.emoji_png(ch, p, size=size)
            im = Image.open(png).convert("RGBA").resize((size, size), Image.LANCZOS) if png else None
        except Exception:
            im = None
        if im is None:
            im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            d = ImageDraw.Draw(im); d.ellipse([10, 10, size - 10, size - 10], fill=(255, 255, 255, 230)); d.text((size // 3, size // 4), "*", font=font(size // 2), fill=(60, 60, 90, 255))
        _c[k] = im
    return _c[k]


def emoji_img(ch, size=200):
    k = ("em", ch, size)
    if k not in _c:
        _c[k] = to_bgra_pm(emoji_pil(ch, size))
    return _c[k]


def from_pm(arr):
    a = arr[..., 3:4].astype(np.float32)
    rgb = np.where(a > 0, arr[..., :3].astype(np.float32) * 255.0 / np.maximum(a, 1), 0).clip(0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb[..., 2], rgb[..., 1], rgb[..., 0], arr[..., 3]]), "RGBA")


def whatsapp_logo(size=360, pm=True):
    key = ("wa", size, pm)
    if key in _c:
        return _c[key]
    S = 3
    n = size * S
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    m = Image.new("L", (n, n), 0)
    ImageDraw.Draw(m).ellipse([int(n * .06), int(n * .06), int(n * .94), int(n * .94)], fill=255)
    im.paste((0, 0, 0, 255), (0, 0), shadow_of(m, 12 * S, (0, 10 * S), 120))
    g = grad_img(n, n, (80, 226, 120), (18, 140, 110)).convert("RGBA")
    im.paste(g, (0, 0), m)
    d = ImageDraw.Draw(im)
    cx, cy, R = n * 0.5, n * 0.48, n * 0.27
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(255, 255, 255, 255), width=int(n * 0.045))
    d.polygon([(n * 0.27, n * 0.74), (n * 0.285, n * 0.55), (n * 0.40, n * 0.67)], fill=(255, 255, 255, 255))   # cola del globo
    # telefono
    pw = int(n * 0.048)
    d.arc([cx - R * 0.55, cy - R * 0.55, cx + R * 0.55, cy + R * 0.55], 100, 200, fill=(255, 255, 255, 255), width=pw)
    for ang in (100, 200):
        x = cx + R * 0.55 * math.cos(math.radians(ang)); y = cy + R * 0.55 * math.sin(math.radians(ang))
        d.ellipse([x - pw * 0.75, y - pw * 0.75, x + pw * 0.75, y + pw * 0.75], fill=(255, 255, 255, 255))
    gl = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse([int(n * .12), int(n * .08), int(n * .88), int(n * .5)], fill=(255, 255, 255, 40))
    gl.putalpha(Image.composite(gl.getchannel("A"), Image.new("L", (n, n), 0), m))
    im = Image.alpha_composite(im, gl)
    out = to_bgra_pm(im.resize((size, size), Image.LANCZOS))
    _c[key] = out
    return out


def robot(accent, accent2, blink=False, size=520):
    key = ("robot", accent, accent2, blink, size)
    if key in _c:
        return _c[key]
    S = 2
    Wd, Hd = 520 * S, 640 * S
    im = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0))
    m = Image.new("L", (Wd, Hd), 0)
    md = ImageDraw.Draw(m)
    md.rounded_rectangle([110 * S, 90 * S, 410 * S, 330 * S], 70 * S, fill=255)            # cabeza
    md.rounded_rectangle([150 * S, 340 * S, 370 * S, 600 * S], 60 * S, fill=255)           # torso
    im.paste((0, 0, 0, 255), (0, 0), shadow_of(m, 14 * S, (0, 14 * S), 120))
    d = ImageDraw.Draw(im)
    body = grad_img(Wd, Hd, (250, 252, 255), (178, 190, 214)).convert("RGBA")
    hm = Image.new("L", (Wd, Hd), 0); ImageDraw.Draw(hm).rounded_rectangle([110 * S, 90 * S, 410 * S, 330 * S], 70 * S, fill=255)
    tm = Image.new("L", (Wd, Hd), 0); ImageDraw.Draw(tm).rounded_rectangle([150 * S, 340 * S, 370 * S, 600 * S], 60 * S, fill=255)
    im.paste(body, (0, 0), tm); im.paste(body, (0, 0), hm)
    d.rounded_rectangle([110 * S, 90 * S, 410 * S, 330 * S], 70 * S, outline=(30, 34, 60, 255), width=7 * S)
    d.rounded_rectangle([150 * S, 340 * S, 370 * S, 600 * S], 60 * S, outline=(30, 34, 60, 255), width=7 * S)
    d.line([(260 * S, 90 * S), (260 * S, 36 * S)], fill=(30, 34, 60, 255), width=9 * S)
    d.ellipse([238 * S, 8 * S, 282 * S, 52 * S], fill=accent, outline=(30, 34, 60, 255), width=6 * S)
    for sx in (110, 410):
        d.rounded_rectangle([(sx - 26) * S, 160 * S, (sx + 26) * S, 250 * S], 18 * S, fill=accent2, outline=(30, 34, 60, 255), width=6 * S)
    d.rounded_rectangle([150 * S, 130 * S, 370 * S, 290 * S], 50 * S, fill=(18, 24, 48, 255), outline=(30, 34, 60, 255), width=6 * S)
    for ex in (206, 314):
        if blink:
            d.line([((ex - 28) * S, 210 * S), ((ex + 28) * S, 210 * S)], fill=accent, width=9 * S)
        else:
            d.ellipse([(ex - 30) * S, 176 * S, (ex + 30) * S, 244 * S], fill=accent)
            d.ellipse([(ex - 12) * S, 190 * S, (ex + 2) * S, 204 * S], fill=(255, 255, 255, 230))
    d.arc([220 * S, 236 * S, 300 * S, 276 * S], 20, 160, fill=accent, width=7 * S)
    d.rounded_rectangle([190 * S, 400 * S, 330 * S, 520 * S], 26 * S, fill=(18, 24, 48, 255), outline=(30, 34, 60, 255), width=6 * S)
    d.ellipse([228 * S, 425 * S, 292 * S, 489 * S], fill=accent)
    d.text((244 * S, 436 * S), "24", font=font(34 * S), fill=(255, 255, 255, 255))
    gl = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0)); ImageDraw.Draw(gl).rounded_rectangle([130 * S, 100 * S, 390 * S, 190 * S], 50 * S, fill=(255, 255, 255, 60))
    gl.putalpha(Image.composite(gl.getchannel("A"), Image.new("L", (Wd, Hd), 0), hm)); im = Image.alpha_composite(im, gl)
    out = to_bgra_pm(im.resize((520 * size // 520, 640 * size // 520), Image.LANCZOS))
    _c[key] = out
    return out


def arm_sprite(color=(250, 252, 255)):
    k = ("arm",)
    if k not in _c:
        im = Image.new("RGBA", (200, 90), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([14, 20, 186, 70], 25, fill=(235, 240, 250, 255), outline=(30, 34, 60, 255), width=6)
        d.ellipse([140, 10, 196, 80], fill=(250, 252, 255, 255), outline=(30, 34, 60, 255), width=6)
        _c[k] = to_bgra_pm(im)
    return _c[k]


def clock_face(size, accent):
    k = ("clock", size, accent)
    if k in _c:
        return _c[k]
    S = 2; n = size * S
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    m = Image.new("L", (n, n), 0); ImageDraw.Draw(m).ellipse([int(n * .05), int(n * .05), int(n * .95), int(n * .95)], fill=255)
    im.paste((0, 0, 0, 255), (0, 0), shadow_of(m, 18 * S, (0, 16 * S), 130))
    g = grad_img(n, n, (255, 255, 255), (205, 215, 240)).convert("RGBA"); im.paste(g, (0, 0), m)
    d = ImageDraw.Draw(im)
    d.ellipse([int(n * .05), int(n * .05), int(n * .95), int(n * .95)], outline=accent, width=int(n * .05))
    c = n / 2
    for i in range(12):
        a = math.radians(i * 30)
        r1, r2 = n * 0.37, n * (0.43 if i % 3 else 0.41)
        d.line([(c + r1 * math.sin(a), c - r1 * math.cos(a)), (c + r2 * math.sin(a), c - r2 * math.cos(a))], fill=(30, 34, 60, 255), width=int(n * (0.022 if i % 3 else 0.034)))
    out = to_bgra_pm(im.resize((size, size), Image.LANCZOS))
    _c[k] = out
    return out


def draw_hands(face, t, accent):
    f = face.copy()
    n = f.shape[0]; c = n // 2
    mh = (t * 720.0) % 360; hh = (t * 60.0) % 360
    for ang, L, wd, col in ((hh, 0.25, 0.04, (30, 34, 60)), (mh, 0.36, 0.028, (30, 34, 60))):
        a = math.radians(ang)
        cv2.line(f, (c, c), (int(c + n * L * math.sin(a)), int(c - n * L * math.cos(a))), (*col[::-1], 255), max(3, int(n * wd)), cv2.LINE_AA)
    cv2.circle(f, (c, c), int(n * 0.04), (*accent[:3][::-1], 255), -1, cv2.LINE_AA)
    return f


def phone_base(w=620, h=1260, name="Bot", emoji="🤖", accent=(37, 211, 102)):
    key = ("phone", w, h, name, emoji, accent)
    if key in _c:
        return _c[key]
    S = 2
    n = (w * S, h * S)
    im = Image.new("RGBA", n, (0, 0, 0, 0))
    m = Image.new("L", n, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, n[0] - 1, n[1] - 1], 92 * S, fill=255)
    body = grad_img(n[0], n[1], (60, 62, 76), (14, 14, 20)).convert("RGBA"); im.paste(body, (0, 0), m)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, n[0] - 1, n[1] - 1], 92 * S, outline=(150, 156, 180, 255), width=4 * S)
    sc = Image.new("L", n, 0); ImageDraw.Draw(sc).rounded_rectangle([18 * S, 18 * S, (w - 18) * S, (h - 18) * S], 76 * S, fill=255)
    wall = Image.new("RGBA", n, (236, 229, 221, 255))
    wd = ImageDraw.Draw(wall)
    for yy in range(0, h, 90):
        for xx in range(0, w, 90):
            wd.ellipse([(xx + 20) * S, (yy + 20) * S, (xx + 34) * S, (yy + 34) * S], fill=(224, 216, 206, 255))
    im.paste(wall, (0, 0), sc)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([18 * S, 18 * S, (w - 18) * S, 190 * S], 76 * S, fill=(7, 94, 84, 255))
    d.rectangle([18 * S, 120 * S, (w - 18) * S, 190 * S], fill=(7, 94, 84, 255))
    d.ellipse([46 * S, 92 * S, 126 * S, 172 * S], fill=(255, 255, 255, 255))
    d.rounded_rectangle([140 * S, 100 * S, 480 * S, 140 * S], 10 * S, fill=None)
    d.text((142 * S, 94 * S), name[:30], font=font(36 * S), fill=(255, 255, 255, 255))
    d.text((142 * S, 142 * S), "en línea", font=font(26 * S, False), fill=(190, 240, 215, 255))
    d.rounded_rectangle([34 * S, (h - 120) * S, (w - 118) * S, (h - 40) * S], 40 * S, fill=(255, 255, 255, 255))
    d.text((70 * S, (h - 100) * S), "Escribe un mensaje", font=font(30 * S, False), fill=(150, 150, 150, 255))
    d.ellipse([(w - 104) * S, (h - 124) * S, (w - 30) * S, (h - 40) * S], fill=accent)
    d.polygon([((w - 82) * S, (h - 104) * S), ((w - 52) * S, (h - 82) * S), ((w - 82) * S, (h - 60) * S)], fill=(255, 255, 255, 255))
    d.rounded_rectangle([(w // 2 - 80) * S, 26 * S, (w // 2 + 80) * S, 58 * S], 16 * S, fill=(10, 10, 14, 255))
    base = im.resize((w, h), Image.LANCZOS)
    av = Image.open(__import__("io").BytesIO(b"")) if False else None
    em = emoji_img(emoji, 64)
    arr = np.asarray(base).copy()                         # RGBA straight
    bgr = arr[..., [2, 1, 0]].copy(); alpha = arr[..., 3].copy()
    _comp(bgr, em, 54, 100)
    _c[key] = (bgr, alpha)
    return _c[key]


import re as _re
_EM = _re.compile(r"([\U0001F000-\U0001FFFF\u2600-\u27BF\u2B50\u23E9-\u23FA\u2B05-\u2B07])")


def _bub_lines(txt, size, maxw, bold=False):
    f = font(size, bold)
    out = []
    for para in txt.replace("\ufe0f", "").split("\n"):
        cur, w = [], 0
        for word in para.split(" "):
            toks = []
            for part in _EM.split(word):
                if not part:
                    continue
                toks.append(("e", part, int(size * 1.1)) if _EM.fullmatch(part) else ("t", part, int(f.getlength(part))))
            ww = sum(t[2] for t in toks)
            sp = int(f.getlength(" ")) if cur else 0
            if cur and w + sp + ww > maxw:
                out.append(cur); cur, w, sp = [], 0, 0
            if sp:
                cur.append(("t", " ", sp)); w += sp
            cur += toks; w += ww
        out.append(cur)
    return out


def _draw_tokens(im, d, ln, x, y, size, S, fill=(10, 14, 20, 255), bold=False):
    f2 = font(size * S, bold)
    for kind, sx, ww in ln:
        if kind == "t":
            d.text((x, y), sx, font=f2, fill=fill)
        else:
            e = emoji_pil(sx, 128).resize((int(size * 1.05) * S, int(size * 1.05) * S), Image.LANCZOS)
            im.alpha_composite(e, (int(x), int(y + size * 0.02 * S)))
        x += ww * S
    return x


def bubble(txt, who, accent_bot=(217, 253, 211), size=54, maxw=440):
    key = ("bub2", txt, who, accent_bot, size, maxw)
    if key in _c:
        return _c[key]
    lines = _bub_lines(txt, size, maxw)
    lh = int(size * 1.3)
    tw = max(sum(t[2] for t in l_) for l_ in lines)
    w, h = tw + 48, lh * len(lines) + 34
    pad = 14; S = 2
    im = Image.new("RGBA", ((w + 2 * pad) * S, (h + 2 * pad) * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col = (255, 255, 255, 255) if who == "c" else (*accent_bot, 255)
    sh = Image.new("L", im.size, 0); ImageDraw.Draw(sh).rounded_rectangle([pad * S, (pad + 3) * S, (pad + w) * S, (pad + h + 3) * S], 24 * S, fill=80)
    im.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(3 * S)))
    d.rounded_rectangle([pad * S, pad * S, (pad + w) * S, (pad + h) * S], 24 * S, fill=col, outline=(150, 170, 150, 255) if who == "b" else (200, 200, 200, 255), width=S * 2)
    if who == "c":
        d.polygon([(pad * S, (pad + 8) * S), ((pad - 12) * S, (pad + 8) * S), ((pad + 6) * S, (pad + 26) * S)], fill=col)
    else:
        d.polygon([((pad + w) * S, (pad + 8) * S), ((pad + w + 12) * S, (pad + 8) * S), ((pad + w - 6) * S, (pad + 26) * S)], fill=col)
    for i, ln in enumerate(lines):
        _draw_tokens(im, d, ln, (pad + 24) * S, (pad + 17 + i * lh) * S, size, S)
    out = to_bgra_pm(im.resize((w + 2 * pad, h + 2 * pad), Image.LANCZOS))
    _c[key] = out
    return out


def pic_card(title, rows, size=46, w=450):
    """Imagen recibida en el chat: lista de precios (filas 'texto|precio')."""
    key = ("pic", title, tuple(rows), size, w)
    if key in _c:
        return _c[key]
    S, pad = 2, 14
    lh = int(size * 1.5)
    hh = int(size * 1.6)
    h = hh + lh * len(rows) + 22
    im = Image.new("RGBA", ((w + 2 * pad) * S, (h + 2 * pad) * S), (0, 0, 0, 0))
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle([pad * S, pad * S, (pad + w) * S, (pad + h) * S], 24 * S, fill=255)
    im.paste((0, 0, 0, 255), (0, 0), shadow_of(m, 3 * S, (0, 3 * S), 80))
    body = Image.new("RGBA", im.size, (255, 255, 255, 255))
    im.paste(body, (0, 0), m)
    d = ImageDraw.Draw(im)
    hm = Image.new("L", im.size, 0); hd = ImageDraw.Draw(hm)
    hd.rounded_rectangle([pad * S, pad * S, (pad + w) * S, (pad + hh) * S], 24 * S, fill=255); hd.rectangle([pad * S, (pad + hh - 26) * S, (pad + w) * S, (pad + hh) * S], fill=255)
    im.paste(Image.new("RGBA", im.size, (18, 140, 110, 255)), (0, 0), hm)
    tl = _bub_lines(title, size - 4, w - 40, bold=True)[0]
    _draw_tokens(im, d, tl, (pad + 22) * S, (pad + 10) * S, size - 4, S, fill=(255, 255, 255, 255), bold=True)
    for i, r_ in enumerate(rows):
        lab, _, pr = r_.partition("|")
        y = (pad + hh + 8 + i * lh) * S
        ln = _bub_lines(lab, size - 4, w - 190)[0]
        _draw_tokens(im, d, ln, (pad + 22) * S, y, size - 4, S)
        pw = font((size - 2) * S, True).getlength(pr)
        d.text(((pad + w - 20) * S - pw, y), pr, font=font((size - 2) * S, True), fill=(14, 120, 70, 255))
        if i < len(rows) - 1:
            d.line([((pad + 18) * S, y + lh * S - 8 * S), ((pad + w - 18) * S, y + lh * S - 8 * S)], fill=(225, 230, 225, 255), width=S)
    out = to_bgra_pm(im.resize((w + 2 * pad, h + 2 * pad), Image.LANCZOS))
    _c[key] = out
    return out


def map_card(addr, hours, size=44, w=450):
    """Ubicacion enviada por el bot: mapa con pin + direccion + horario."""
    key = ("map", addr, hours, size, w)
    if key in _c:
        return _c[key]
    S, pad = 2, 14
    mh = 250
    lines = _bub_lines("📍 " + addr, size, w - 40, bold=True) + _bub_lines("🕗 " + hours, size - 4, w - 40)
    lh = int(size * 1.3)
    h = mh + lh * len(lines) + 26
    im = Image.new("RGBA", ((w + 2 * pad) * S, (h + 2 * pad) * S), (0, 0, 0, 0))
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle([pad * S, pad * S, (pad + w) * S, (pad + h) * S], 24 * S, fill=255)
    im.paste((0, 0, 0, 255), (0, 0), shadow_of(m, 3 * S, (0, 3 * S), 80))
    mp = Image.new("RGBA", im.size, (255, 255, 255, 255))
    md = ImageDraw.Draw(mp)
    md.rectangle([0, 0, im.size[0], (pad + mh) * S], fill=(232, 238, 226, 255))
    rr = random.Random(len(addr) * 7 + 3)
    md.polygon([((pad + 20) * S, (pad + 20) * S), ((pad + 190) * S, (pad + 20) * S), ((pad + 190) * S, (pad + 100) * S), ((pad + 20) * S, (pad + 100) * S)], fill=(196, 226, 184, 255))
    md.polygon([((pad + 260) * S, (pad + 140) * S), ((pad + w) * S, (pad + 110) * S), ((pad + w) * S, (pad + 190) * S), ((pad + 280) * S, (pad + 200) * S)], fill=(170, 210, 240, 255))
    for k in range(5):
        x = (pad + 40 + k * 95) * S
        md.line([(x, pad * S), (x + rr.randint(-40, 40) * S, (pad + mh) * S)], fill=(255, 255, 255, 255), width=14 * S)
    for k in range(3):
        y = (pad + 60 + k * 75) * S
        md.line([(pad * S, y), ((pad + w) * S, y + rr.randint(-30, 30) * S)], fill=(255, 255, 255, 255), width=12 * S)
    im.paste(mp, (0, 0), m)
    d = ImageDraw.Draw(im)
    pin = emoji_pil("📍", 128).resize((120 * S, 120 * S), Image.LANCZOS)
    im.alpha_composite(pin, ((pad + w // 2 - 60) * S, (pad + mh // 2 - 100) * S))
    for i, ln in enumerate(lines):
        bold = i < len(_bub_lines("📍 " + addr, size, w - 40, bold=True))
        _draw_tokens(im, d, ln, (pad + 20) * S, (pad + mh + 12 + i * lh) * S, size if bold else size - 4, S, bold=bold)
    out = to_bgra_pm(im.resize((w + 2 * pad, h + 2 * pad), Image.LANCZOS))
    _c[key] = out
    return out


def notif_banner(title, body, accent=(37, 211, 102)):
    """Aviso en el celular del dueño."""
    key = ("notif", title, body)
    if key in _c:
        return _c[key]
    S, pad, w, h = 2, 30, 940, 190
    im = Image.new("RGBA", ((w + 2 * pad) * S, (h + 2 * pad) * S), (0, 0, 0, 0))
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle([pad * S, pad * S, (pad + w) * S, (pad + h) * S], 40 * S, fill=255)
    im.paste((0, 0, 0, 255), (0, 0), shadow_of(m, 10 * S, (0, 8 * S), 130))
    im.paste(Image.new("RGBA", im.size, (255, 255, 255, 250)), (0, 0), m)
    d = ImageDraw.Draw(im)
    lg = from_pm(whatsapp_logo(150)).resize((130 * S, 130 * S), Image.LANCZOS)
    im.alpha_composite(lg, ((pad + 26) * S, (pad + 30) * S))
    _draw_tokens(im, d, _bub_lines(title, 44, w - 220, bold=True)[0], (pad + 190) * S, (pad + 22) * S, 44, S, bold=True)
    for i, ln in enumerate(_bub_lines(body, 42, w - 220)[:2]):
        _draw_tokens(im, d, ln, (pad + 190) * S, (pad + 82 + i * 52) * S, 42, S, fill=(40, 44, 52, 255))
    out = to_bgra_pm(im.resize((w + 2 * pad, h + 2 * pad), Image.LANCZOS))
    _c[key] = out
    return out


def typing_dots(t):
    p = np.zeros((70, 120, 4), np.uint8)
    pm = card(150, 74, 37, (255, 255, 255), (240, 240, 240), gloss=False, pad=10, shadow=False)
    p = pm.copy()
    for i in range(3):
        y = 47 - int(10 * max(0, math.sin(t * 9 - i * 0.9)))
        cv2.circle(p, (45 + i * 30, y), 10, (120, 120, 120, 255), -1, cv2.LINE_AA)
    return p


# ---------------------------------------------------------------- fondos
def bg_base(pal, style, seed):
    key = ("bg", pal["name"], style)
    if key in _c:
        return _c[key]
    c1, c2 = hexc(pal["bg1"]), hexc(pal["bg2"])
    g = np.asarray(grad_img(W, H, c1, c2), dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    glow = np.exp(-(((xx - W * 0.5) / (W * 0.7)) ** 2 + ((yy - H * 0.38) / (H * 0.32)) ** 2))[..., None]
    ac = np.array(hexc(pal["accent"])[:3], np.float32)
    g = g * (1 - 0.30 * glow) + ac * 0.30 * glow
    vig = np.clip(1.12 - (((xx - W / 2) / (W * 0.8)) ** 2 + ((yy - H / 2) / (H * 0.8)) ** 2), 0.55, 1.0)[..., None]
    out = np.clip(g * vig, 0, 255).astype(np.uint8)[..., ::-1].copy()
    _c[key] = out
    return out


def soft_dot(r, color, a=140):
    k = ("dot", r, color, a)
    if k not in _c:
        n = r * 2 + 8
        im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.ellipse([4, 4, n - 4, n - 4], fill=(*color[:3], a))
        d.ellipse([4 + r * 0.25, 4 + r * 0.15, 4 + r * 0.95, 4 + r * 0.8], fill=(255, 255, 255, 40))
        _c[k] = to_bgra_pm(im.filter(ImageFilter.GaussianBlur(1.2)))
    return _c[k]


def draw_bg(pal, style, t, seed):
    fr = bg_base(pal, style, seed).copy()
    rnd = random.Random(f"{pal['name']}{style}{seed}")
    ac, ac2 = hexc(pal["accent"]), hexc(pal["accent2"])
    if style == "grid":                                                    # suelo en perspectiva que avanza
        ov = np.zeros_like(fr)
        hz = 1010
        for k in range(-14, 15):
            x2 = W / 2 + k * 260
            cv2.line(ov, (W // 2 + int(k * 26), hz), (int(x2 + k * 90), H), ac[:3][::-1], 3, cv2.LINE_AA)
        for k in range(14):
            q = ((k + t * 1.4) % 14) / 14.0
            y = hz + int((H - hz) * (q ** 2.1))
            cv2.line(ov, (0, y), (W, y), ac[:3][::-1], max(1, int(1 + 4 * q)), cv2.LINE_AA)
        fade = np.clip((np.arange(H) - hz) / 300.0, 0, 1)[:, None, None].astype(np.float32)
        fr = np.clip(fr.astype(np.float32) + ov.astype(np.float32) * 0.45 * fade, 0, 255).astype(np.uint8)
    elif style == "rays":
        ov = np.zeros_like(fr)
        cx, cy = W // 2, int(H * 0.36)
        for k in range(14):
            a0 = math.radians(k * 360 / 14 + t * 14); a1 = a0 + math.radians(9)
            pts = np.array([[cx, cy], [cx + 2400 * math.cos(a0), cy + 2400 * math.sin(a0)], [cx + 2400 * math.cos(a1), cy + 2400 * math.sin(a1)]], np.int32)
            cv2.fillPoly(ov, [pts], ac[:3][::-1])
        fr = cv2.addWeighted(fr, 1.0, ov, 0.13, 0)
    # particulas con parallax (3 capas): lejos = chico/lento
    for L, (n, rr, sp) in enumerate(((10, 26, 22), (8, 46, 44), (6, 80, 80))):
        for i in range(n):
            x0, y0, ph = rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(0, 6.28)
            x = (x0 + math.sin(t * 0.6 + ph) * 40 * (L + 1)) % (W + 160) - 80
            y = (y0 - t * sp) % (H + 200) - 100
            col = ac if (i + L) % 2 == 0 else ac2
            blit(fr, soft_dot(rr + rnd.randint(-6, 8), col, 55 + 25 * L), x, y)
    return fr


def qr_card(qr_png, w=640, accent=(37, 211, 102)):
    key = ("qrcard", str(qr_png), w, accent)
    if key in _c:
        return _c[key]
    q = Image.open(qr_png).convert("RGB")
    pad = 34
    qs = w - 2 * pad
    q = q.resize((qs, qs), Image.NEAREST)
    h = w + 36
    pm = card(w, h, 44, (255, 255, 255), (255, 255, 255), gloss=False, border=accent, pad=46)
    base = Image.new("RGBA", (w + 92, h + 92), (0, 0, 0, 0))
    base.alpha_composite(Image.fromarray(pm[..., [2, 1, 0, 3]], "RGBA"), (0, 0)) if False else None
    arr = pm.copy()
    # pegar el QR sobre la tarjeta (sin ningun elemento encima de los modulos)
    qa = np.asarray(q)[..., ::-1]
    arr[46 + pad - 6 + 18:46 + pad - 6 + 18 + qs, 46 + pad:46 + pad + qs, :3] = qa
    arr[46 + pad - 6 + 18:46 + pad - 6 + 18 + qs, 46 + pad:46 + pad + qs, 3] = 255
    _c[key] = arr
    return arr
