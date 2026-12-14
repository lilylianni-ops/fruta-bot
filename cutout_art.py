"""Arte procedural 2D 'cutout' (sin IA, sin descargas): personajes de capas, objetos, efectos y paletas.
Estilo de referencia: vectores planos, cabeza ovalada, torso grueso, extremidades de una linea, contornos negros gruesos.
Todo se dibuja con PIL a 3x y se reduce (bordes suaves). Los sprites se cachean."""
import math, re
from PIL import Image, ImageDraw, ImageFont

SS = 3
BLACK = (20, 20, 24, 255)
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def new(w, h):
    return Image.new("RGBA", (int(w * SS), int(h * SS)), (0, 0, 0, 0))


def fin(im):
    return im.resize((im.width // SS, im.height // SS), Image.LANCZOS)


def D(im):
    return ImageDraw.Draw(im)


def P(*v):
    return [int(round(x * SS)) for x in v]


def ell(dr, box, fill=None, ow=7, outline=BLACK):
    dr.ellipse(P(*box), fill=fill, outline=outline if ow else None, width=int(ow * SS))


def rr(dr, box, r, fill=None, ow=7, outline=BLACK):
    dr.rounded_rectangle(P(*box), radius=int(r * SS), fill=fill, outline=outline if ow else None, width=int(ow * SS))


def poly(dr, pts, fill=None, ow=6, outline=BLACK):
    pp = [(int(x * SS), int(y * SS)) for x, y in pts]
    dr.polygon(pp, fill=fill)
    if ow:
        dr.line(pp + [pp[0]], fill=outline, width=int(ow * SS), joint="curve")


def line(dr, pts, w=8, fill=BLACK):
    pp = [(int(x * SS), int(y * SS)) for x, y in pts]
    dr.line(pp, fill=fill, width=int(w * SS), joint="curve")
    r = w * SS / 2
    for x, y in (pp[0], pp[-1]):
        dr.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def arc(dr, box, a0, a1, w=7, fill=BLACK):
    dr.arc(P(*box), a0, a1, fill=fill, width=int(w * SS))


def font(px):
    try:
        return ImageFont.truetype(FONT_BOLD, int(px * SS))
    except Exception:
        return ImageFont.load_default()


def text(dr, xy, s, px, fill=(255, 255, 255, 255), stroke=6, anchor="mm"):
    dr.text((int(xy[0] * SS), int(xy[1] * SS)), s, font=font(px), fill=fill, anchor=anchor, stroke_width=int(stroke * SS), stroke_fill=BLACK)


def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


# ---------------- paletas (siempre brillantes y saturadas) ----------------
PAL = {
    "sunny":  dict(sky1="#4FC3F7", sky2="#B3E5FC", ground="#FFD54F", ground2="#FFB300", acc=["#FF5252", "#2979FF", "#00C853", "#AA00FF"]),
    "orange": dict(sky1="#26C6DA", sky2="#B2EBF2", ground="#FF9800", ground2="#E65100", acc=["#FF5252", "#3D5AFE", "#00BFA5", "#FFD600"]),
    "mint":   dict(sky1="#69F0AE", sky2="#E0F7FA", ground="#FF8A80", ground2="#FF5252", acc=["#00B0FF", "#FF4081", "#FFD600", "#7C4DFF"]),
    "rose":   dict(sky1="#FF80AB", sky2="#FFE0F0", ground="#00E5FF", ground2="#00B8D4", acc=["#7C4DFF", "#FFD600", "#00C853", "#FF3D00"]),
    "lime":   dict(sky1="#448AFF", sky2="#BBDEFB", ground="#76FF03", ground2="#64DD17", acc=["#FF5252", "#FFD600", "#E040FB", "#00E5FF"]),
    "sand":   dict(sky1="#29B6F6", sky2="#E1F5FE", ground="#FFB74D", ground2="#E64A19", acc=["#D50000", "#2962FF", "#00C853", "#FFD600"]),
    "meadow": dict(sky1="#4FC3F7", sky2="#E1F5FE", ground="#66BB6A", ground2="#2E7D32", acc=["#FF7043", "#AB47BC", "#FFCA28", "#26C6DA"]),
    "sunset": dict(sky1="#FF7043", sky2="#FFE082", ground="#7E57C2", ground2="#4527A0", acc=["#FFD600", "#00E5FF", "#FF4081", "#69F0AE"]),
    "reef":   dict(sky1="#00E5FF", sky2="#84FFFF", ground="#FFCC80", ground2="#FF7043", acc=["#FF4081", "#FFD600", "#7C4DFF", "#00E676"]),
    "snow":   dict(sky1="#81D4FA", sky2="#F5FBFF", ground="#FFFFFF", ground2="#BBDEFB", acc=["#FF1744", "#2979FF", "#FFD600", "#00C853"]),
    "savanna": dict(sky1="#4FC3F7", sky2="#FFF8E1", ground="#FFCA28", ground2="#FF8F00", acc=["#E64A19", "#00ACC1", "#7CB342", "#8E24AA"]),
    "jungle": dict(sky1="#00E676", sky2="#CCFF90", ground="#00C853", ground2="#1B5E20", acc=["#FFD600", "#FF4081", "#00B0FF", "#FF6D00"]),
    "brass":  dict(sky1="#26C6DA", sky2="#E0F7FA", ground="#FFD54F", ground2="#F9A825", acc=["#FF5252", "#2979FF", "#00C853", "#AA00FF"]),
    "sky":    dict(sky1="#40C4FF", sky2="#E1F5FE", ground="#FF9100", ground2="#E65100", acc=["#7C4DFF", "#FFD600", "#00E676", "#FF4081"]),
    "retro":  dict(sky1="#FFD54F", sky2="#FFF9C4", ground="#E53935", ground2="#B71C1C", acc=["#00ACC1", "#7CB342", "#8E24AA", "#FF6F00"]),
    "blue":   dict(sky1="#2979FF", sky2="#82B1FF", ground="#FFEA00", ground2="#FFC400", acc=["#FF1744", "#00E676", "#D500F9", "#FF9100"]),
    "nebula": dict(sky1="#5E35B1", sky2="#E040FB", ground="#00E5FF", ground2="#00ACC1", acc=["#FFD600", "#FF4081", "#69F0AE", "#FF6E40"]),
    "sun":    dict(sky1="#1A237E", sky2="#FF9100", ground="#FFD600", ground2="#FF6D00", acc=["#00E5FF", "#FF4081", "#69F0AE", "#FFFFFF"]),
    "teal":   dict(sky1="#006064", sky2="#18FFFF", ground="#FF80AB", ground2="#F50057", acc=["#FFD600", "#E040FB", "#69F0AE", "#FF6E40"]),
}
DEFAULT_PAL = "sunny"
SKINS = ["#FFF1D6", "#FFE7C2", "#FFD9E0", "#E6F7D2", "#D9EEFF", "#FFF3B0"]


def pal(pid):
    return PAL.get(pid) or PAL[DEFAULT_PAL]


# ---------------- especies (series de animales) ----------------
SPECIES = [  # regex, ears, snout, skin, extra
    (r"coli|ave\b|ping|b[uú]ho|cuervo|flamenc|pel[ií]can|albatros|avestruz|golondrina|gaviota|loro|pavo|gans|c[ií]g|carpinter|bird|owl|penguin|crow|flamingo",
     "none", "beak", "#FFFFFF", "wings"),
    (r"elefante|elephant|manat", "big", "trunk", "#B0BEC5", ""),
    (r"jirafa|giraffe", "horns", "muzzle", "#FFE082", "spots"),
    (r"gato|felin|jaguar|cat\b|tigre|le[oó]n", "pointy", "muzzle", "#FFCC80", "whiskers"),
    (r"perro|lobo|zorro|dog|wolf|fox", "pointy", "muzzle", "#D7B899", ""),
    (r"conejo|rabbit|canguro|kangaroo", "long", "muzzle", "#F5F5F5", ""),
    (r"oso|panda|koala|bear|perezoso|sloth|nutria|otter|castor|beaver|armadillo", "round", "muzzle", "#BCAAA4", ""),
    (r"delf|ballena|orca|tibur|raya|pez|salm|dolphin|whale|shark|fish", "fin", "muzzle", "#80DEEA", ""),
    (r"pulpo|medusa|octopus|jelly", "none", "none", "#F48FB1", "tentacles"),
    (r"rana|sapo|frog|toad|ajolote", "none", "muzzle", "#A5D6A7", "bigeyes"),
    (r"tortuga|turtle|cocodrilo|iguana|camale|lagart|dragon|komodo|serpiente|gecko", "none", "muzzle", "#C5E1A5", "shell"),
    (r"abeja|hormiga|mariposa|luci|grillo|libelula|escarab|termita|ara[ñn]a|mariquita|bee|ant\b|insect", "antennae", "none", "#FFF176", ""),
    (r"caballo|cebra|horse|zebra|camello|camel", "pointy", "muzzle", "#E6CBA8", "stripes"),
    (r"murci[eé]lago|bat\b|lemur", "pointy", "muzzle", "#B39DDB", ""),
]


def species_for(text_):
    t = (text_ or "").lower()
    for rx, ears, snout, skin, extra in SPECIES:
        if re.search(rx, t):
            return dict(ears=ears, snout=snout, skin=skin, extra=extra)
    return None


# ---------------- personaje ----------------
EXPR = ["happy", "open", "worried", "angry", "surprised", "sleepy", "proud"]
_cache = {}


def _acc_flags(acc):
    a = (acc or "").lower()
    return dict(hat="hard hat" in a or "helmet" in a and "astronaut" not in a, cap=" cap" in a or a.startswith("a blue cap"), beret="beret" in a,
                glasses="glasses" in a or "goggles" in a, tophat="top hat" in a, bow="bow tie" in a, scarf="scarf" in a,
                coat="coat" in a or "apron" in a, vest="vest" in a, helmet="astronaut" in a or "glass" in a or "helmet" in a,
                antenna="antenna" in a, flag="flag" in a or "stripe" in a or "patch" in a, backpack="backpack" in a, cape="cape" in a,
                flower="flower" in a, belt="belt" in a)


def head_sprite(skin, expr="happy", blink=False, acc="", species=None, astro=False, var=None, mouth=None):
    key = ("head", skin, expr, blink, acc, str(species), astro, var, mouth)
    if key in _cache:
        return _cache[key]
    W_, H_ = 260, 300
    im = new(W_, H_); dr = D(im)
    sk = hexc(skin) if not isinstance(skin, tuple) else skin
    if species:
        sk = hexc(species["skin"])
    fl = _acc_flags(acc)
    if var:                                   # reparto aleatorio: sombrero/lentes salen de la variacion, no del texto
        for k_ in ("hat", "cap", "beret", "tophat", "glasses"):
            fl[k_] = False
        hs_, hc_, ts_, tc_, gl_, ey_, of_ = var
    else:
        hs_, hc_, ts_, tc_, gl_, ey_, of_ = "none", "", "none", "", "none", "dots", "none"
    cx = 130
    # orejas / extras detras de la cabeza
    if species:
        e = species["ears"]
        if e in ("pointy", "round", "big", "long", "horns", "fin"):
            for sx in (-1, 1):
                x = cx + sx * 62
                if e == "pointy": poly(dr, [(x - 22, 90), (x + sx * 8, 14), (x + 28, 100)], sk)
                elif e == "round": ell(dr, (x - 26, 40, x + 26, 92), sk)
                elif e == "big": ell(dr, (x - 38 + sx * 20, 70, x + 38 + sx * 20, 190), sk)
                elif e == "long": rr(dr, (x - 16, -20, x + 16, 96), 16, sk)
                elif e == "horns": line(dr, [(x - sx * 10, 70), (x + sx * 6, 25)], 12)
            if e == "fin":
                poly(dr, [(cx - 20, 60), (cx + 6, 0), (cx + 30, 60)], sk)
        if species["extra"] == "antennae" or e == "antennae":
            for sx in (-1, 1):
                line(dr, [(cx + sx * 20, 70), (cx + sx * 50, 18)], 6); ell(dr, (cx + sx * 50 - 9, 9, cx + sx * 50 + 9, 27), BLACK, 0)
    if fl["antenna"]:
        line(dr, [(cx, 50), (cx, 10)], 6); ell(dr, (cx - 10, 0, cx + 10, 20), (255, 90, 90, 255), 5)
    hcol = hexc(hc_) if hc_ else None
    if hs_ == "long" and not astro:
        rr(dr, (cx - 100, 58, cx + 100, 292), 44, hcol, 8)
    if hs_ == "ponytail" and not astro:
        ell(dr, (cx + 70, 90, cx + 128, 230), hcol, 8)
    rr(dr, (cx - 85, 50, cx + 85, 270), 82, sk, 8)
    if hs_ != "none" and not astro:
        if hs_ in ("short", "long", "ponytail", "bun"):
            ell(dr, (cx - 90, 34, cx + 90, 112), hcol, 8)
        if hs_ == "bun":
            ell(dr, (cx - 30, 2, cx + 30, 50), hcol, 8)
        if hs_ == "spiky":
            poly(dr, [(cx - 88, 96), (cx - 78, 24), (cx - 48, 62), (cx - 28, 8), (cx - 2, 58), (cx + 26, 6), (cx + 46, 60), (cx + 80, 20), (cx + 88, 96)], hcol, 8)
        if hs_ == "curly":
            for x_, y_, r_ in ((-62, 74, 34), (-30, 52, 36), (4, 44, 38), (38, 52, 36), (66, 76, 34)):
                ell(dr, (cx + x_ - r_, y_ - r_, cx + x_ + r_, y_ + r_), hcol, 8)
        if hs_ == "mohawk":
            poly(dr, [(cx - 22, 70), (cx - 12, 6), (cx - 2, 44), (cx + 8, 0), (cx + 20, 46), (cx + 30, 8), (cx + 34, 70)], hcol, 8)
    if species and species["extra"] == "spots":
        for (x, y) in ((cx - 45, 90), (cx + 40, 110), (cx - 20, 230)):
            ell(dr, (x - 14, y - 10, x + 14, y + 10), (176, 120, 40, 255), 0)
    if species and species["extra"] == "stripes":
        for x in (-45, -15, 15, 45):
            line(dr, [(cx + x, 70), (cx + x, 95)], 8)
    # ojos (puntos; en parpadeo -> lineas)
    ey, ex = 150, 40
    brows = None
    if expr in ("sleepy",) or blink:
        for sx in (-1, 1):
            line(dr, [(cx + sx * ex - 14, ey), (cx + sx * ex + 14, ey)], 7)
    elif expr == "proud":
        for sx in (-1, 1):
            arc(dr, (cx + sx * ex - 15, ey - 12, cx + sx * ex + 15, ey + 14), 200, 340, 7)
    elif expr == "surprised":
        for sx in (-1, 1):
            ell(dr, (cx + sx * ex - 20, ey - 22, cx + sx * ex + 20, ey + 18), (255, 255, 255, 255), 6)
            ell(dr, (cx + sx * ex - 7, ey - 7, cx + sx * ex + 7, ey + 7), BLACK, 0)
    else:
        for sx in (-1, 1):
            if ey_ == "round":
                ell(dr, (cx + sx * ex - 19, ey - 21, cx + sx * ex + 19, ey + 19), (255, 255, 255, 255), 6)
                ell(dr, (cx + sx * ex - 8, ey - 8, cx + sx * ex + 8, ey + 8), BLACK, 0)
            else:
                ell(dr, (cx + sx * ex - 11, ey - 13, cx + sx * ex + 11, ey + 13), BLACK, 0)
            if ey_ == "lashes":
                line(dr, [(cx + sx * (ex + 12), ey - 10), (cx + sx * (ex + 28), ey - 20)], 5)
                line(dr, [(cx + sx * (ex + 14), ey - 2), (cx + sx * (ex + 32), ey - 4)], 5)
            if ey_ == "tired":
                line(dr, [(cx + sx * ex - 18, ey - 6), (cx + sx * ex + 18, ey - 6)], 8)
    if expr in ("worried", "angry"):
        for sx in (-1, 1):
            ox, ix = cx + sx * ex + sx * 22, cx + sx * ex - sx * 22
            iy, oy = (ey - 54, ey - 36) if expr == "worried" else (ey - 30, ey - 50)
            line(dr, [(ix, iy), (ox, oy)], 8)
    # hocico / pico / trompa
    if species and species["snout"] == "beak":
        poly(dr, [(cx - 22, 176), (cx + 22, 176), (cx, 208)], (255, 179, 0, 255), 6)
    elif species and species["snout"] == "trunk":
        line(dr, [(cx, 175), (cx, 235), (cx + 28, 260)], 26, sk); line(dr, [(cx, 175), (cx, 235), (cx + 28, 260)], 14, sk)
        arc(dr, (cx - 28, 170, cx + 28, 260), 80, 100, 6)
    elif species and species["snout"] == "muzzle":
        ell(dr, (cx - 34, 178, cx + 34, 228), (255, 255, 255, 235), 5)
        ell(dr, (cx - 9, 184, cx + 9, 198), BLACK, 0)
    # boca
    my = 222 if not (species and species["snout"] in ("muzzle", "beak", "trunk")) else 232
    if species and species["snout"] == "trunk": my = 262
    if species and species["snout"] in ("beak",): my = 218
    expr_m = expr if mouth is None else "_talk"
    if mouth is not None:   # sincronia labial: 0 cerrada, 1 media, 2 abierta, 3 muy abierta
        if mouth == 0:
            line(dr, [(cx - 20, my + 4), (cx + 20, my + 4)], 7)
        elif mouth == 1:
            ell(dr, (cx - 18, my - 8, cx + 18, my + 16), BLACK, 0)
        elif mouth == 2:
            rr(dr, (cx - 26, my - 14, cx + 26, my + 28), 20, BLACK, 0); ell(dr, (cx - 14, my + 12, cx + 14, my + 28), (255, 90, 110, 255), 0)
        else:
            ell(dr, (cx - 34, my - 22, cx + 34, my + 40), BLACK, 0); ell(dr, (cx - 18, my + 16, cx + 18, my + 40), (255, 90, 110, 255), 0)
    if expr_m in ("happy", "proud"):
        arc(dr, (cx - 30, my - 28, cx + 30, my + 14), 20, 160, 7)
    elif expr_m == "open":
        rr(dr, (cx - 26, my - 12, cx + 26, my + 28), 20, BLACK, 0); ell(dr, (cx - 14, my + 12, cx + 14, my + 28), (255, 90, 110, 255), 0)
    elif expr_m == "worried":
        arc(dr, (cx - 24, my - 2, cx + 24, my + 28), 200, 340, 7)
    elif expr_m == "angry":
        line(dr, [(cx - 22, my + 8), (cx - 8, my + 2), (cx + 8, my + 10), (cx + 22, my + 4)], 7)
    elif expr_m == "surprised":
        ell(dr, (cx - 14, my - 8, cx + 14, my + 26), BLACK, 0)
    elif expr_m == "sleepy":
        line(dr, [(cx - 14, my + 6), (cx + 14, my + 6)], 6)
    if fl["glasses"] or gl_ == "round":
        for sx in (-1, 1):
            ell(dr, (cx + sx * ex - 26, ey - 28, cx + sx * ex + 26, ey + 28), (200, 235, 255, 90), 6)
        line(dr, [(cx - 14, ey), (cx + 14, ey)], 6)
    elif gl_ == "sun":
        for sx in (-1, 1):
            rr(dr, (cx + sx * ex - 28, ey - 20, cx + sx * ex + 28, ey + 26), 14, (25, 25, 32, 255), 6)
        line(dr, [(cx - 12, ey - 8), (cx + 12, ey - 8)], 6)
    if ts_ != "none" and not astro:
        tcol = hexc(tc_)
        if ts_ == "cap":
            poly(dr, [(cx - 82, 66), (cx - 60, 8), (cx + 60, 8), (cx + 82, 66)], tcol, 7)
            rr(dr, (cx - 20, 52, cx + 120, 70), 10, tcol, 7)
        elif ts_ == "beanie":
            ell(dr, (cx - 88, 22, cx + 88, 100), tcol, 8); rr(dr, (cx - 90, 78, cx + 90, 104), 10, tcol, 7); ell(dr, (cx - 18, 0, cx + 18, 30), (255, 255, 255, 255), 6)
        elif ts_ == "tophat":
            rr(dr, (cx - 100, 40, cx + 100, 64), 10, BLACK, 0); rr(dr, (cx - 56, 2, cx + 56, 50), 8, tcol, 7); rr(dr, (cx - 56, 18, cx + 56, 38), 0, (30, 30, 36, 255), 4)
        elif ts_ == "cowboy":
            ell(dr, (cx - 130, 30, cx + 130, 76), tcol, 8); poly(dr, [(cx - 62, 50), (cx - 52, 4), (cx - 10, 18), (cx + 10, 18), (cx + 52, 4), (cx + 62, 50)], tcol, 8)
        elif ts_ == "chef":
            for x_ in (-46, 0, 46):
                ell(dr, (cx + x_ - 38, 4, cx + x_ + 38, 50), (255, 255, 255, 255), 7)
            rr(dr, (cx - 62, 22, cx + 62, 64), 8, (255, 255, 255, 255), 7)
        elif ts_ == "hardhat":
            rr(dr, (cx - 95, 38, cx + 95, 62), 10, tcol, 7); poly(dr, [(cx - 70, 44), (cx - 60, -4), (cx + 60, -4), (cx + 70, 44)], tcol, 7)
        elif ts_ == "crown":
            poly(dr, [(cx - 64, 52), (cx - 70, 4), (cx - 32, 30), (cx, 0), (cx + 32, 30), (cx + 70, 4), (cx + 64, 52)], (255, 214, 0, 255), 7)
    # sombreros
    if fl["hat"]:
        rr(dr, (cx - 95, 38, cx + 95, 62), 10, (255, 214, 0, 255), 7)
        arc_poly = [(cx - 70, 44), (cx - 60, -4), (cx + 60, -4), (cx + 70, 44)]
        poly(dr, arc_poly, (255, 214, 0, 255), 7)
    elif fl["cap"]:
        poly(dr, [(cx - 82, 66), (cx - 60, 8), (cx + 60, 8), (cx + 82, 66)], (41, 121, 255, 255), 7)
        rr(dr, (cx - 20, 52, cx + 120, 70), 10, (41, 121, 255, 255), 7)
    elif fl["beret"]:
        ell(dr, (cx - 85, 18, cx + 75, 72), (170, 0, 255, 255), 7); ell(dr, (cx - 8, 6, cx + 8, 20), BLACK, 0)
    elif fl["tophat"]:
        rr(dr, (cx - 90, 40, cx + 90, 62), 10, BLACK, 0)
        rr(dr, (cx - 55, -40, cx + 55, 50), 8, (60, 60, 70, 255), 7)
        rr(dr, (cx - 55, 20, cx + 55, 38), 0, (255, 82, 82, 255), 5)
    if astro or fl["helmet"] and "astronaut" in (acc or ""):
        pass
    if astro:
        ell(dr, (cx - 112, 18, cx + 112, 292), (190, 235, 255, 70), 9, (255, 255, 255, 255))
        arc(dr, (cx - 90, 40, cx + 90, 230), 215, 260, 8, (255, 255, 255, 255))
    out = fin(im)
    _cache[key] = out
    return out


def torso_sprite(color, acc="", species=None, astro=False, var=None):
    if var:
        acc = (acc or "") + " " + {"bowtie": "bow tie", "scarf": "scarf", "backpack": "backpack", "cape": "cape", "apron": "apron"}.get(var[6], "")
    key = ("torso", color, acc, str(species), astro)
    if key in _cache:
        return _cache[key]
    W_, H_ = 240, 270
    im = new(W_, H_); dr = D(im)
    c = hexc(color) if not isinstance(color, tuple) else color
    fl = _acc_flags(acc)
    if astro:
        c = (250, 250, 255, 255)
    cx = 120
    if fl["cape"]:
        poly(dr, [(cx - 70, 30), (cx + 70, 30), (cx + 105, 250), (cx - 105, 250)], (213, 0, 249, 255), 7)
    ell(dr, (cx - 82, 12, cx + 82, 258), c, 8)
    if species and species["extra"] == "wings":
        pass
    if species and species["skin"] and not astro:
        # barriga clara de animal
        ell(dr, (cx - 48, 80, cx + 48, 230), (255, 255, 255, 215), 0)
    if fl["coat"]:
        poly(dr, [(cx - 30, 20), (cx, 120), (cx + 30, 20)], (255, 255, 255, 255), 5)
        for y in (150, 190):
            ell(dr, (cx - 6, y - 6, cx + 6, y + 6), BLACK, 0)
    if fl["vest"]:
        poly(dr, [(cx - 80, 60), (cx - 40, 40), (cx - 30, 240), (cx - 78, 200)], (255, 145, 0, 255), 5)
        poly(dr, [(cx + 80, 60), (cx + 40, 40), (cx + 30, 240), (cx + 78, 200)], (255, 145, 0, 255), 5)
    if fl["flag"] or astro:
        rr(dr, (cx - 58, 70, cx - 20, 92), 3, (255, 82, 82, 255), 4)
        rr(dr, (cx + 18, 120, cx + 56, 142), 3, (41, 121, 255, 255), 4)
    if fl["belt"]:
        rr(dr, (cx - 82, 170, cx + 82, 195), 5, (121, 85, 72, 255), 6)
    if fl["bow"]:
        poly(dr, [(cx, 40), (cx - 40, 22), (cx - 40, 62)], (255, 23, 68, 255), 5)
        poly(dr, [(cx, 40), (cx + 40, 22), (cx + 40, 62)], (255, 23, 68, 255), 5)
        ell(dr, (cx - 9, 31, cx + 9, 49), (255, 23, 68, 255), 5)
    if fl["scarf"]:
        rr(dr, (cx - 66, 12, cx + 66, 52), 18, (0, 200, 83, 255), 7)
        rr(dr, (cx + 20, 40, cx + 52, 120), 8, (0, 200, 83, 255), 6)
    out = fin(im)
    _cache[key] = out
    return out


def arm_sprite(hand="#FFF1D6", sleeve=None, glove=False):
    key = ("arm", hand, sleeve, glove)
    if key in _cache:
        return _cache[key]
    im = new(70, 190); dr = D(im)
    line(dr, [(35, 14), (35, 140)], 13)
    if sleeve:
        line(dr, [(35, 14), (35, 70)], 13, hexc(sleeve))
        line(dr, [(35, 14), (35, 70)], 5, hexc(sleeve))
    ell(dr, (35 - 19, 128, 35 + 19, 166), (255, 255, 255, 255) if glove else hexc(hand), 7)
    out = fin(im); _cache[key] = out
    return out


def leg_sprite(shoe="#212121"):
    key = ("leg", shoe)
    if key in _cache:
        return _cache[key]
    im = new(80, 200); dr = D(im)
    line(dr, [(40, 6), (40, 160)], 15)
    ell(dr, (40 - 14, 150, 40 + 44, 184), hexc(shoe), 7)
    out = fin(im); _cache[key] = out
    return out


def hand_float(hand="#FFF1D6", sleeve="#FF5252"):
    """Mano flotante 'desencarnada' con manga (sostiene calendarios, volantes, mapas)."""
    key = ("hf", hand, sleeve)
    if key in _cache:
        return _cache[key]
    im = new(220, 300); dr = D(im)
    rr(dr, (60, 150, 160, 300), 18, hexc(sleeve), 8)
    rr(dr, (50, 110, 170, 175), 24, hexc(hand), 8)
    for i, x in enumerate((58, 88, 118, 148)):
        rr(dr, (x - 4, 40 + (i in (1, 2)) * -14, x + 28, 130), 14, hexc(hand), 7)
    rr(dr, (24, 110, 70, 160), 18, hexc(hand), 7)
    out = fin(im); _cache[key] = out
    return out


def shadow_sprite(w=260, h=60):
    key = ("shadow", w, h)
    if key in _cache:
        return _cache[key]
    im = new(w, h); dr = D(im)
    dr.ellipse(P(4, 4, w - 4, h - 4), fill=(0, 0, 0, 140))
    out = fin(im); _cache[key] = out
    return out


# ---------------- objetos (props) ----------------
KINDS = [  # regex -> tipo
    (r"tape|ruler|measur|regla|cinta m", "tape"), (r"\bmap|mapa|treasure|tesoro", "map"), (r"\bkey\b|llave", "key"),
    (r"soccer|ball|bal[oó]n|pelota", "ball"), (r"trophy|cup\b|trofeo|copa", "trophy"), (r"flag|bandera", "flag"), (r"rope|cuerda|string|hilo", "rope"),
    (r"flashlight|torch|linterna|antorcha", "torch"), (r"camera|c[aá]mara|photo", "camera"), (r"telescop|binocular", "telescope"),
    (r"book|libro|notebook|cuaderno|blueprint|plano", "book"), (r"hammer|martillo|wrench|llave inglesa|tool|herramienta", "hammer"),
    (r"gear|engranaj", "gear"), (r"bulb|lamp|l[aá]mpara|bombilla|idea", "bulb"), (r"rocket|cohete", "rocket"),
    (r"\bcar\b|auto|truck|coche|camion|bus", "car"), (r"boat|ship|barco|sail", "boat"), (r"plane|airplane|avi[oó]n", "plane"),
    (r"thermometer|term[oó]metro|temperature|grados", "thermo"), (r"calendar|calendario", "calendar"), (r"clock|reloj|watch", "clock"),
    (r"newspaper|peri[oó]dic|headline", "news"), (r"ice cream|helado|cake|pastel|cone", "icecream"), (r"coin|moneda|gold|oro", "coin"),
    (r"rock|stone|piedra|meteor|asteroid", "rock"), (r"planet|planeta|moon|luna|sun\b|sol\b", "planet"), (r"star|estrella", "star"),
    (r"box|crate|caja|cofre|chest|barrel", "crate"), (r"sign|cartel|letrero|poster", "sign"), (r"fish|pez", "fish"),
    (r"umbrella|paraguas", "umbrella"), (r"kite|cometa|globo|balloon", "kite"), (r"magnet|im[aá]n", "magnet"), (r"battery|pila|bater", "battery"),
    (r"brick|ladrillo", "brick"), (r"egg|huevo", "egg"), (r"leaf|hoja|flower|flor|plant", "flower"), (r"bridge|puente|tower|torre", "tower"),
]
BIG = {"car", "boat", "plane", "rocket", "sign", "planet", "crate", "tower"}
INSERT = {"calendar", "thermo", "clock", "news", "map", "tape", "key", "coin", "book"}


def kind_of(props, fallback_text=""):
    s = " ".join(props or []) + " " + (fallback_text or "")
    for rx, k in KINDS:
        if re.search(rx, s.lower()):
            return k
    return "sign"


def prop_sprite(kind, label="", size=240):
    """(sprite RGBA, agarre) del objeto. El agarre es el punto (en px del sprite) donde lo sujeta la mano."""
    key = ("prop", kind, label, size)
    if key in _cache:
        return _cache[key]
    im = new(300, 300); dr = D(im)
    g = (150, 230)
    Y, R_, B, G_, W_ = (255, 214, 0, 255), (255, 61, 61, 255), (41, 121, 255, 255), (0, 200, 83, 255), (255, 255, 255, 255)
    if kind == "tape":
        rr(dr, (40, 100, 260, 200), 24, Y, 8)
        for x in range(70, 240, 28): line(dr, [(x, 100), (x, 124)], 5)
        rr(dr, (10, 130, 50, 170), 6, (150, 150, 160, 255), 6); g = (150, 200)
    elif kind == "map":
        poly(dr, [(30, 60), (110, 40), (190, 60), (270, 40), (270, 250), (190, 270), (110, 250), (30, 270)], (255, 224, 160, 255), 8)
        line(dr, [(70, 200), (120, 150), (170, 190), (230, 100)], 6); text(dr, (232, 100), "X", 46, R_, 0)
        g = (150, 260)
    elif kind == "key":
        ell(dr, (60, 40, 150, 130), Y, 8); ell(dr, (90, 70, 120, 100), (0, 0, 0, 0), 6)
        rr(dr, (130, 75, 270, 95), 6, Y, 7); rr(dr, (220, 90, 244, 140), 4, Y, 6); rr(dr, (252, 90, 270, 125), 4, Y, 6); g = (110, 120)
    elif kind == "ball":
        ell(dr, (50, 50, 250, 250), W_, 9); poly(dr, [(150, 105), (192, 135), (176, 185), (124, 185), (108, 135)], BLACK, 0)
        for a in range(5):
            x, y = 150 + 98 * math.cos(math.radians(a * 72 - 90)), 150 + 98 * math.sin(math.radians(a * 72 - 90)); line(dr, [(150 + 45 * math.cos(math.radians(a * 72 - 90)), 150 + 45 * math.sin(math.radians(a * 72 - 90))), (x, y)], 6)
        g = (150, 150)
    elif kind == "trophy":
        poly(dr, [(80, 50), (220, 50), (200, 150), (150, 180), (100, 150)], Y, 8); arc(dr, (30, 60, 100, 130), 90, 270, 9); arc(dr, (200, 60, 270, 130), 270, 90, 9)
        rr(dr, (135, 175, 165, 225), 3, Y, 7); rr(dr, (95, 222, 205, 258), 8, Y, 8); g = (150, 240)
    elif kind == "flag":
        line(dr, [(70, 30), (70, 280)], 11); poly(dr, [(76, 40), (250, 70), (76, 130)], R_, 8); g = (70, 250)
    elif kind == "rope":
        for i, r_ in enumerate((90, 70, 50)):
            ell(dr, (150 - r_, 150 - r_ * .8, 150 + r_, 150 + r_ * .8), None, 14, (150, 100, 40, 255)); ell(dr, (150 - r_, 150 - r_ * .8, 150 + r_, 150 + r_ * .8), None, 5, BLACK)
        g = (150, 150)
    elif kind == "torch":
        poly(dr, [(120, 40), (240, 0), (240, 100)], (255, 245, 157, 160), 0) if False else None
        rr(dr, (110, 130, 170, 280), 14, (120, 120, 135, 255), 8); rr(dr, (95, 80, 185, 140), 16, (160, 160, 175, 255), 8)
        poly(dr, [(105, 80), (20, 8), (270, 8), (185, 80)], (255, 245, 157, 120), 0); g = (140, 230)
    elif kind == "camera":
        rr(dr, (40, 90, 260, 230), 22, (60, 60, 70, 255), 8); ell(dr, (110, 105, 190, 185), (150, 200, 255, 255), 8); rr(dr, (60, 70, 110, 96), 6, R_, 6); g = (150, 215)
    elif kind == "telescope":
        poly(dr, [(30, 190), (30, 130), (250, 70), (250, 130)], (180, 140, 60, 255), 8); rr(dr, (230, 62, 270, 140), 8, Y, 7); g = (110, 170)
    elif kind == "book":
        rr(dr, (60, 40, 240, 260), 10, B, 8); rr(dr, (80, 60, 230, 250), 4, W_, 5)
        for y in (95, 130, 165, 200): line(dr, [(100, y), (205, y)], 5)
        g = (150, 250)
    elif kind == "hammer":
        rr(dr, (130, 80, 170, 280), 8, (160, 110, 60, 255), 8); rr(dr, (60, 40, 240, 100), 12, (150, 150, 165, 255), 8); g = (150, 240)
    elif kind == "gear":
        for a in range(8):
            x, y = 150 + 105 * math.cos(math.radians(a * 45)), 150 + 105 * math.sin(math.radians(a * 45)); ell(dr, (x - 24, y - 24, x + 24, y + 24), (160, 160, 175, 255), 6)
        ell(dr, (60, 60, 240, 240), (160, 160, 175, 255), 8); ell(dr, (115, 115, 185, 185), (0, 0, 0, 0), 8); g = (150, 150)
    elif kind == "bulb":
        ell(dr, (70, 20, 230, 190), (255, 245, 120, 255), 8); rr(dr, (112, 185, 188, 250), 8, (170, 170, 180, 255), 7)
        for a in (-60, -30, 0, 30, 60): line(dr, [(150 + 100 * math.sin(math.radians(a)), 105 - 100 * math.cos(math.radians(a))), (150 + 128 * math.sin(math.radians(a)), 105 - 128 * math.cos(math.radians(a)))], 7)
        g = (150, 240)
    elif kind == "rocket":
        poly(dr, [(150, 10), (205, 90), (205, 220), (95, 220), (95, 90)], W_, 8); poly(dr, [(150, 10), (190, 70), (110, 70)], R_, 7)
        ell(dr, (120, 100, 180, 160), (150, 200, 255, 255), 7); poly(dr, [(95, 170), (50, 235), (95, 220)], R_, 7); poly(dr, [(205, 170), (250, 235), (205, 220)], R_, 7)
        poly(dr, [(120, 222), (150, 290), (180, 222)], (255, 160, 0, 255), 6); g = (150, 150)
    elif kind == "car":
        rr(dr, (20, 150, 280, 230), 24, R_, 8); poly(dr, [(70, 150), (100, 90), (200, 90), (240, 150)], R_, 8); poly(dr, [(88, 146), (108, 100), (148, 100), (148, 146)], (190, 235, 255, 255), 5)
        poly(dr, [(158, 146), (158, 100), (196, 100), (222, 146)], (190, 235, 255, 255), 5)
        for x in (80, 220): ell(dr, (x - 30, 200, x + 30, 260), (50, 50, 60, 255), 7); ell(dr, (x - 12, 218, x + 12, 242), (200, 200, 210, 255), 4)
        g = (150, 150)
    elif kind == "boat":
        poly(dr, [(30, 190), (270, 190), (230, 255), (70, 255)], R_, 8); line(dr, [(150, 190), (150, 30)], 9); poly(dr, [(156, 40), (156, 175), (250, 175)], W_, 7); g = (150, 200)
    elif kind == "plane":
        ell(dr, (20, 120, 280, 190), W_, 8); poly(dr, [(120, 150), (170, 150), (130, 60), (100, 60)], B, 7); poly(dr, [(120, 160), (170, 160), (130, 250), (100, 250)], B, 7)
        poly(dr, [(30, 140), (10, 90), (60, 130)], B, 6); g = (150, 155)
    elif kind == "thermo":
        rr(dr, (120, 20, 180, 220), 30, W_, 8); ell(dr, (100, 190, 200, 290), R_, 8); rr(dr, (140, 90, 160, 230), 8, R_, 0)
        for y in (50, 80, 110, 140): line(dr, [(184, y), (210, y)], 5)
        g = (150, 150)
    elif kind == "calendar":
        rr(dr, (40, 40, 260, 260), 14, W_, 8); rr(dr, (40, 40, 260, 100), 14, R_, 8)
        for r_ in range(3):
            for c_ in range(4): rr(dr, (62 + c_ * 50, 120 + r_ * 44, 90 + c_ * 50, 146 + r_ * 44), 3, (220, 230, 245, 255), 3)
        if label: text(dr, (150, 70), label[:7], 36, W_, 4)
        g = (150, 150)
    elif kind == "clock":
        ell(dr, (40, 40, 260, 260), W_, 9); line(dr, [(150, 150), (150, 80)], 9); line(dr, [(150, 150), (200, 170)], 9); ell(dr, (140, 140, 160, 160), BLACK, 0); g = (150, 150)
    elif kind == "news":
        rr(dr, (30, 30, 270, 270), 6, (245, 245, 235, 255), 8); text(dr, (150, 75), (label or "NOTICIA")[:10], 44, BLACK, 0)
        rr(dr, (50, 120, 130, 200), 4, (190, 190, 190, 255), 4)
        for y in (125, 150, 175, 200): line(dr, [(145, y), (250, y)], 5)
        line(dr, [(50, 235), (250, 235)], 5); g = (150, 150)
    elif kind == "icecream":
        poly(dr, [(95, 130), (205, 130), (150, 290)], (255, 190, 90, 255), 8); ell(dr, (80, 60, 220, 150), (255, 130, 190, 255), 8); ell(dr, (100, 20, 200, 90), (255, 255, 255, 255), 8); ell(dr, (140, 8, 162, 30), R_, 5); g = (150, 250)
    elif kind == "coin":
        ell(dr, (50, 50, 250, 250), Y, 9); ell(dr, (82, 82, 218, 218), None, 5); text(dr, (150, 150), "$", 100, Y, 5); g = (150, 150)
    elif kind == "rock":
        poly(dr, [(40, 220), (70, 110), (150, 60), (240, 100), (265, 220), (150, 255)], (160, 160, 175, 255), 9); g = (150, 200)
    elif kind == "planet":
        ell(dr, (60, 60, 240, 240), (255, 145, 0, 255), 9); arc(dr, (10, 120, 290, 190), 0, 360, 9); line(dr, [(95, 100), (200, 120)], 6, (255, 200, 120, 255)); g = (150, 150)
    elif kind == "star":
        pts = [(150 + (120 if i % 2 == 0 else 50) * math.cos(math.radians(i * 36 - 90)), 150 + (120 if i % 2 == 0 else 50) * math.sin(math.radians(i * 36 - 90))) for i in range(10)]
        poly(dr, pts, Y, 8); g = (150, 150)
    elif kind == "crate":
        rr(dr, (30, 60, 270, 260), 10, (190, 130, 60, 255), 9); line(dr, [(30, 60), (270, 260)], 8); line(dr, [(270, 60), (30, 260)], 8); g = (150, 150)
    elif kind == "fish":
        ell(dr, (50, 90, 220, 210), (255, 145, 0, 255), 8); poly(dr, [(210, 150), (280, 90), (280, 210)], (255, 145, 0, 255), 7); ell(dr, (80, 130, 100, 150), BLACK, 0); g = (150, 150)
    elif kind == "umbrella":
        arc(dr, (30, 40, 270, 240), 180, 360, 10); poly(dr, [(30, 140), (270, 140), (150, 40)], R_, 7); line(dr, [(150, 140), (150, 260), (180, 280)], 9); g = (150, 240)
    elif kind == "kite":
        poly(dr, [(150, 10), (230, 110), (150, 200), (70, 110)], R_, 8); line(dr, [(150, 10), (150, 200)], 5); line(dr, [(70, 110), (230, 110)], 5); line(dr, [(150, 200), (120, 260), (170, 290)], 5); g = (150, 250)
    elif kind == "magnet":
        arc(dr, (60, 40, 240, 220), 180, 360, 40, R_); arc(dr, (60, 40, 240, 220), 180, 360, 8)
        rr(dr, (50, 120, 90, 180), 3, W_, 7); rr(dr, (210, 120, 250, 180), 3, W_, 7); g = (150, 100)
    elif kind == "battery":
        rr(dr, (60, 80, 240, 220), 14, G_, 8); rr(dr, (240, 120, 268, 180), 6, (170, 170, 180, 255), 7); text(dr, (150, 150), "+", 80, W_, 4); g = (150, 150)
    elif kind == "brick":
        rr(dr, (30, 90, 270, 210), 8, (220, 90, 60, 255), 9); line(dr, [(150, 90), (150, 150)], 6); line(dr, [(30, 150), (270, 150)], 6); g = (150, 150)
    elif kind == "egg":
        ell(dr, (80, 40, 220, 260), (255, 250, 235, 255), 9); g = (150, 150)
    elif kind == "flower":
        for a in range(6): ell(dr, (150 + 55 * math.cos(math.radians(a * 60)) - 38, 90 + 55 * math.sin(math.radians(a * 60)) - 38, 150 + 55 * math.cos(math.radians(a * 60)) + 38, 90 + 55 * math.sin(math.radians(a * 60)) + 38), (255, 105, 180, 255), 6)
        ell(dr, (120, 60, 180, 120), Y, 6); line(dr, [(150, 150), (150, 280)], 9); g = (150, 260)
    elif kind == "tower":
        poly(dr, [(80, 280), (220, 280), (190, 40), (110, 40)], (190, 190, 205, 255), 9)
        for y in (90, 150, 210): line(dr, [(100, y), (200, y)], 6)
        g = (150, 280)
    else:  # sign: cartel con el texto (el texto en pantalla funciona como utileria)
        line(dr, [(150, 150), (150, 290)], 12); rr(dr, (10, 20, 290, 170), 18, (255, 245, 200, 255), 9)
        lab = (label or "?").upper()[:11]
        text(dr, (150, 95), lab, 54 if len(lab) < 7 else 36, BLACK, 0); g = (150, 280)
    out = fin(im)
    res = (out, (g[0], g[1]))
    _cache[key] = res
    return res


def arrow_sprite(color=(255, 40, 40, 255)):
    key = ("arrow", color)
    if key in _cache:
        return _cache[key]
    im = new(200, 160); dr = D(im)
    poly(dr, [(10, 80), (90, 10), (90, 55), (190, 55), (190, 105), (90, 105), (90, 150)], color, 8)
    out = fin(im); _cache[key] = out
    return out


def star4(size=60, color=(255, 255, 255, 255)):
    key = ("s4", size, color)
    if key in _cache:
        return _cache[key]
    im = new(size, size); dr = D(im); c = size / 2
    poly(dr, [(c, 0), (c + size * .12, c - size * .12), (size, c), (c + size * .12, c + size * .12), (c, size), (c - size * .12, c + size * .12), (0, c), (c - size * .12, c - size * .12)], color, 0)
    out = fin(im); _cache[key] = out
    return out


def drop_sprite():
    key = ("drop",)
    if key in _cache:
        return _cache[key]
    im = new(50, 70); dr = D(im)
    poly(dr, [(25, 4), (46, 44), (25, 66), (4, 44)], (120, 200, 255, 255), 4); ell(dr, (4, 30, 46, 66), (120, 200, 255, 255), 4)
    out = fin(im); _cache[key] = out
    return out
