"""Fondos procedurales 'cutout' (vectores planos, colores saturados) por mundo. Sin IA. Se dibujan una vez por escena a 2x y se reducen."""
import math, random
import numpy as np
from PIL import Image, ImageDraw
from cutout_art import hexc, pal as getpal

BW, BH = 920, 1620          # tamano del fondo; cubre el mundo x in [-100, 820], y in [-170, 1450]
OX, OY = 100, 170           # el origen del mundo (0,0) cae en (OX, OY) del fondo
HZ = 790                    # horizonte (en coordenadas del fondo)
S = 2

OUTDOOR = {"canyon", "mountain", "beach", "harbor", "farm", "farmyard", "savanna", "forest", "jungle", "pond", "arctic", "city", "street", "fair", "airfield", "park", "meadow"}
INDOOR = {"lab", "workshop", "kitchen", "museum", "station"}
SPACE = {"moon", "mars", "saturn", "orbit", "comet"}


def _g(c1, c2, w, h, top=0, bot=None):
    bot = h if bot is None else bot
    a = np.zeros((h, w, 3), np.float32)
    c1 = np.array(c1[:3], np.float32); c2 = np.array(c2[:3], np.float32)
    t = np.clip((np.arange(h) - top) / max(bot - top, 1), 0, 1)[:, None, None]
    return (c1 * (1 - t) + c2 * t) * np.ones((h, w, 3), np.float32)


def _cloud(dr, x, y, s):
    for dx, dy, r in ((0, 0, 46), (46, -16, 56), (100, 0, 44), (52, 14, 50)):
        dr.ellipse([(x + dx * s - r * s) * S, (y + dy * s - r * s * .7) * S, (x + dx * s + r * s) * S, (y + dy * s + r * s * .7) * S], fill=(255, 255, 255, 255))


def make_bg(world, palette, seed=0, night=False):
    rnd = random.Random(f"{world}{palette}{seed}")
    p = getpal(palette)
    c1, c2, g1, g2 = hexc(p["sky1"]), hexc(p["sky2"]), hexc(p["ground"]), hexc(p["ground2"])
    acc = [hexc(x) for x in p["acc"]]
    W, H = BW * S, BH * S
    if night:
        c1, c2 = (25, 20, 90, 255), (110, 60, 190, 255)
    base = _g(c1, c2, W, H, 0, HZ * S)
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")
    dr = ImageDraw.Draw(im)

    def R(*b, **k):
        dr.rectangle([int(v * S) for v in b], **k)

    def E(*b, **k):
        dr.ellipse([int(v * S) for v in b], **k)

    def PG(pts, fill):
        dr.polygon([(int(x * S), int(y * S)) for x, y in pts], fill=fill)

    def ground(top=HZ, col=g1, col2=g2):
        R(0, top, BW, BH, fill=col)
        R(0, top + 90, BW, BH, fill=col2)
        R(0, top + 88, BW, top + 98, fill=(0, 0, 0, 90))

    dark = (20, 20, 24, 255)
    if world in SPACE or (world == "orbit"):
        im = Image.fromarray(np.clip(_g((20, 10, 80), (130, 40, 190), W, H, 0, H), 0, 255).astype(np.uint8)).convert("RGBA")
        dr = ImageDraw.Draw(im)
        for _ in range(140):
            x, y, r = rnd.randrange(BW), rnd.randrange(BH), rnd.choice((2, 3, 4, 6))
            E(x - r, y - r, x + r, y + r, fill=(255, 255, 255, 255))
        E(560, 160, 780, 380, fill=acc[0]); E(590, 190, 640, 240, fill=(255, 255, 255, 70))
        E(130, 330, 260, 460, fill=acc[1]); E(100, 380, 290, 410, outline=(255, 255, 255, 255), width=4 * S)
        if world in ("moon", "mars"):
            col = (200, 200, 215, 255) if world == "moon" else (230, 90, 50, 255)
            R(0, HZ, BW, BH, fill=col); R(0, HZ + 90, BW, BH, fill=tuple(int(v * .85) for v in col[:3]) + (255,))
            for _ in range(8):
                x = rnd.randrange(60, BW - 60); y = rnd.randrange(HZ + 20, BH - 60); r = rnd.randrange(30, 90)
                E(x - r, y - r * .35, x + r, y + r * .35, fill=tuple(int(v * .7) for v in col[:3]) + (255,))
        elif world == "station":
            pass
        elif world == "saturn":
            E(200, 520, 720, 1040, fill=(255, 190, 90, 255)); E(80, 740, 840, 820, outline=(255, 240, 200, 255), width=14 * S)
            R(0, HZ + 120, BW, BH, fill=(120, 60, 200, 255))
        elif world == "comet":
            PG([(120, 200), (700, 520), (700, 600), (120, 260)], (255, 255, 255, 110)); E(660, 480, 800, 620, fill=(240, 240, 255, 255))
            R(0, HZ + 120, BW, BH, fill=(90, 50, 190, 255))
        else:  # orbit
            E(-300, HZ - 60, BW + 300, HZ + 1600, fill=(40, 130, 255, 255)); E(-300, HZ - 20, BW + 300, HZ + 1600, outline=(150, 220, 255, 255), width=18 * S)
            for _ in range(4):
                x = rnd.randrange(100, 800); y = rnd.randrange(HZ + 100, HZ + 500); E(x - 80, y - 20, x + 80, y + 20, fill=(120, 230, 120, 255))
    elif world in INDOOR:
        im = Image.new("RGBA", (W, H), c2); dr = ImageDraw.Draw(im)
        R(0, 0, BW, HZ, fill=c2)
        R(0, 0, BW, 70, fill=c1)
        for i in range(0, BW, 120):
            R(i, 70, i + 6, HZ, fill=(0, 0, 0, 25))
        floor = g1; ground(HZ, floor, g2)
        if world in ("lab", "workshop", "kitchen", "museum"):
            for i in range(3):
                x = 40 + i * 290
                R(x, 380, x + 240, 600, fill=(255, 255, 255, 235), outline=dark, width=7 * S)
                R(x + 8, 470, x + 232, 482, fill=dark)
                for j in range(4):
                    cx_ = x + 30 + j * 55; E(cx_, 410, cx_ + 38, 450, fill=acc[(i + j) % 4], outline=dark, width=5 * S)
            if world == "workshop":
                E(120, 160, 300, 340, fill=(160, 160, 175, 255), outline=dark, width=8 * S); E(180, 220, 240, 280, fill=c2, outline=dark, width=6 * S)
                E(600, 120, 760, 280, fill=(255, 200, 70, 255), outline=dark, width=8 * S)
            if world == "museum":
                for x in (100, 500):
                    R(x, 130, x + 300, 330, fill=(255, 245, 230, 255), outline=dark, width=8 * S)
                    E(x + 80, 160, x + 220, 300, fill=acc[0], outline=dark, width=6 * S)
        else:  # estacion: ventanas
            for x in (80, 360, 640):
                E(x, 180, x + 200, 380, fill=(20, 10, 80, 255), outline=dark, width=10 * S)
                for _ in range(6):
                    sx, sy = rnd.randrange(x + 20, x + 180), rnd.randrange(200, 360); E(sx, sy, sx + 5, sy + 5, fill=(255, 255, 255, 255))
    else:
        # sol / luna
        if night:
            E(620, 150, 780, 310, fill=(255, 250, 200, 255))
        else:
            E(560, 110, 760, 310, fill=(255, 235, 59, 255)); E(600, 150, 720, 270, fill=(255, 245, 140, 255))
        for k in range(3):
            _cloud(dr, rnd.randrange(40, 700), rnd.randrange(160, 480), rnd.uniform(.8, 1.3))
        if world == "reef":
            im = Image.fromarray(np.clip(_g((0, 160, 220), (0, 90, 170), W, H, 0, H), 0, 255).astype(np.uint8)).convert("RGBA"); dr = ImageDraw.Draw(im)
            R(0, HZ, BW, BH, fill=g1); R(0, HZ + 90, BW, BH, fill=g2)
            for _ in range(24):
                x, y, r = rnd.randrange(BW), rnd.randrange(60, HZ), rnd.randrange(6, 22); E(x - r, y - r, x + r, y + r, outline=(255, 255, 255, 220), width=3 * S)
            for i in range(9):
                x = 40 + i * 100; h_ = rnd.randrange(120, 300)
                for dx in (-26, 0, 26):
                    R(x + dx - 12, HZ - h_ * (0.6 if dx else 1), x + dx + 12, HZ + 20, fill=acc[i % 4])
                    E(x + dx - 20, HZ - h_ * (0.6 if dx else 1) - 20, x + dx + 20, HZ - h_ * (0.6 if dx else 1) + 20, fill=acc[i % 4])
        elif world == "canyon":
            for i, (x, w_, h_) in enumerate(((20, 260, 330), (520, 360, 420), (320, 190, 250))):
                R(x, HZ - h_, x + w_, HZ, fill=(220 - i * 18, 110 - i * 8, 60, 255)); R(x - 14, HZ - h_ - 40, x + w_ + 14, HZ - h_ + 10, fill=(240, 130, 70, 255))
                for y in range(int(HZ - h_ + 60), int(HZ), 70): R(x, y, x + w_, y + 12, fill=(0, 0, 0, 30))
            ground(HZ, g1, g2)
        elif world in ("mountain",):
            PG([(-40, HZ), (260, 330), (560, HZ)], (120, 144, 190, 255)); PG([(260, 330), (330, 440), (260, 410), (210, 450)], (255, 255, 255, 255))
            PG([(300, HZ), (620, 270), (980, HZ)], (96, 125, 180, 255)); PG([(620, 270), (700, 400), (620, 370), (560, 410)], (255, 255, 255, 255))
            for i in range(6):
                x = 40 + i * 150; PG([(x, HZ + 4), (x + 40, HZ - 130), (x + 80, HZ + 4)], (0, 150, 70, 255))
            ground(HZ, (255, 255, 255, 255) if getpal(palette)["ground"].lower() in ("#ffffff",) else g1, g2)
        elif world in ("beach", "harbor", "pond"):
            R(0, HZ - 150, BW, HZ + 10, fill=(0, 170, 235, 255)); R(0, HZ - 150, BW, HZ - 135, fill=(255, 255, 255, 120))
            for i in range(10): R(rnd.randrange(BW), rnd.randrange(HZ - 130, HZ), 0, 0, fill=None) if False else None
            if world == "beach":
                R(560, HZ - 420, 640, HZ - 110, fill=(255, 255, 255, 255), outline=dark, width=7 * S); R(560, HZ - 340, 640, HZ - 290, fill=(255, 61, 61, 255)); R(545, HZ - 470, 655, HZ - 420, fill=(255, 61, 61, 255), outline=dark, width=6 * S)
            if world == "harbor":
                for x in (80, 400, 660):
                    PG([(x, HZ - 20), (x + 220, HZ - 20), (x + 170, HZ + 30), (x + 40, HZ + 30)], acc[(x // 100) % 4]); R(x + 100, HZ - 220, x + 110, HZ - 20, fill=dark); PG([(x + 112, HZ - 210), (x + 112, HZ - 50), (x + 190, HZ - 50)], (255, 255, 255, 255))
                R(300, HZ - 380, 330, HZ - 150, fill=(255, 190, 0, 255), outline=dark, width=6 * S); R(300, HZ - 380, 560, HZ - 350, fill=(255, 190, 0, 255), outline=dark, width=6 * S)
            if world == "pond":
                for i in range(5): E(60 + i * 160, HZ - 40, 150 + i * 160, HZ - 10, fill=(60, 190, 80, 255), outline=dark, width=4 * S)
            ground(HZ + 10, g1, g2)
        elif world in ("farm", "farmyard"):
            R(520, HZ - 330, 860, HZ - 10, fill=(220, 50, 50, 255), outline=dark, width=8 * S); PG([(500, HZ - 330), (690, HZ - 470), (880, HZ - 330)], (160, 30, 30, 255)); R(630, HZ - 190, 750, HZ - 10, fill=(255, 255, 255, 255), outline=dark, width=6 * S)
            for x in range(20, 480, 70): R(x, HZ - 90, x + 24, HZ + 10, fill=(255, 255, 255, 255), outline=dark, width=4 * S)
            R(10, HZ - 70, 480, HZ - 52, fill=(255, 255, 255, 255), outline=dark, width=4 * S)
            ground(HZ, g1, g2)
        elif world in ("savanna", "forest", "jungle", "park", "meadow"):
            for i in range(5):
                x = 60 + i * 190; h_ = rnd.randrange(200, 340)
                if world == "savanna":
                    R(x - 10, HZ - h_, x + 10, HZ + 6, fill=(110, 80, 40, 255)); E(x - 110, HZ - h_ - 40, x + 110, HZ - h_ + 40, fill=(70, 170, 70, 255), outline=dark, width=6 * S)
                else:
                    R(x - 14, HZ - h_ * .5, x + 14, HZ + 8, fill=(120, 80, 40, 255)); E(x - 80, HZ - h_ - 40, x + 80, HZ - h_ * .4, fill=(30, 160, 70, 255), outline=dark, width=6 * S)
            ground(HZ, g1, g2)
        elif world == "arctic":
            PG([(-20, HZ), (200, 380), (420, HZ)], (200, 235, 255, 255)); PG([(300, HZ), (560, 300), (880, HZ)], (170, 220, 250, 255))
            ground(HZ, (255, 255, 255, 255), (200, 230, 250, 255))
        elif world in ("city", "street"):
            x = -10
            while x < BW:
                w_ = rnd.randrange(120, 220); h_ = rnd.randrange(220, 520); col = acc[rnd.randrange(4)]
                R(x, HZ - h_, x + w_, HZ, fill=col, outline=dark, width=7 * S)
                for yy in range(int(HZ - h_ + 30), int(HZ - 40), 70):
                    for xx in range(int(x + 20), int(x + w_ - 40), 56): R(xx, yy, xx + 30, yy + 38, fill=(255, 245, 160, 255) if not night else (255, 230, 90, 255))
                x += w_ + 6
            ground(HZ, (90, 90, 105, 255), (70, 70, 85, 255))
            for xx in range(0, BW, 160): R(xx, HZ + 120, xx + 80, HZ + 134, fill=(255, 255, 255, 255))
        elif world == "fair":
            E(420, HZ - 520, 780, HZ - 160, outline=dark, width=10 * S)
            for a in range(0, 360, 45):
                x = 600 + 180 * math.cos(math.radians(a)); y = HZ - 340 + 180 * math.sin(math.radians(a)); E(x - 26, y - 20, x + 26, y + 22, fill=acc[(a // 45) % 4], outline=dark, width=5 * S)
            PG([(20, HZ), (130, HZ - 190), (240, HZ)], acc[0]); PG([(240, HZ), (330, HZ - 150), (420, HZ)], acc[1])
            ground(HZ, g1, g2)
        elif world == "airfield":
            R(40, HZ - 220, 420, HZ, fill=(160, 170, 185, 255), outline=dark, width=7 * S); PG([(30, HZ - 220), (230, HZ - 330), (430, HZ - 220)], (130, 140, 155, 255)); R(130, HZ - 150, 330, HZ, fill=(70, 80, 95, 255))
            R(660, HZ - 260, 672, HZ, fill=dark); PG([(672, HZ - 260), (800, HZ - 235), (672, HZ - 205)], (255, 120, 0, 255))
            ground(HZ, (110, 190, 100, 255), (90, 160, 80, 255)); R(0, HZ + 130, BW, HZ + 230, fill=(90, 90, 105, 255))
        else:
            for i in range(4):
                x = i * 260 - 40; PG([(x, HZ), (x + 160, HZ - 220 - rnd.randrange(80)), (x + 320, HZ)], tuple(int(v * .9) for v in g1[:3]) + (255,))
            ground(HZ, g1, g2)
    im = im.resize((BW, BH), Image.LANCZOS).convert("RGB")
    return np.array(im)[:, :, ::-1].copy()   # BGR para cv2
