"""Personajes planos estilo 'monito de palitos' (cabeza circular, cuerpo capsula, piernas de linea) con caras intercambiables.
Spec (todo opcional): skin, hair, hair_color, hat, hat_color, outfit, color, pants, beard, glasses, age."""
import math, functools, json
from PIL import Image, ImageDraw
from .gfx import rgb, shade, canvas, ell, thick_line, rrect, poly, INK

SKINS = {"light": "#f6d2ad", "tan": "#e8b48a", "brown": "#b97a50", "dark": "#7a4b2e"}
EXPRESSIONS = ["neutral", "happy", "smug", "shocked", "angry", "worried", "laugh", "sad", "confused", "determined"]
POSES = ["down", "wave", "point", "hands_head", "hips", "shrug", "cross", "cheer", "think", "walk", "hold"]
HAIRS = ["short", "bun", "bald", "spiky", "long", "curly", "side", "none"]
HATS = ["none", "cap", "cowboy", "hardhat", "pilot", "military", "chef", "beanie", "helmet", "tophat"]
OUTFITS = ["shirt", "overalls", "suit", "uniform", "labcoat", "dress", "vest", "tshirt", "hivis"]

SS = 3
OW = 0.075  # grosor del borde en unidades de radio de cabeza


def norm_spec(s):
    s = dict(s or {})
    s["skin"] = SKINS.get(s.get("skin"), s.get("skin") if str(s.get("skin", "")).startswith("#") else SKINS["light"])
    s.setdefault("hair", "short"); s.setdefault("hair_color", "#4a2c1a")
    s.setdefault("hat", "none"); s.setdefault("hat_color", "#2e6fd8")
    s.setdefault("outfit", "shirt"); s.setdefault("color", "#e0e6ee"); s.setdefault("pants", "#2b4c9b")
    s.setdefault("beard", False); s.setdefault("glasses", False); s.setdefault("age", "adult")
    for k in ("hair_color", "hat_color", "color", "pants"):
        if not str(s[k]).startswith("#"):
            s[k] = NAMED.get(str(s[k]).lower(), "#888888")
    return s


NAMED = {"red": "#d63a32", "rojo": "#d63a32", "blue": "#2e6fd8", "azul": "#2e6fd8", "navy": "#1f2d55", "green": "#4c9a3a",
         "verde": "#4c9a3a", "olive": "#6b7a34", "yellow": "#f2c230", "amarillo": "#f2c230", "orange": "#ef8a2b", "naranja": "#ef8a2b",
         "white": "#f1f3f6", "blanco": "#f1f3f6", "black": "#25262b", "negro": "#25262b", "gray": "#8a9099", "gris": "#8a9099",
         "brown": "#7a4b2e", "marron": "#7a4b2e", "purple": "#7d4cc2", "morado": "#7d4cc2", "pink": "#ee7fb0", "rosa": "#ee7fb0",
         "blonde": "#e8c16a", "rubio": "#e8c16a", "grey": "#c9ccd1", "canoso": "#d9dadd", "khaki": "#c8b07a", "beige": "#d8c49a"}


def _arm_targets(pose, R, t):
    """Devuelve (codo, mano) de cada brazo relativos al hombro, en unidades R. +x hacia afuera del cuerpo."""
    sw = math.sin(t * 6.0)
    P = {
        "down": ((0.25, 0.9), (0.35, 1.75)),
        "hips": ((0.75, 0.6), (0.25, 1.2)),
        "hands_head": ((0.9, -0.5), (0.45, -1.25)),
        "shrug": ((0.6, 0.6), (1.2, 0.05)),
        "cheer": ((0.6, -0.8), (0.9, -1.7)),
        "cross": ((0.35, 0.8), (-0.6, 0.75)),
        "think": ((0.35, 0.9), (-0.2, -0.35)),
        "hold": ((0.4, 0.8), (0.55, 0.45)),
    }
    if pose == "wave":
        return P["down"], ((0.75, -0.4), (0.95 + 0.25 * sw, -1.3))
    if pose == "point":
        return P["down"], ((0.85, 0.05 + 0.03 * sw), (1.75, -0.25 + 0.05 * sw))
    if pose == "walk":
        return ((0.2 + 0.25 * sw, 0.9), (0.3 + 0.5 * sw, 1.65)), ((0.2 - 0.25 * sw, 0.9), (0.3 - 0.5 * sw, 1.65))
    if pose == "think":
        return P["down"], P["think"]
    p = P.get(pose, P["down"])
    return p, p


@functools.lru_cache(maxsize=512)
def _render_cached(spec_json, expr, pose, mouth, look, frame, R):
    return _render(json.loads(spec_json), expr, pose, mouth, look, frame, R)


def render(spec, expr="neutral", pose="down", mouth=0, look=0.0, t=0.0, R=90):
    """Devuelve (Image RGBA, (pies_x, pies_y)) a escala final. R = radio de la cabeza en px."""
    frame = int(t * 8) % 16 if pose in ("wave", "point", "walk") else 0
    return _render_cached(json.dumps(norm_spec(spec), sort_keys=True), expr, pose, int(mouth), round(look, 1), frame, int(R))


def _render(s, expr, pose, mouth, look, frame, R):
    t = frame / 8.0
    u = R * SS
    ow = OW * u
    kid = s["age"] == "kid"
    leg_len = (1.5 if kid else 2.3) * u
    body_h = (1.8 if kid else 2.45) * u
    body_w = (1.45 if kid else 1.65) * u
    Wc, Hc = int(6.4 * u), int((leg_len + body_h + 3.4 * u))
    im = canvas(Wc, Hc)
    d = ImageDraw.Draw(im)
    cx = Wc / 2
    feet_y = Hc - 0.35 * u
    hip_y = feet_y - leg_len
    body_bot = hip_y + 0.35 * u
    body_top = body_bot - body_h
    head_cy = body_top - 0.62 * u
    pants = s["pants"]; shirt = s["color"]
    # ---- piernas
    walk = math.sin(t * 6.0) if pose == "walk" else 0.0
    for side in (-1, 1):
        hx = cx + side * 0.32 * u
        fx = hx + side * 0.08 * u + walk * side * 0.35 * u
        thick_line(d, [(hx, hip_y), (fx, feet_y - 0.05 * u)], 0.12 * u, INK)
        ell(d, fx + side * 0.1 * u, feet_y, 0.2 * u, 0.1 * u, INK)
    # ---- brazos (detras del cuerpo si estan abajo)
    arms = _arm_targets(pose, R, t)
    sh_y = body_top + 0.55 * u
    arm_layers = []
    for side, (elb, hand) in zip((-1, 1), arms):
        sx = cx + side * body_w * 0.42
        pts = [(sx, sh_y), (sx + side * elb[0] * u, sh_y + elb[1] * u), (sx + side * hand[0] * u, sh_y + hand[1] * u)]
        arm_layers.append(pts)
    sleeve = shade(shirt, 0.92) if s["outfit"] not in ("tshirt", "dress") else rgb(s["skin"])
    if s["outfit"] in ("suit", "uniform"):
        sleeve = shade(s["color"], 0.95)
    front_arms = pose in ("cross", "think", "hold", "hips")

    def draw_arm(pts):
        thick_line(d, pts, 0.11 * u, INK)
        hx, hy = pts[-1]
        ell(d, hx, hy, 0.12 * u, 0.12 * u, rgb(s["skin"]), INK, ow * 0.6)

    if not front_arms:
        for pts in arm_layers:
            draw_arm(pts)
    # ---- cuerpo (capsula/huevo)
    bx0, bx1 = cx - body_w / 2, cx + body_w / 2
    d.rounded_rectangle([bx0 - ow, body_top - ow, bx1 + ow, body_bot + ow], int(body_w / 2 + ow), fill=INK)
    body_col = rgb(shirt)
    d.rounded_rectangle([bx0, body_top, bx1, body_bot], int(body_w / 2), fill=body_col)
    # sombreado lateral suave (toon)
    sh = canvas(Wc, Hc); sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([bx0, body_top, bx1, body_bot], int(body_w / 2), fill=(0, 0, 0, 255))
    mask = sh.split()[3]
    tone = canvas(Wc, Hc); td = ImageDraw.Draw(tone)
    td.ellipse([cx + body_w * 0.12, body_top - body_h * 0.1, bx1 + body_w * 0.5, body_bot + body_h * 0.2], fill=shade(shirt, 0.86))
    tone.putalpha(Image.fromarray((__import__("numpy").minimum(__import__("numpy").array(tone.split()[3]), __import__("numpy").array(mask))).astype("uint8")))
    im.alpha_composite(tone); d = ImageDraw.Draw(im)
    _outfit(d, s, cx, body_top, body_bot, body_w, u, ow)
    if front_arms:
        for pts in arm_layers:
            draw_arm(pts)
    # ---- cabeza
    skin = rgb(s["skin"])
    hr = u * (1.08 if kid else 1.0)
    if s["hair"] == "long":
        rrect(d, [cx - hr * 1.08, head_cy - hr * 0.6, cx + hr * 1.08, head_cy + hr * 1.25], int(hr * 0.5), rgb(s["hair_color"]), INK, ow)
    ell(d, cx, head_cy, hr, hr, skin, INK, ow)
    ell(d, cx + hr * 0.35, head_cy + hr * 0.35, hr * 0.55, hr * 0.5, shade(s["skin"], 0.96))  # mejilla en sombra muy sutil
    lx = look * hr * 0.28
    _hair(d, s, cx, head_cy, hr, ow)
    _face(d, s, expr, mouth, cx + lx, head_cy, hr, ow)
    _hat(d, s, cx, head_cy, hr, ow)
    out = im.resize((Wc // SS, Hc // SS), Image.LANCZOS)
    bb = out.getbbox()
    feet = (Wc / 2 / SS, feet_y / SS + 0.13 * R)
    if bb:
        out = out.crop(bb)
        feet = (feet[0] - bb[0], feet[1] - bb[1])
    return out, feet


def _outfit(d, s, cx, top, bot, bw, u, ow):
    o = s["outfit"]; c = s["color"]
    white = rgb("#f4f6f8")
    if o in ("shirt", "uniform", "labcoat", "suit", "hivis"):
        # cuello en V
        col = white if o != "uniform" else shade(c, 1.25)
        poly(d, [(cx - 0.42 * u, top + 0.08 * u), (cx, top + 0.55 * u), (cx + 0.42 * u, top + 0.08 * u), (cx, top + 0.18 * u)], col)
    if o in ("shirt", "uniform", "labcoat"):
        for k in range(3):
            ell(d, cx, top + (0.9 + 0.45 * k) * u, 0.07 * u, 0.07 * u, shade(c, 0.6))
    if o == "suit":
        poly(d, [(cx - 0.3 * u, top + 0.05 * u), (cx, top + 0.55 * u), (cx + 0.3 * u, top + 0.05 * u)], white)
        poly(d, [(cx - 0.17 * u, top + 0.22 * u), (cx + 0.17 * u, top + 0.22 * u), (cx + 0.1 * u, top + 1.25 * u), (cx, top + 1.4 * u), (cx - 0.1 * u, top + 1.25 * u)], rgb("#c0392b"))
    if o == "uniform":
        for side in (-1, 1):
            rrect(d, [cx + side * 0.55 * u - 0.2 * u, top + 0.2 * u, cx + side * 0.55 * u + 0.2 * u, top + 0.32 * u], int(0.05 * u), rgb("#f2c230"))
    if o == "overalls":
        rrect(d, [cx - 0.55 * u, top + 0.85 * u, cx + 0.55 * u, bot - 0.1 * u], int(0.25 * u), rgb(s["pants"]), INK, ow * 0.6)
        for side in (-1, 1):
            thick_line(d, [(cx + side * 0.45 * u, top + 0.9 * u), (cx + side * 0.55 * u, top + 0.1 * u)], 0.14 * u, rgb(s["pants"]))
            ell(d, cx + side * 0.42 * u, top + 0.95 * u, 0.07 * u, 0.07 * u, rgb("#f2c230"))
        rrect(d, [cx - 0.28 * u, top + 1.1 * u, cx + 0.28 * u, top + 1.45 * u], int(0.06 * u), shade(s["pants"], 0.85))
    if o == "labcoat":
        d.line([(cx, top + 0.55 * u), (cx, bot - 0.15 * u)], fill=shade(c, 0.75), width=int(0.04 * u))
        rrect(d, [cx + 0.25 * u, top + 0.8 * u, cx + 0.6 * u, top + 1.05 * u], int(0.04 * u), shade(c, 0.85))
    if o == "vest":
        for side in (-1, 1):
            poly(d, [(cx + side * 0.15 * u, top + 0.4 * u), (cx + side * 0.8 * u, top + 0.3 * u), (cx + side * 0.8 * u, bot - 0.3 * u), (cx + side * 0.15 * u, bot - 0.2 * u)], shade(c, 0.7))
    if o == "hivis":
        for yy in (1.1, 1.6):
            d.rectangle([cx - 0.82 * u, top + yy * u, cx + 0.82 * u, top + (yy + 0.14) * u], fill=rgb("#e8eef2"))
    if o == "dress":
        poly(d, [(cx - 0.35 * u, top + 0.08 * u), (cx, top + 0.4 * u), (cx + 0.35 * u, top + 0.08 * u)], rgb(s["skin"]))
        d.line([(cx - 0.8 * u, top + 1.0 * u), (cx + 0.8 * u, top + 1.0 * u)], fill=shade(c, 0.7), width=int(0.08 * u))


def _hair(d, s, cx, cy, r, ow):
    h = s["hair"]; hc = rgb(s["hair_color"]); dark = shade(s["hair_color"], 0.8)
    if h in ("bald", "none"):
        if h == "bald":
            for side in (-1, 1):
                ell(d, cx + side * r * 0.9, cy - r * 0.05, r * 0.2, r * 0.32, hc)
        return
    if h == "short":
        d.chord([cx - r - ow, cy - r - ow, cx + r + ow, cy + r * 0.6 + ow], 180, 360, fill=INK)
        d.chord([cx - r, cy - r, cx + r, cy + r * 0.6], 180, 360, fill=hc)
        poly(d, [(cx - r * 0.95, cy - r * 0.15), (cx - r * 0.2, cy - r * 0.55), (cx + r * 0.6, cy - r * 0.35), (cx + r * 0.97, cy - r * 0.1), (cx + r, cy - r * 0.5), (cx - r, cy - r * 0.5)], hc)
    elif h == "side":
        d.chord([cx - r - ow, cy - r - ow, cx + r + ow, cy + r * 0.5 + ow], 180, 360, fill=INK)
        d.chord([cx - r, cy - r, cx + r, cy + r * 0.5], 180, 360, fill=hc)
        poly(d, [(cx - r * 0.98, cy - r * 0.05), (cx + r * 0.3, cy - r * 0.6), (cx + r * 0.98, cy - r * 0.2), (cx + r, cy - r * 0.55), (cx - r, cy - r * 0.55)], hc)
    elif h == "bun":
        ell(d, cx + r * 0.1, cy - r * 1.05, r * 0.55, r * 0.42, hc, INK, ow)
        d.chord([cx - r - ow, cy - r - ow, cx + r + ow, cy + r * 0.55 + ow], 180, 360, fill=INK)
        d.chord([cx - r, cy - r, cx + r, cy + r * 0.55], 180, 360, fill=hc)
        d.arc([cx - r * 0.7, cy - r * 0.95, cx + r * 0.5, cy - r * 0.2], 200, 300, fill=dark, width=int(r * 0.06))
    elif h == "spiky":
        pts = []
        for k in range(9):
            a = math.pi + k * math.pi / 8
            rr = r * (1.28 if k % 2 else 0.95)
            pts.append((cx + math.cos(a) * rr, cy - r * 0.05 + math.sin(a) * rr))
        poly(d, pts + [(cx + r * 0.9, cy - r * 0.2), (cx - r * 0.9, cy - r * 0.2)], hc, INK, ow * 0.7)
    elif h == "curly":
        for k in range(9):
            a = math.pi + k * math.pi / 8
            ell(d, cx + math.cos(a) * r * 0.92, cy - r * 0.1 + math.sin(a) * r * 0.92, r * 0.3, r * 0.3, hc, INK, ow * 0.6)
        for k in range(9):
            a = math.pi + k * math.pi / 8
            ell(d, cx + math.cos(a) * r * 0.92, cy - r * 0.1 + math.sin(a) * r * 0.92, r * 0.27, r * 0.27, hc)
    elif h == "long":
        d.chord([cx - r - ow, cy - r - ow, cx + r + ow, cy + r * 0.6 + ow], 180, 360, fill=INK)
        d.chord([cx - r, cy - r, cx + r, cy + r * 0.6], 180, 360, fill=hc)
        poly(d, [(cx - r, cy - r * 0.2), (cx, cy - r * 0.6), (cx + r, cy - r * 0.2), (cx + r, cy - r * 0.6), (cx - r, cy - r * 0.6)], hc)


def _hat(d, s, cx, cy, r, ow):
    h = s["hat"]; c = rgb(s["hat_color"]); dk = shade(s["hat_color"], 0.78)
    if h == "cap":
        d.chord([cx - r * 1.02 - ow, cy - r * 1.05 - ow, cx + r * 1.02 + ow, cy + r * 0.75 + ow], 180, 360, fill=INK)
        d.chord([cx - r * 1.02, cy - r * 1.05, cx + r * 1.02, cy + r * 0.75], 180, 360, fill=c)
        rrect(d, [cx - r * 1.1, cy - r * 0.22, cx + r * 1.1, cy - r * 0.08], int(r * 0.07), dk, INK, ow * 0.7)
        ell(d, cx, cy - r * 1.02, r * 0.1, r * 0.06, dk)
    elif h == "cowboy":
        ell(d, cx, cy - r * 0.45, r * 1.55, r * 0.28, rgb("#e7c27a"), INK, ow)
        rrect(d, [cx - r * 0.85, cy - r * 1.25, cx + r * 0.85, cy - r * 0.45], int(r * 0.3), rgb("#e7c27a"), INK, ow)
        d.rectangle([cx - r * 0.85, cy - r * 0.68, cx + r * 0.85, cy - r * 0.52], fill=rgb("#8a5a2b"))
        for k in range(-3, 4):
            d.line([(cx + k * r * 0.22, cy - r * 1.2), (cx + k * r * 0.22 + r * 0.08, cy - r * 0.75)], fill=rgb("#cfa65a"), width=int(r * 0.04))
    elif h == "hardhat":
        d.chord([cx - r * 1.05 - ow, cy - r * 1.15 - ow, cx + r * 1.05 + ow, cy + r * 0.7 + ow], 180, 360, fill=INK)
        d.chord([cx - r * 1.05, cy - r * 1.15, cx + r * 1.05, cy + r * 0.7], 180, 360, fill=rgb("#f6c02c"))
        rrect(d, [cx - r * 1.25, cy - r * 0.3, cx + r * 1.25, cy - r * 0.15], int(r * 0.07), rgb("#e0a816"), INK, ow * 0.7)
        rrect(d, [cx - r * 0.12, cy - r * 1.12, cx + r * 0.12, cy - r * 0.3], int(r * 0.08), rgb("#e0a816"))
    elif h in ("pilot", "military"):
        col = c if h == "pilot" else rgb("#556b2f")
        rrect(d, [cx - r * 1.05, cy - r * 1.2, cx + r * 1.05, cy - r * 0.55], int(r * 0.3), col, INK, ow)
        rrect(d, [cx - r * 0.95, cy - r * 0.62, cx + r * 0.95, cy - r * 0.42], int(r * 0.1), rgb("#1d1f26"), INK, ow * 0.6)
        ell(d, cx, cy - r * 0.85, r * 0.16, r * 0.14, rgb("#f2c230"), INK, ow * 0.5)
        if h == "pilot":
            d.rectangle([cx - r * 1.0, cy - r * 0.62, cx + r * 1.0, cy - r * 0.58], fill=rgb("#f2c230"))
    elif h == "chef":
        for k in (-0.5, 0, 0.5):
            ell(d, cx + k * r, cy - r * 1.35, r * 0.45, r * 0.42, rgb("#fafafa"), INK, ow)
        rrect(d, [cx - r * 0.8, cy - r * 1.2, cx + r * 0.8, cy - r * 0.55], int(r * 0.1), rgb("#fafafa"), INK, ow)
        for k in (-0.5, 0, 0.5):
            ell(d, cx + k * r, cy - r * 1.35, r * 0.42, r * 0.39, rgb("#fafafa"))
    elif h == "beanie":
        d.chord([cx - r * 1.03 - ow, cy - r * 1.1 - ow, cx + r * 1.03 + ow, cy + r * 0.6 + ow], 180, 360, fill=INK)
        d.chord([cx - r * 1.03, cy - r * 1.1, cx + r * 1.03, cy + r * 0.6], 180, 360, fill=c)
        rrect(d, [cx - r * 1.08, cy - r * 0.42, cx + r * 1.08, cy - r * 0.2], int(r * 0.1), dk, INK, ow * 0.6)
        ell(d, cx, cy - r * 1.15, r * 0.2, r * 0.2, dk, INK, ow * 0.6)
    elif h == "helmet":
        d.chord([cx - r * 1.1 - ow, cy - r * 1.2 - ow, cx + r * 1.1 + ow, cy + r * 1.0 + ow], 180, 360, fill=INK)
        d.chord([cx - r * 1.1, cy - r * 1.2, cx + r * 1.1, cy + r * 1.0], 180, 360, fill=c)
        d.arc([cx - r * 0.8, cy - r * 1.0, cx + r * 0.2, cy - r * 0.2], 200, 260, fill=shade(s["hat_color"], 1.4), width=int(r * 0.1))
    elif h == "tophat":
        ell(d, cx, cy - r * 0.62, r * 1.2, r * 0.18, rgb("#222"), INK, ow)
        rrect(d, [cx - r * 0.7, cy - r * 1.75, cx + r * 0.7, cy - r * 0.62], int(r * 0.06), rgb("#222"), INK, ow)
        d.rectangle([cx - r * 0.7, cy - r * 0.95, cx + r * 0.7, cy - r * 0.78], fill=rgb("#c0392b"))


def _face(d, s, expr, mouth, cx, cy, r, ow):
    ink = INK
    ey = cy - r * 0.05
    ex = r * 0.34
    lw = int(r * 0.075)
    # --- ojos
    if expr in ("happy", "laugh"):
        for side in (-1, 1):
            d.arc([cx + side * ex - r * 0.17, ey - r * 0.12, cx + side * ex + r * 0.17, ey + r * 0.16], 200, 340, fill=ink, width=lw)
    elif expr in ("shocked", "confused") or s.get("glasses"):
        big = 0.21 if expr == "shocked" else 0.17
        for side in (-1, 1):
            rr = r * big * (0.8 if (expr == "confused" and side < 0) else 1)
            ell(d, cx + side * ex, ey, rr, rr, rgb("#ffffff"), ink, ow * 0.7)
            ell(d, cx + side * ex, ey + r * 0.02, rr * 0.42, rr * 0.42, ink)
        if s.get("glasses"):
            d.line([(cx - ex + r * 0.2, ey), (cx + ex - r * 0.2, ey)], fill=ink, width=lw)
    elif expr == "smug":
        for side in (-1, 1):
            ell(d, cx + side * ex, ey + r * 0.02, r * 0.1, r * 0.08, ink)
            d.line([(cx + side * ex - r * 0.17, ey - r * 0.05), (cx + side * ex + r * 0.17, ey - r * 0.05)], fill=ink, width=lw)
    elif expr == "sad":
        for side in (-1, 1):
            ell(d, cx + side * ex, ey + r * 0.04, r * 0.09, r * 0.11, ink)
    else:
        for side in (-1, 1):
            ell(d, cx + side * ex, ey, r * 0.095, r * 0.13, ink)
            ell(d, cx + side * ex - r * 0.03, ey - r * 0.05, r * 0.03, r * 0.03, rgb("#ffffff"))
    # --- cejas
    by = ey - r * 0.28
    if expr in ("angry", "determined"):
        k = 0.17 if expr == "angry" else 0.08
        for side in (-1, 1):
            d.line([(cx + side * (ex + r * 0.16), by - r * k), (cx + side * (ex - r * 0.18), by + r * k * 0.7)], fill=ink, width=int(lw * 1.3))
    elif expr in ("worried", "sad"):
        for side in (-1, 1):
            d.line([(cx + side * (ex + r * 0.16), by + r * 0.08), (cx + side * (ex - r * 0.16), by - r * 0.08)], fill=ink, width=lw)
    elif expr == "shocked":
        for side in (-1, 1):
            d.arc([cx + side * ex - r * 0.18, by - r * 0.22, cx + side * ex + r * 0.18, by + r * 0.02], 200, 340, fill=ink, width=lw)
    elif expr == "smug":
        d.line([(cx - ex - r * 0.16, by + r * 0.02), (cx - ex + r * 0.16, by + r * 0.02)], fill=ink, width=lw)
        d.arc([cx + ex - r * 0.18, by - r * 0.18, cx + ex + r * 0.18, by + r * 0.06], 200, 340, fill=ink, width=lw)
    elif expr == "confused":
        d.line([(cx - ex - r * 0.16, by - r * 0.08), (cx - ex + r * 0.16, by + r * 0.04)], fill=ink, width=lw)
        d.arc([cx + ex - r * 0.18, by - r * 0.22, cx + ex + r * 0.18, by + r * 0.0], 200, 340, fill=ink, width=lw)
    else:
        for side in (-1, 1):
            d.line([(cx + side * (ex + r * 0.14), by + r * 0.0), (cx + side * (ex - r * 0.14), by - r * 0.03)], fill=ink, width=int(lw * 0.9))
    # --- barba
    if s.get("beard"):
        bc = rgb(s.get("hair_color") if s["hair"] != "bald" else "#e9e9e9")
        d.chord([cx - r * 0.82, cy - r * 0.3, cx + r * 0.82, cy + r * 1.15], 10, 170, fill=bc)
        d.arc([cx - r * 0.82, cy - r * 0.3, cx + r * 0.82, cy + r * 1.15], 10, 170, fill=ink, width=int(ow * 0.7))
    # --- boca
    my = cy + r * 0.42
    talking = mouth > 0 or expr in ("shocked", "laugh")
    mw = r * 0.32
    if talking:
        oh = r * (0.2 if mouth == 1 else 0.3) if expr not in ("shocked", "laugh") else r * 0.3
        ow2 = mw * (0.7 if expr == "shocked" else 1.0)
        top = my - oh * 0.35
        d.chord([cx - ow2 - ow * 0.6, top - oh * 0.6 - ow * 0.6, cx + ow2 + ow * 0.6, top + oh + ow * 0.6], 0, 180, fill=ink)
        d.chord([cx - ow2, top - oh * 0.6, cx + ow2, top + oh], 0, 180, fill=rgb("#8c1f2a"))
        d.chord([cx - ow2 * 0.6, top + oh * 0.1, cx + ow2 * 0.6, top + oh * 0.95], 0, 180, fill=rgb("#e5626c"))
        d.rectangle([cx - ow2 * 0.75, top + oh * 0.2, cx + ow2 * 0.75, top + oh * 0.2 + r * 0.06], fill=rgb("#ffffff")) if expr in ("laugh",) else None
    elif expr in ("happy", "smug"):
        if expr == "smug":
            d.arc([cx - mw * 0.6, my - r * 0.25, cx + mw * 1.1, my + r * 0.12], 20, 150, fill=ink, width=lw)
        else:
            d.chord([cx - mw - ow * 0.5, my - r * 0.22 - ow * 0.5, cx + mw + ow * 0.5, my + r * 0.22 + ow * 0.5], 0, 180, fill=ink)
            d.chord([cx - mw, my - r * 0.22, cx + mw, my + r * 0.22], 0, 180, fill=rgb("#ffffff"))
    elif expr in ("angry",):
        rrect(d, [cx - mw, my - r * 0.06, cx + mw, my + r * 0.12], int(r * 0.05), rgb("#ffffff"), ink, ow * 0.6)
        for k in (-0.33, 0, 0.33):
            d.line([(cx + k * mw, my - r * 0.06), (cx + k * mw, my + r * 0.12)], fill=ink, width=int(r * 0.025))
    elif expr in ("worried", "sad"):
        d.arc([cx - mw * 0.7, my - r * 0.0, cx + mw * 0.7, my + r * 0.3], 200, 340, fill=ink, width=lw)
    elif expr == "confused":
        d.line([(cx - mw * 0.6, my + r * 0.05), (cx + mw * 0.6, my - r * 0.05)], fill=ink, width=lw)
    else:
        d.arc([cx - mw * 0.6, my - r * 0.18, cx + mw * 0.6, my + r * 0.1], 25, 155, fill=ink, width=lw)
