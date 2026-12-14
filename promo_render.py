"""Escenas del video promocional: gancho, bot, ejemplo en telefono (3 fases), eslogan y llamada a la accion con QR."""
import json, math, subprocess, unicodedata
from pathlib import Path
import numpy as np
import cv2
import promo_art as A
from promo_art import W, H, FPS, blit, warp3d, text3d, card, emoji_img, pop, ease_out, hexc


def norm(s):
    return "".join(ch for ch in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(ch) != "Mn")


class Ctx:
    def __init__(self, e, i, T, G0, words, qr_png):
        self.p = e["promo"]; self.pal = self.p["pal"]; self.ex = self.p["ex"]
        self.i, self.T, self.G0 = i, T, G0
        self.words = [(norm(w), s) for w, s, _ in (words or [])]
        self.ev = []
        self.qr = qr_png
        self.ac, self.ac2 = hexc(self.pal["accent"]), hexc(self.pal["accent2"])
        self.fired = set()

    def at(self, sub, default):
        for w, s in self.words:
            if sub in w:
                return max(0.0, s - 0.08)
        return default

    def sfx(self, t, name, g=0.8, key=None):
        k = key or (round(t, 2), name)
        if k not in self.fired:
            self.fired.add(k); self.ev.append([round(t, 3), name, g])


def put_text(fr, x, txt, t, t0, cx, cy, size, top, bot, maxw=None, sound="pop", spin=0.0):
    """Texto 3D que entra con rebote en t0."""
    if t < t0:
        return
    s = pop((t - t0) / 0.42)
    x.sfx(t0, sound, 0.55)
    spr = text3d(txt, size, top, bot, maxw=maxw)
    wob = math.sin((t - t0) * 7) * 1.6 * max(0.0, 1 - (t - t0))
    blit(fr, spr, cx, cy + (1 - ease_out((t - t0) / 0.3)) * 60, scale=s, angle=wob + spin * (1 - s))


def sparkles(fr, x, t, t0, cx, cy, n=16, rmax=420, col=None):
    if t < t0 or t > t0 + 1.3:
        return
    q = (t - t0) / 1.3
    col = col or x.ac2
    for k in range(n):
        a = k * 6.283 / n + (k % 3) * 0.2
        r = rmax * ease_out(q) * (0.55 + 0.45 * ((k * 37) % 10) / 10)
        blit(fr, A.soft_dot(14 + (k % 4) * 6, col, 220), cx + math.cos(a) * r, cy + math.sin(a) * r * 0.8, alpha=1 - q)


def flash(fr, t, t0, a=0.35):
    if t0 <= t < t0 + 0.25:
        fr[:] = cv2.addWeighted(fr, 1 - a * (1 - (t - t0) / 0.25), np.full_like(fr, 255), a * (1 - (t - t0) / 0.25), 0)


# ------------------------------------------------------------------ escenas
def s_hook(fr, t, x):
    G = x.G0 + t
    face = A.clock_face(520, x.ac[:3])
    blit(fr, A.draw_hands(face, G * 1.6, x.ac), 540, 520 + math.sin(G * 2) * 10, scale=pop(t / 0.5), angle=math.sin(G * 1.5) * 2.5)
    x.sfx(0.05, "whoosh", 0.7)
    t1, t2, t3 = x.at("empleado", 0.9), x.at("24", 2.0), x.at("solucion", 3.9)
    put_text(fr, x, "UN EMPLEADO", t, t1, 540, 930, 104, (255, 255, 255), x.ac2[:3], maxw=980)
    put_text(fr, x, "24 HORAS", t, t2, 540, 1130, 150, (255, 244, 120), (255, 150, 30), sound="boing")
    put_text(fr, x, "¡HOY TIENES\nLA SOLUCIÓN!", t, t3, 540, 1390, 92, (255, 255, 255), x.ac[:3], sound="ding", spin=6)
    sparkles(fr, x, t, t3, 540, 1380)
    flash(fr, t, t3)


def s_bot(fr, t, x):
    G = x.G0 + t
    cy = 930
    ems = ["💬", "🛒", "📅", "📦"]
    items = []
    for k, em in enumerate(ems):
        a = G * 1.3 + k * math.pi / 2
        z = math.sin(a)
        items.append((z, 540 + math.cos(a) * 400, cy - 20 + z * 130, em))
    items.sort()
    rb = A.robot(x.ac, x.ac2, blink=(int(G * 2.2) % 9 == 0), size=560)
    def draw_item(z, px, py, em):
        sc = (0.82 + 0.28 * (z + 1) / 2) * pop(t / 0.5)
        blit(fr, card(190, 190, 44, (255, 255, 255), (214, 226, 255)), px, py, scale=sc)
        blit(fr, emoji_img(em, 130), px, py, scale=sc)
    for it in items:
        if it[0] < 0:
            draw_item(*it)
    bob = math.sin(G * 3) * 12
    blit(fr, A.arm_sprite(), 540 + 255, cy + 40 + bob, angle=60 + math.sin(G * 7) * 18, anchor=(0.1, 0.5), scale=pop(t / 0.5) * 1.25)
    blit(fr, rb, 540, cy + bob, scale=pop(t / 0.5) * 1.25, angle=math.sin(G * 2) * 2)
    for it in items:
        if it[0] >= 0:
            draw_item(*it)
    x.sfx(0.05, "whoosh", 0.7)
    put_text(fr, x, "BOTS PARA\nNEGOCIOS Y TIENDAS", t, x.at("bots", 0.2), 540, 300, 92, (255, 255, 255), x.ac2[:3], maxw=960)
    put_text(fr, x, "¡EN AUTOMÁTICO!", t, x.at("automatico", 2.6), 540, 1500, 104, (255, 244, 120), (255, 150, 30), maxw=980, sound="ding")
    sparkles(fr, x, t, x.at("automatico", 2.6), 540, 1500, n=12, rmax=380)


def phone_sprite(x, shown, appear, t, ph):
    """Telefono con los mensajes visibles. shown: indices ya visibles; appear: {idx: t_inicio}."""
    ex = x.ex
    bgr0, alpha = A.phone_base(620, 1260, "Bot · " + ex["biz"].capitalize(), "🤖", x.ac[:3])
    bgr = bgr0.copy()
    top, bot_ = 196, 1146
    view = bgr[top:bot_].copy()
    ys = []
    y = 20
    items = []
    for idx in sorted(set(shown) | set(appear)):
        who, txt = ex["chat"][idx]
        b = A.bubble(txt, who, maxw=390, size=40)
        items.append((idx, who, b, y))
        y += b.shape[0] - 18 + 14
    typ = x.typing
    total = y + (70 if typ else 0)
    scroll = max(0, total - (bot_ - top) + 16)
    for idx, who, b, yy in items:
        st = appear.get(idx, -9)
        s = 1.0 if idx in shown else pop((t - st) / 0.28)
        if idx not in shown and t < st:
            continue
        bx = 24 if who == "c" else 620 - 24 - b.shape[1] + 10
        by = yy - scroll
        h_, w_ = b.shape[:2]
        spr = b if s >= 0.999 else cv2.resize(b, (max(2, int(w_ * s)), max(2, int(h_ * s))), interpolation=cv2.INTER_AREA)
        ox = bx if who == "c" else bx + (w_ - spr.shape[1])
        A._comp(view, spr, int(ox), int(by + (h_ - spr.shape[0]) / 2))
    if typ:
        A._comp(view, A.typing_dots(t), 24 if typ == "c" else 450, int(y - scroll))
    bgr[top:bot_] = view
    a3 = alpha[..., None].astype(np.uint16)
    pm = np.dstack([(bgr.astype(np.uint16) * a3 // 255).astype(np.uint8), alpha])
    return pm


def s_ex(fr, t, x, ph):
    G = x.G0 + t
    ex = x.ex
    flip = x.p["flip"]
    x.sfx(0.05, "whoosh", 0.5)
    shown, appear, x.typing = set(), {}, None
    if ph == 0:
        c1, tp, b1 = 0.4, 1.1, 2.1
        appear = {0: c1, 1: b1}
        x.sfx(c1, "pop", 0.7); x.sfx(b1, "ding", 0.8)
        if tp <= t < b1:
            x.typing = "b"
    elif ph == 1:
        shown = {0, 1}
        c2, tp, b2 = 0.4, 1.1, 2.1
        appear = {2: c2, 3: b2}
        x.sfx(c2, "pop", 0.7); x.sfx(b2, "ding", 0.8)
        if tp <= t < b2:
            x.typing = "b"
    else:
        shown = {0, 1, 2, 3}
    # insignia del negocio
    bs = pop(t / 0.45)
    blit(fr, card(900, 150, 50, (255, 255, 255), (222, 232, 255)), 540, 215, scale=bs)
    blit(fr, emoji_img(ex["emoji"], 110), 150, 215, scale=bs)
    blit(fr, text3d(ex["biz"].upper(), 66, (40, 44, 80), x.ac[:3], depth=5, outline=0, extrude=(200, 205, 230), maxw=700), 575, 215, scale=bs)
    # telefono 3D que oscila
    pm = phone_sprite(x, shown, appear, t, ph)
    warp3d(fr, pm, 540 + flip * 20, 925 + math.sin(G * 2.2) * 10, ry=flip * (13 + 6 * math.sin(G * 0.9)), rx=3 * math.sin(G * 0.7 + 1), rz=-flip * 2 + math.sin(G * 0.8), scale=0.93 * pop(t / 0.5))
    if ph == 2:
        t0 = 0.45
        if t >= t0:
            s = pop((t - t0) / 0.5)
            x.sfx(t0, "cash", 0.8); x.sfx(t0 + 0.12, "ding", 0.7, key="d2")
            blit(fr, card(900, 270, 58, (60, 220, 120), (14, 140, 90), border=(255, 255, 255, 255)), 540, 1330 + (1 - ease_out((t - t0) / 0.35)) * 80, scale=s, angle=-2 * (1 - s))
            blit(fr, emoji_img(ex["result_emoji"], 150), 205, 1330, scale=s)
            blit(fr, text3d(ex["result_text"], 60, (255, 255, 255), (220, 255, 230), depth=5, maxw=600, extrude=(5, 80, 50), wrap=True), 640, 1330, scale=s)
            sparkles(fr, x, t, t0, 540, 1330, n=14, rmax=470, col=(255, 240, 120, 255))
        t1 = 1.6
        if t >= t1:
            put_text(fr, x, "24/7 · SIN PERDER CLIENTES", t, t1, 540, 1530, 52, (255, 255, 255), x.ac2[:3], maxw=980, sound="pop")


def s_tag(fr, t, x):
    G = x.G0 + t
    x.sfx(0.05, "whoosh", 0.7)
    put_text(fr, x, "UN BOT QUE", t, x.at("bot", 0.2), 540, 330, 112, (255, 255, 255), x.ac2[:3], maxw=980)
    put_text(fr, x, "TRABAJA POR TI", t, x.at("trabaja", 0.9), 540, 560, 120, (255, 244, 120), (255, 150, 30), maxw=1000, sound="boing")
    put_text(fr, x, "EN AUTOMÁTICO", t, x.at("automatico", 1.8), 540, 790, 112, (255, 255, 255), x.ac[:3], maxw=1000, sound="ding")
    rb = A.robot(x.ac, x.ac2, blink=(int(G * 2.2) % 9 == 0), size=520)
    bob = math.sin(G * 3) * 12
    blit(fr, A.arm_sprite(), 540 + 240, 1280 + bob, angle=-50 + math.sin(G * 8) * 25, anchor=(0.1, 0.5), scale=pop(t / 0.5) * 1.2)
    blit(fr, rb, 540, 1260 + bob, scale=pop(t / 0.5) * 1.2, angle=math.sin(G * 2) * 2.5)
    sparkles(fr, x, t, x.at("automatico", 1.8), 540, 1000, n=14, rmax=400)


def s_cta(fr, t, x, ph):
    G = x.G0 + t
    intro = ph == 0
    tt = t if intro else 99.0
    x.sfx(0.05, "whoosh", 0.6)
    put_text(fr, x, "¡CONTÁCTAME YA!", tt, 0.15, 540, 190, 112, (255, 255, 255), (255, 235, 90), maxw=1000)
    put_text(fr, x, "POR WHATSAPP", tt, 0.6, 540, 330, 108, (170, 255, 190), (30, 200, 90), maxw=1000, sound="boing")
    # anillos de pulso (fuera de la tarjeta, nunca sobre el QR)
    cy_q = 990
    for k in range(3):
        q = ((G * 0.7 + k / 3) % 1.0)
        a = (1 - q) * 0.55
        sc = 1.0 + 0.16 * q
        cw, ch = int((600 + 92) * sc), int((636 + 92) * sc)
        ov = fr.copy()
        cv2.rectangle(ov, (540 - cw // 2 + 46, cy_q - ch // 2 + 46), (540 + cw // 2 - 46, cy_q + ch // 2 - 46), (80, 230, 120), 10, cv2.LINE_AA)
        fr[:] = cv2.addWeighted(ov, a, fr, 1 - a, 0)
    qc = A.qr_card(x.qr, 600, (37, 211, 102))
    s = pop((tt - 0.9) / 0.5) if intro else 1.0
    x.sfx(0.9, "ding", 0.9) if intro else None
    blit(fr, qc, 540, cy_q, scale=s)
    lg = A.whatsapp_logo(220)
    ls = pop((tt - 0.3) / 0.5) * (1 + 0.05 * math.sin(G * 5))
    blit(fr, lg, 540, 515, scale=ls, angle=math.sin(G * 3) * 5)
    sparkles(fr, x, t, 0.9, 540, 990, n=18, rmax=520) if intro else None
    ns = pop((tt - 1.5) / 0.5) if intro else 1.0
    blit(fr, text3d("+1 (562) 327-3313", 78, (255, 255, 255), (130, 255, 160), maxw=1040), 540, 1440 + (math.sin(G * 6) * 4 if not intro else 0), scale=ns * (1 + 0.025 * math.sin(G * 6)))
    x.sfx(1.5, "pop", 0.8) if intro else None


def draw_scene(spec, fr, t, x):
    k = spec["kind"]
    if k == "hook": s_hook(fr, t, x)
    elif k == "bot": s_bot(fr, t, x)
    elif k == "ex": s_ex(fr, t, x, spec["ph"])
    elif k == "tag": s_tag(fr, t, x)
    else: s_cta(fr, t, x, spec["ph"])


def render_scene(e, i, words, secs, G0, out_mp4, qr_png):
    spec = e["promo"]["scenes"][i]
    x = Ctx(e, i, secs, G0, words, qr_png)
    x.typing = None
    pr = subprocess.Popen(["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                           "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-an", str(out_mp4)], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    n = int(round(secs * FPS))
    try:
        for f in range(n):
            t = f / FPS
            fr = A.draw_bg(e["promo"]["pal"], e["promo"]["bg"], G0 + t, e["promo"]["seed"])
            draw_scene(spec, fr, t, x)
            pr.stdin.write(fr.tobytes())
    finally:
        pr.stdin.close(); pr.wait()
    Path(out_mp4).with_suffix(".sfx.json").write_text(json.dumps(x.ev))
    return out_mp4
