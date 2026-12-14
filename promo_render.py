"""Escenas del video promocional (1080x1920). Una idea por pantalla, rotulos cineticos grandes sincronizados con la voz,
telefono con chat grande y legible (un globo a la vez) y cierre con WhatsApp + QR + numero."""
import json, math, subprocess, unicodedata
from pathlib import Path
import numpy as np
import cv2
import promo_art as A
from promo_art import W, H, FPS, blit, warp3d, text3d, card, emoji_img, pop, ease_out, hexc

CAP_Y = 1500
CHAT_CAP_Y = 1650
PW, PH = 860, 1130
XF = 0.22


def norm(s):
    return "".join(ch for ch in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(ch) != "Mn")


class Ctx:
    def __init__(self, e, i, T, G0, words, qr_png, aoff):
        self.p = e["promo"]; self.pal = self.p["pal"]; self.ex = self.p["ex"]
        self.seg = self.p["segs"][i]
        self.i, self.T, self.G0, self.aoff = i, T, G0, aoff
        self.words = [(norm(w), s) for w, s, _ in (words or [])]
        self.wspan = (words[0][1], words[-1][2]) if words else (0.05, T - 0.2)
        self.ev, self.fired = [], set()
        self.qr = qr_png
        self.ac, self.ac2 = hexc(self.pal["accent"]), hexc(self.pal["accent2"])

    def sfx(self, t, name, g=0.8, key=None):
        k = key or (round(t, 2), name)
        if k not in self.fired:
            self.fired.add(k); self.ev.append([round(t, 3), name, g])


def chunks_of(cap, x, maxw=5):
    """Rotulos de <= 5 palabras con el instante (en la escena) en que se dice la primera palabra de cada uno."""
    ws = cap.split()
    n = len(ws)
    k = max(1, math.ceil(n / maxw))
    sizes = [n // k + (1 if i < n % k else 0) for i in range(k)]
    t0, t1 = x.wspan
    wts = [len(w) + 2 for w in ws]
    tot = float(sum(wts))
    out, a, acc = [], 0, 0.0
    for sz in sizes:
        txt = " ".join(ws[a:a + sz])
        start = 0.0 if a == 0 else max(0.0, x.aoff + t0 + (t1 - t0) * acc / tot - 0.06)
        out.append((txt.rstrip(",."), start))
        acc += sum(wts[a:a + sz]); a += sz
    return out


def caption(fr, t, x, cy=CAP_Y):
    cs = chunks_of(x.seg["cap"].replace("'", "\u201c", 1).replace("'", "\u201d", 1) if x.seg["cap"].count("'") == 2 else x.seg["cap"], x)
    cur = None
    for txt, st in cs:
        if t >= st:
            cur = (txt, st)
    if not cur:
        return
    txt, st = cur
    size = 108 if len(txt) <= 22 else (96 if len(txt) <= 34 else 86)
    spr = text3d(txt, size, (255, 255, 255), x.ac2[:3], maxw=960, wrap=True)
    s = 0.72 + 0.28 * pop((t - st) / 0.22)
    x.sfx(st + 0.02, "pop", 0.35 if st > 0 else 0.0)
    blit(fr, spr, 540, cy, scale=s)


def sparkles(fr, x, t, t0, cx, cy, n=14, rmax=400, col=None):
    if t < t0 or t > t0 + 1.2:
        return
    q = (t - t0) / 1.2
    col = col or x.ac2
    for k in range(n):
        a = k * 6.283 / n + (k % 3) * 0.2
        r = rmax * ease_out(q) * (0.55 + 0.45 * ((k * 37) % 10) / 10)
        blit(fr, A.soft_dot(14 + (k % 4) * 6, col, 220), cx + math.cos(a) * r, cy + math.sin(a) * r * 0.8, alpha=1 - q)


def put_text(fr, x, txt, t, t0, cx, cy, size, top, bot, maxw=None, sound="pop", wrap=False):
    if t < t0:
        return
    s = pop((t - t0) / 0.4)
    x.sfx(t0, sound, 0.55)
    blit(fr, text3d(txt, size, top, bot, maxw=maxw, wrap=wrap), cx, cy + (1 - ease_out((t - t0) / 0.3)) * 50, scale=s)


# ------------------------------------------------------------------ visuales
def v_emoji(fr, t, x):
    ems = x.seg.get("em") or ["✨"]
    G = x.G0 + t
    pos = [(540, 640)] if len(ems) == 1 else [(300, 640), (780, 640)]
    sz = 520 if len(ems) == 1 else 400
    for k, (em, (px, py)) in enumerate(zip(ems[:2], pos)):
        s = pop((t - 0.05 * k) / 0.4) if t > 0 else 1.0
        s = max(0.75, s)
        kw = dict(ry=14 * math.sin(G * 1.7 + k), rx=4 * math.sin(G * 1.3), rz=2 * math.sin(G * 1.1 + k), scale=s * (1 + 0.03 * math.sin(G * 4 + k)))
        warp3d(fr, card(sz, sz, 90, (255, 255, 255), tuple(int(c * 0.55 + 255 * 0.45) for c in x.ac[:3]), pad=50), px, py + math.sin(G * 2 + k) * 10, **kw)
        warp3d(fr, emoji_img(em, int(sz * 0.62)), px, py + math.sin(G * 2 + k) * 10, **kw)
    sparkles(fr, x, t, 0.05, 540, 640, n=12, rmax=420)


def v_robot(fr, t, x):
    G = x.G0 + t
    ems = (x.seg.get("em") or []) + ["💬", "🛒", "📅", "📦"]
    cy = 650
    items = []
    for k, em in enumerate(ems[:4]):
        a = G * 1.3 + k * math.pi / 2
        z = math.sin(a)
        items.append((z, 540 + math.cos(a) * 400, cy - 20 + z * 120, em))
    items.sort()
    s0 = max(0.75, pop(t / 0.4))
    def di(z, px, py, em):
        sc = (0.8 + 0.28 * (z + 1) / 2) * s0
        blit(fr, card(190, 190, 44, (255, 255, 255), (214, 226, 255)), px, py, scale=sc)
        blit(fr, emoji_img(em, 130), px, py, scale=sc)
    for it in items:
        if it[0] < 0:
            di(*it)
    bob = math.sin(G * 3) * 12
    rb = A.robot(x.ac, x.ac2, blink=(int(G * 2.2) % 9 == 0), size=560)
    blit(fr, A.arm_sprite(), 540 + 255, cy + 40 + bob, angle=60 + math.sin(G * 7) * 18, anchor=(0.1, 0.5), scale=s0 * 1.25)
    blit(fr, rb, 540, cy + bob, scale=s0 * 1.25, angle=math.sin(G * 2) * 2)
    for it in items:
        if it[0] >= 0:
            di(*it)


def v_logo(fr, t, x):
    G = x.G0 + t
    for k in range(3):
        q = (G * 0.8 + k / 3) % 1.0
        blit(fr, A.soft_dot(int(200 + 160 * q), (60, 230, 120), 90), 540, 640, alpha=(1 - q) * 0.7)
    s = max(0.75, pop(t / 0.4)) * (1 + 0.05 * math.sin(G * 5))
    blit(fr, A.whatsapp_logo(440), 540, 640 + math.sin(G * 3) * 10, scale=s, angle=math.sin(G * 3) * 4)
    for k, em in enumerate((x.seg.get("em") or [])[:2]):
        blit(fr, card(170, 170, 40, (255, 255, 255), (214, 226, 255)), 190 + k * 700, 960, scale=s * 0.9)
        blit(fr, emoji_img(em, 120), 190 + k * 700, 960, scale=s * 0.9)


def v_clock(fr, t, x):
    G = x.G0 + t
    blit(fr, A.draw_hands(A.clock_face(520, x.ac[:3]), G * 1.6, x.ac), 540, 640, scale=max(0.75, pop(t / 0.4)))
    put_text(fr, x, "24/7", t, 0.2, 540, 1010, 150, (255, 244, 120), (255, 150, 30), sound="boing")


# -------- chat
def msg_sprite(who, text):
    if text.startswith("@pic:"):
        title, _, rest = text[5:].partition("|")
        return A.pic_card(title, [r for r in rest.split(";")], size=54, w=620)
    if text.startswith("@map:"):
        addr, _, hrs = text[5:].partition("|")
        return A.map_card(addr, hrs, size=50, w=620)
    return A.bubble(text, who, size=54, maxw=600)


def phone_view(x, msgs, appear, t, typing):
    name = x.p["ex"].get("name") or x.p["ex"]["biz"].capitalize()
    bgr0, alpha = A.phone_base(PW, PH, "Bot · " + name, "🤖", x.ac[:3])
    bgr = bgr0.copy()
    top, bot_ = 196, PH - 114
    view = bgr[top:bot_].copy()
    y, items = 16, []
    for k, (who, txt) in enumerate(msgs):
        if t < appear[k]:
            break
        b = msg_sprite(who, txt)
        items.append((k, who, b, y)); y += b.shape[0] - 14 + 6
    total = y + (80 if typing else 0)
    scroll = max(0, total - (bot_ - top) + 12)
    for k, who, b, yy in items:
        s = pop((t - appear[k]) / 0.25)
        h_, w_ = b.shape[:2]
        spr = b if s >= 0.999 else cv2.resize(b, (max(2, int(w_ * s)), max(2, int(h_ * s))), interpolation=cv2.INTER_AREA)
        bx = 14 if who == "c" else PW - 14 - w_ + 8
        ox = bx if who == "c" else bx + (w_ - spr.shape[1])
        A._comp(view, spr, int(ox), int(yy - scroll + (h_ - spr.shape[0]) / 2))
    if typing:
        A._comp(view, A.typing_dots(t), 24 if typing == "c" else PW - 200, int(y - scroll))
    bgr[top:bot_] = view
    a3 = alpha[..., None].astype(np.uint16)
    return np.dstack([(bgr.astype(np.uint16) * a3 // 255).astype(np.uint8), alpha])


def v_chat(fr, t, x):
    from promo_copy import beat_len, SUBTITLE
    G = x.G0 + t
    bd = x.seg["bd"]
    lens = [beat_len(b["msgs"]) for b in bd]
    sc = x.T / max(sum(lens), 0.1)
    st, k = 0.0, 0
    for j, L in enumerate(lens):
        if t >= st + L * sc - 1e-6 and j < len(lens) - 1:
            st += L * sc; k = j + 1
    b = bd[k]
    Lb = lens[k] * sc if k < len(lens) else lens[-1]
    tb = t - st
    msgs = b["msgs"]
    n = len(msgs)
    step = min(1.1, max(0.45, (Lb - 1.0) / max(n, 1)))
    appear, typing = [], None
    for q in range(n):
        a = 0.15 + q * step + (0.0)
        appear.append(a)
        if msgs[q][0] == "b" and q > 0 and msgs[q - 1][0] == "c" and a - 0.4 <= tb < a:
            typing = "b"
        if tb >= a:
            x.sfx(st + a, "pop" if msgs[q][0] == "c" else "ding", 0.5)
    # etiquetas claras
    blit(fr, card(980, 104, 52, (255, 255, 255), (232, 238, 255)), 540, 120, scale=max(0.8, pop(t / 0.3)))
    blit(fr, text3d(SUBTITLE, 50, (30, 34, 70), x.ac[:3], depth=3, outline=0, extrude=(210, 214, 235), maxw=930), 540, 120)
    if b.get("label"):
        sb = pop((tb) / 0.25) if tb >= 0 else 1.0
        blit(fr, card(900, 96, 48, x.ac[:3], tuple(int(c * 0.6) for c in x.ac[:3]), pad=30), 540, 238, scale=max(0.85, sb))
        blit(fr, text3d(b["label"], 46, (255, 255, 255), (255, 255, 255), depth=3, outline=0, extrude=(20, 20, 40), maxw=840), 540, 238, scale=max(0.85, sb))
    pm = phone_view(x, msgs, appear, tb, typing)
    ps = 0.95 * (0.95 + 0.05 * pop(tb / 0.25))
    warp3d(fr, pm, 540, 905 + math.sin(G * 2.2) * 6, ry=x.p["flip"] * (6 + 2 * math.sin(G * 0.9)), rx=2 * math.sin(G * 0.7 + 1), rz=-x.p["flip"] * 1 + math.sin(G * 0.8) * 0.6, scale=ps)
    if b.get("notif") and tb > 0.9:
        q = pop((tb - 0.9) / 0.35)
        x.sfx(st + 0.9, "ding", 0.9, key="notif")
        title, body = b["notif"]
        blit(fr, A.notif_banner(title, body), 540 + (1 - q) * 700, 560, scale=0.95)
    em = (x.seg.get("em") or [])[:1]
    if em:
        blit(fr, card(150, 150, 36, (255, 255, 255), (214, 226, 255), pad=30), 960, 385, scale=0.9, angle=-8 + math.sin(G * 3) * 4)
        blit(fr, emoji_img(em[0], 100), 960, 385, scale=0.9, angle=-8 + math.sin(G * 3) * 4)


VIS = {"emoji": v_emoji, "robot": v_robot, "logo": v_logo, "clock": v_clock, "chat": v_chat}


def s_cta(fr, t, x):
    G = x.G0 + t
    x.sfx(0.05, "whoosh", 0.6)
    put_text(fr, x, "¡ESCRÍBEME YA!", t, 0.1, 540, 190, 112, (255, 255, 255), (255, 235, 90), maxw=1000)
    put_text(fr, x, "POR WHATSAPP", t, 0.5, 540, 330, 108, (170, 255, 190), (30, 200, 90), maxw=1000, sound="boing")
    cy_q = 990
    for k in range(3):
        q = ((G * 0.7 + k / 3) % 1.0)
        a = (1 - q) * 0.55
        sc = 1.0 + 0.16 * q
        cw, ch = int((600 + 92) * sc), int((636 + 92) * sc)
        ov = fr.copy()
        cv2.rectangle(ov, (540 - cw // 2 + 46, cy_q - ch // 2 + 46), (540 + cw // 2 - 46, cy_q + ch // 2 - 46), (80, 230, 120), 10, cv2.LINE_AA)
        fr[:] = cv2.addWeighted(ov, a, fr, 1 - a, 0)
    s = pop((t - 0.7) / 0.45)
    x.sfx(0.75, "ding", 0.9)
    blit(fr, A.qr_card(x.qr, 600, (37, 211, 102)), 540, cy_q, scale=s)
    ls = pop((t - 0.25) / 0.45) * (1 + 0.05 * math.sin(G * 5))
    blit(fr, A.whatsapp_logo(220), 540, 515, scale=ls, angle=math.sin(G * 3) * 5)
    sparkles(fr, x, t, 0.75, 540, 990, n=18, rmax=520)
    ns = pop((t - 1.2) / 0.45)
    x.sfx(1.2, "pop", 0.8)
    blit(fr, text3d("+1 (562) 327-3313", 78, (255, 255, 255), (130, 255, 160), maxw=1040), 540, 1440 + (math.sin(G * 6) * 4 if t > 1.7 else 0), scale=ns * (1 + 0.025 * math.sin(G * 6)))


def draw_scene(fr, t, x):
    if x.seg["vis"] == "cta":
        s_cta(fr, t, x)
        return
    x.sfx(0.03, "whoosh", 0.45)
    VIS[x.seg["vis"]](fr, t, x)
    caption(fr, t, x, CHAT_CAP_Y if x.seg["vis"] == "chat" else CAP_Y)


def render_scene(e, i, words, secs, G0, out_mp4, qr_png, aoff=0.0):
    x = Ctx(e, i, secs, G0, words, qr_png, aoff)
    pr = subprocess.Popen(["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                           "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-an", str(out_mp4)], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    n = int(round(secs * FPS))
    try:
        for f in range(n):
            t = f / FPS
            fr = A.draw_bg(e["promo"]["pal"], e["promo"]["bg"], G0 + t, e["promo"]["seed"])
            draw_scene(fr, t, x)
            pr.stdin.write(fr.tobytes())
    finally:
        pr.stdin.close(); pr.wait()
    Path(out_mp4).with_suffix(".sfx.json").write_text(json.dumps(x.ev))
    return out_mp4
