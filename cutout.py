"""Renderizador 'cutout' (titeres de capas 2D) para las series de datos: personajes vectoriales planos hechos de capas
(cabeza, torso, brazos, piernas), objetos que se deslizan y 'saltan' al aparecer, manos flotantes, ojos que parpadean,
zooms comicos, temblor de pantalla en impactos, destello blanco, lineas de velocidad, chispas, dia/noche y efectos de sonido.
100 % procedural (numpy + OpenCV + PIL), sin IA, sin GPU y sin descargas. Una escena de ~3 s tarda pocos segundos en CPU."""
import math, re, json, random, subprocess
from pathlib import Path
import numpy as np
import cv2
import cutout_art as A
import cutout_bg as B

W, H, FPS = 720, 1280, 30
FEET_Y = 960
_pm = {}


def _premult(img):
    k = id(img)
    if k not in _pm:
        a = np.asarray(img.convert("RGBA"), np.float32) / 255.0
        a[..., :3] *= a[..., 3:4]
        _pm[k] = (a, img)          # se guarda img para que su id no se reutilice
    return _pm[k][0]


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def pop(x):
    """0 -> 110 % -> 100 %"""
    x = min(max(x, 0.0), 1.0)
    if x <= 0: return 0.0
    c1 = 2.2; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


class Cam:
    def __init__(self):
        self.z, self.cx, self.cy, self.sx, self.sy = 1.0, W / 2, H / 2, 0.0, 0.0


def blit(frame, img, pivot, pos, angle=0.0, scale=1.0, cam=None, alpha=1.0, flip=False, scale_y=None):
    """Dibuja un sprite RGBA con pivote, posicion en el MUNDO, angulo (grados; positivo gira el brazo colgante hacia la IZQUIERDA de la pantalla), escala y camara."""
    cam = cam or Cam()
    spr = _premult(img)
    h, w = spr.shape[:2]
    th = math.radians(angle)
    c, s = math.cos(th), math.sin(th)
    sx = scale * (-1 if flip else 1) * cam.z
    sy = (scale if scale_y is None else scale_y) * cam.z
    Mx = np.array([[c * sx, -s * sy], [s * sx, c * sy]], np.float32)
    t = np.array([(pos[0] - cam.cx) * cam.z + W / 2 + cam.sx, (pos[1] - cam.cy) * cam.z + H / 2 + cam.sy], np.float32) - Mx @ np.array(pivot, np.float32)
    corners = np.array([[0, 0], [w, 0], [w, h], [0, h]], np.float32) @ Mx.T + t
    x0, y0 = np.floor(corners.min(0)).astype(int) - 1
    x1, y1 = np.ceil(corners.max(0)).astype(int) + 1
    x0c, y0c, x1c, y1c = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    if x1c <= x0c or y1c <= y0c:
        return
    M = np.hstack([Mx, (t - np.array([x0c, y0c], np.float32))[:, None]])
    roi = cv2.warpAffine(spr, M, (x1c - x0c, y1c - y0c), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    a = roi[..., 3:4] * alpha
    dst = frame[y0c:y1c, x0c:x1c].astype(np.float32)
    rgb = roi[..., :3][..., ::-1] * 255.0 * alpha       # RGB -> BGR
    frame[y0c:y1c, x0c:x1c] = np.clip(dst * (1 - a) + rgb, 0, 255).astype(np.uint8)


def _hold_pose(action, has_prop):
    a = (action or "").lower()
    if re.search(r"throw|toss|kick|launch|lanz|patea", a): return "throw"
    if re.search(r"jump|celebrat|cheer|danc|salt|leap|hooray", a): return "celebrate"
    if re.search(r"run|walk|jog|march|corr|camin|sprint|rac", a): return "walk"
    if re.search(r"point|measur|show|senal|señal|explain", a): return "point"
    if re.search(r"sleep|snor|dorm|nap", a): return "sleep"
    return "hold" if has_prop else "idle"


NIGHT_RX = re.compile(r"night|noche|dark|dusk|evening|oscur|midnight|moonlit", re.I)


class Scene:
    def __init__(self, spec, ctx, idx, n, secs):
        self.spec, self.ctx, self.idx, self.n, self.T = spec, ctx, idx, n, secs
        self.beat = spec.get("beat", "action")
        self.rnd = random.Random(f"{ctx.get('seed', 0)}-{idx}")
        txt = " ".join([str(spec.get("prompt", "")), str(spec.get("setting", "")), str(spec.get("narr", ""))])
        self.night = bool(NIGHT_RX.search(txt))
        pid = ctx.get("palette") or "sunny"
        self.pal = A.pal(pid)
        world = ctx.get("world") or "canyon"
        # mundo por escena: si el setting nombra otro lugar conocido, se usa ese
        for w in list(B.OUTDOOR | B.INDOOR | B.SPACE) + ["reef"]:
            if re.search(r"\b" + w + r"\b", str(spec.get("setting", "")).lower()):
                world = w; break
        self.world = world
        self.bg = B.make_bg(world, pid, ctx.get("seed", 0) + idx, self.night)
        props = spec.get("props") or []
        self.kind = A.kind_of(props, spec.get("prompt", "")) if props else None
        self.label = (spec.get("sign") or "").strip() or (str((spec.get("keywords") or [""])[0]).upper() if spec.get("keywords") else "")
        self.pose = _hold_pose(spec.get("action"), bool(self.kind) and self.kind not in A.BIG)
        self.insert = bool(self.kind in A.INSERT and (idx % 3 == 1) and self.beat != "impact")
        self.ev = []                                      # eventos de sonido
        self._chars()
        self._plan_sfx()

    # ---------- personajes ----------
    def _chars(self):
        cast = self.ctx.get("cast") or [{"name": "Héroe", "look_en": ""}]
        names = [str(w).lower() for w in (self.spec.get("who") or [])]
        sel = [c for c in cast if str(c.get("name", "")).lower() in names or any(str(c.get("name", "")).lower() in x for x in names)] or cast[:1]
        sel = sel[:2]
        acc_all = self.pal["acc"]
        self.chars = []
        series = self.ctx.get("series", "datos_raros")
        for i, c in enumerate(sel):
            look = (c.get("look_en") or "") + " " + (self.ctx.get("accessory") or "")
            sp = A.species_for(" ".join([c.get("name", ""), c.get("look_en", ""), self.ctx.get("topic", "")])) if series == "animales_curiosos" else None
            astro = series == "espacio_curioso" and "astronaut" in look.lower() + (c.get("look_en") or "").lower() + "astronaut"
            k = cast.index(c) if c in cast else i
            self.chars.append(dict(look=look, species=sp, astro=astro, skin=A.SKINS[(k * 2 + (self.ctx.get("seed", 0) % 3)) % len(A.SKINS)],
                                   shirt=acc_all[(k + 1) % len(acc_all)], phase=self.rnd.uniform(0, 3), blink=self.rnd.uniform(1.2, 2.2)))
        n = len(self.chars)
        big = self.kind in A.BIG
        self.cs = 1.0 if n == 1 else 0.82
        if self.insert:
            self.cs *= 0.55
        xs = {1: [250 if big else 360], 2: [205, 515]}[n]
        if self.insert:
            xs = {1: [130], 2: [100, 620]}[n]
        for ch, x in zip(self.chars, xs):
            ch["x"] = x
            ch["side"] = -1 if (x > 400 and n == 2) else 1       # 1: brazo derecho de pantalla sostiene el objeto; -1: izquierdo

    def _expr(self, t):
        e = self.spec.get("expression")
        if e not in A.EXPR:
            e = {"calm": "happy", "tense": "worried", "action": "open", "impact": "surprised"}.get(self.beat, "happy")
            if self.idx == self.n - 1:
                e = "proud"
        e2 = {"worried": "surprised", "surprised": "worried" if self.idx % 2 else "proud", "open": "happy", "happy": "proud", "proud": "happy", "angry": "open", "sleepy": "sleepy"}.get(e, e)
        return e if t < 0.55 * self.T else e2

    # ---------- sonido ----------
    def _plan_sfx(self):
        ev = self.ev
        ev.append((0.04, "whoosh", 0.7))
        k = self.kind
        if k:
            sound = {"coin": "cash", "hammer": "clank", "gear": "clank", "tape": "clank", "car": "horn", "rocket": "slide", "plane": "slide", "boat": "horn",
                     "map": "scribble", "book": "scribble", "sign": "pop", "news": "scribble", "calendar": "pop", "thermo": "ding", "bulb": "ding", "star": "ding"}.get(k, "pop")
            ev.append((0.55, sound, 0.9))
        if self.spec.get("callout"):
            ev.append((0.9, "ding", 0.7))
        if self.beat == "impact":
            ev.append((0.3, "crash", 0.9)); ev.append((0.55, "boing", 0.5))
        elif self.beat == "action":
            ev.append((self.T * 0.55, "slide", 0.5))
        if self.pose == "celebrate":
            ev.append((0.5, "boing", 0.7))
        if self.pose == "sleep":
            ev.append((0.4, "snore", 0.8))
        if self.pose == "throw":
            ev.append((1.0, "whoosh", 0.8))

    # ---------- dibujo ----------
    def frame(self, t):
        T = self.T
        cam = Cam()
        p = t / T
        cam.z = 1.0 + 0.07 * p
        cam.cx = W / 2 + (p - 0.5) * 36 * (1 if self.idx % 2 == 0 else -1)
        head = (self.chars[0]["x"], FEET_Y - 600 * self.cs)
        if self.beat == "tense":
            cam.z = 1.0 + 0.16 * p; cam.cx = W / 2 + (head[0] - W / 2) * 0.35 * p; cam.cy = H / 2 + (head[1] - H / 2) * 0.25 * p
        if self.beat == "impact":
            q = ease_out((t - 0.2) / 0.22)
            cam.z = 1.0 + 0.28 * q * (1 - 0.0 * p); cam.cx = W / 2 + (head[0] - W / 2) * 0.7 * q; cam.cy = H / 2 + (head[1] + 120 - H / 2) * 0.6 * q
            if 0.28 < t < 0.75:
                amp = 16 * (1 - (t - 0.28) / 0.47)
                cam.sx, cam.sy = self.rnd.uniform(-amp, amp), self.rnd.uniform(-amp, amp)
        if self.insert:
            cam.z = 1.0
        M = np.array([[cam.z, 0, (B.OX * -1 - cam.cx) * cam.z + W / 2 + cam.sx], [0, cam.z, (-B.OY - cam.cy) * cam.z + H / 2 + cam.sy]], np.float32)
        fr = cv2.warpAffine(self.bg, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        if self.insert:
            fr = (fr * 0.55).astype(np.uint8)
        if self.beat == "action":
            self._speed(fr, t)
        self._vehicle(fr, t, cam)
        if self.insert:
            self._insert(fr, t, cam)
        for i, ch in enumerate(self.chars):
            self._char(fr, ch, i, t, cam)
        self._big_prop(fr, t, cam)
        self._fx(fr, t, cam)
        if self.night:
            self._vignette(fr)
        return fr

    def _speed(self, fr, t):
        r = random.Random(int(t * 15) + self.idx * 97)
        ov = fr.copy()
        for _ in range(14):
            y = r.randrange(80, H - 80); x = r.randrange(-100, W); L = r.randrange(160, 420)
            cv2.line(ov, (x, y), (x + L, y), (255, 255, 255), r.choice((2, 3, 5)))
        cv2.addWeighted(ov, 0.55, fr, 0.45, 0, fr)

    def _vignette(self, fr):
        if not hasattr(self, "_vg"):
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            d = np.sqrt(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .6)) ** 2)
            self._vg = np.clip(1.15 - d * 0.9, 0.35, 1)[..., None]
        fr[:] = (fr * self._vg).astype(np.uint8)

    def _arm_angles(self, ch, t):
        """(izq, der) en grados; el que sostiene lleva el objeto."""
        ph = ch["phase"]; pose = self.pose
        idle = (8 + 4 * math.sin(2 * t + ph), -8 - 4 * math.sin(2 * t + ph))
        if self.insert or pose in ("idle", "sleep"):
            L, Rr = idle
        elif pose == "hold":
            hold = -(105 + 6 * math.sin(3 * t + ph))
            L, Rr = (8, hold) if ch["side"] == 1 else (-hold, -8)
        elif pose == "point":
            ext = -(88 + 5 * math.sin(4 * t))
            L, Rr = (8, ext) if ch["side"] == 1 else (-ext, -8)
        elif pose == "celebrate":
            w_ = 12 * math.sin(11 * t + ph)
            L, Rr = 150 + w_, -150 - w_
        elif pose == "walk":
            s = 32 * math.sin(9 * t + ph); L, Rr = s, s
        elif pose == "throw":
            q = ease_out((t - 0.7) / 0.3)
            ang = -(175 - 150 * q) if t > 0.4 else -(120)
            L, Rr = (8, ang) if ch["side"] == 1 else (-ang, -8)
        else:
            L, Rr = idle
        return L, Rr

    def _char(self, fr, ch, i, t, cam):
        s = self.cs
        pose = self.pose
        slide = ease_out((t - 0.04 - 0.12 * i) / 0.5)
        x = ch["x"] + (1 - slide) * (-520 if ch["x"] < W / 2 else 520)
        moving = slide < 0.98 or pose == "walk"
        bob = -abs(math.sin(t * 9 + ch["phase"])) * 16 * s if moving else math.sin(t * 2.2 + ch["phase"]) * 3
        if pose == "celebrate":
            bob = -abs(math.sin(t * 6 + ch["phase"])) * 70 * s
        if pose == "sleep":
            bob = math.sin(t * 1.6) * 6
        fy = FEET_Y
        skin, shirt, look = ch["skin"], ch["shirt"], ch["look"]
        sp, astro = ch["species"], ch["astro"]
        # sombra dura
        sh = A.shadow_sprite()
        blit(fr, sh, (130, 30), (x, fy + 8), 0, s * (1.0 - bob / 400 * -1 if False else 1.0), cam)
        # piernas
        legA = 24 * math.sin(9 * t + ch["phase"]) if moving else 0
        leg = A.leg_sprite()
        blit(fr, leg, (40, 6), (x - 36 * s, fy - 168 * s + bob), legA, s, cam, flip=True)
        blit(fr, leg, (40, 6), (x + 36 * s, fy - 168 * s + bob), -legA, s, cam)
        # torso
        torso = A.torso_sprite(shirt, look, sp, astro)
        blit(fr, torso, (120, 262), (x, fy - 150 * s + bob), 0, s * (1 + 0.012 * math.sin(2.4 * t)), cam)
        # brazos
        aL, aR = self._arm_angles(ch, t)
        arm = A.arm_sprite(sp["skin"] if sp else skin, None, glove=False)
        shy = fy - 372 * s + bob
        blit(fr, arm, (35, 14), (x - 78 * s, shy), aL, s, cam)
        blit(fr, arm, (35, 14), (x + 78 * s, shy), aR, s, cam)
        # objeto en la mano (el que sostiene)
        if self.kind and self.kind not in A.BIG and not self.insert and i < 2:
            if (i == 0) or (len(self.chars) == 2 and i == 1 and False):
                th = aR if ch["side"] == 1 else aL
                sgn = 1 if ch["side"] == 1 else -1
                px = x + sgn * 78 * s; py = shy
                tip = (px + 147 * s * -math.sin(math.radians(th)), py + 147 * s * math.cos(math.radians(th)))
                sprite, grip = A.prop_sprite(self.kind, self.label)
                q = pop((t - 0.5) / 0.3)
                pos = tip
                ang = 0.25 * th
                if pose == "throw" and t > 0.95:
                    u = t - 0.95
                    pos = (tip[0] + sgn * 520 * u, tip[1] - 260 * u + 520 * u * u); ang = 300 * u
                if q > 0:
                    blit(fr, sprite, grip, pos, ang, 0.62 * s / 0.8 * q * 0.9, cam)
        # cabeza
        expr = self._expr(t)
        blink = ((t + ch["phase"]) % ch["blink"]) < 0.13
        hd = A.head_sprite(skin, expr, blink, look, sp, astro)
        tilt = 3 * math.sin(2 * t + ch["phase"]) + (6 if pose == "celebrate" and math.sin(11 * t) > 0 else 0)
        blit(fr, hd, (130, 270), (x, fy - 385 * s + bob), tilt, s, cam)
        if expr == "worried" and t > 0.3:
            dr_ = A.drop_sprite(); yy = (t * 1.5) % 1
            blit(fr, dr_, (25, 35), (x + 95 * s, fy - 560 * s + bob + 60 * yy * s), 0, s * 0.9, cam, alpha=1 - yy * .6)
        if expr == "sleepy":
            for k in range(3):
                u = (t * 0.6 + k / 3) % 1
                im_ = A.star4(40, (255, 255, 255, 255)); blit(fr, im_, (20, 20), (x + 110 * s + 30 * u, fy - 600 * s - 140 * u), 0, s * (0.5 + u), cam, alpha=1 - u)

    def _big_prop(self, fr, t, cam):
        k = self.kind
        if k not in A.BIG or k in ("car", "boat", "plane") or self.insert:
            return
        sprite, grip = A.prop_sprite(k, self.label)
        q = pop((t - 0.45) / 0.35)
        if q <= 0:
            return
        if k == "rocket":
            y = FEET_Y - 100 - max(0, t - 0.8) ** 2 * 260
            blit(fr, sprite, grip, (535, y), 0, 1.5 * q, cam)
        elif k == "planet":
            blit(fr, sprite, grip, (520, 330 + 14 * math.sin(2 * t)), 8 * math.sin(t), 1.25 * q, cam)
        elif k == "tower":
            blit(fr, sprite, grip, (560, FEET_Y), 0, 1.7 * q, cam)
        else:  # crate / sign
            blit(fr, sprite, grip, (545, FEET_Y), 0, 1.15 * q, cam)

    def _vehicle(self, fr, t, cam):
        if self.kind not in ("car", "boat", "plane") or self.insert:
            return
        sprite, grip = A.prop_sprite(self.kind, self.label)
        u = ease_out(t / (self.T * 0.8))
        if self.kind == "plane":
            x, y = -250 + u * 1100, 340 - 80 * u
        else:
            x, y = -250 + u * 1100, FEET_Y - 90
        blit(fr, sprite, (150, 230), (x, y + 60), -3 if self.kind == "plane" else 0, 1.5, cam)
        if self.night and self.kind == "car":
            ov = fr.copy()
            pts = np.array([[x + 190, y - 20], [x + 520, y - 90], [x + 520, y + 80]], np.int32)
            cv2.fillPoly(ov, [pts], (200, 255, 255)); cv2.addWeighted(ov, 0.4, fr, 0.6, 0, fr)

    def _insert(self, fr, t, cam):
        """Plano de detalle: el objeto grande sostenido por una mano flotante (calendario, termometro, mapa...)."""
        sprite, grip = A.prop_sprite(self.kind, self.label)
        q = pop((t - 0.15) / 0.35)
        if q <= 0:
            return
        hf = A.hand_float()
        cx, cy = 400, 560
        drift = 10 * math.sin(2.2 * t)
        blit(fr, sprite, (150, 150), (cx, cy + drift), 4 * math.sin(t * 1.5), (1.45 if self.kind in ('tape', 'key', 'coin') else 2.35) * q, cam)
        blit(fr, hf, (110, 40), (cx + 40, cy + 330 + drift), 0, 1.5 * q, cam)
        if self.kind == "calendar":                      # el calendario pasa de pagina
            pass
        if self.spec.get("callout") and t > 0.8:
            ar = A.arrow_sprite()
            blit(fr, ar, (190, 80), (cx - 190, cy + 200), -20, 0.9 * pop((t - 0.8) / 0.25) * (1 + 0.06 * math.sin(10 * t)), cam)

    def _fx(self, fr, t, cam):
        if self.spec.get("callout") and not self.insert and self.kind and t > 0.9:
            ar = A.arrow_sprite()
            tgt = (self.chars[0]["x"] + 210 * self.cs, FEET_Y - 310 * self.cs)
            blit(fr, ar, (190, 80), tgt, 0, 0.55 * pop((t - 0.9) / 0.25) * (1 + 0.07 * math.sin(10 * t)), cam, flip=False)
        if self.beat == "impact":
            if 0.28 < t < 0.4:
                a = 0.75 * (1 - (t - 0.28) / 0.12)
                fr[:] = np.clip(fr.astype(np.float32) * (1 - a) + 255 * a, 0, 255).astype(np.uint8)
            if 0.3 < t < 0.9:
                r = random.Random(self.idx * 31)
                for k in range(9):
                    ang = r.uniform(0, 6.28); d = 80 + 360 * ease_out((t - 0.3) / 0.5)
                    st = A.star4(70, (255, 235, 59, 255))
                    blit(fr, st, (35, 35), (W / 2 + math.cos(ang) * d, 560 + math.sin(ang) * d * .9), t * 200, 0.5 + 0.5 * r.random(), cam, alpha=max(0, 1 - (t - 0.3) / 0.6))
        elif self.pose == "celebrate" or (self.idx == self.n - 1 and t > 0.8):
            for k in range(5):
                u = (t * 1.2 + k / 5) % 1
                st = A.star4(60, (255, 255, 255, 255))
                blit(fr, st, (30, 30), (W / 2 + math.sin(k * 2.1) * 260, 380 + 260 * u), t * 160 + k * 40, 0.5 + 0.4 * math.sin(k + t * 4), cam, alpha=1 - u * .8)


def spec_from_episode(e, i):
    """Escena i del episodio a partir de e['scenes'] o, como respaldo, de los campos sueltos."""
    sc = (e.get("scenes") or [])
    if i < len(sc):
        s = dict(sc[i])
    else:
        s = {"prompt": (e.get("clips") or [""])[i] if i < len(e.get("clips") or []) else ""}
    s.setdefault("props", (e.get("props") or [[]])[i] if i < len(e.get("props") or []) else [])
    s.setdefault("action", (e.get("actions") or [""])[i] if i < len(e.get("actions") or []) else "")
    s.setdefault("callout", (e.get("callouts") or [""])[i] if i < len(e.get("callouts") or []) else "")
    s.setdefault("keywords", (e.get("keywords") or [[]])[i] if i < len(e.get("keywords") or []) else [])
    s.setdefault("beat", (e.get("beats") or ["action"] * 20)[i] if i < len(e.get("beats") or []) else "action")
    s["narr"] = e["narration"][i] if i < len(e.get("narration", [])) else ""
    return s


def ctx_from_episode(e):
    cb = e.get("combo") or {}
    return {"series": e.get("series", "datos_raros"), "palette": cb.get("palette"), "world": cb.get("world"), "seed": e.get("seed") or cb.get("seed") or 0,
            "cast": e.get("cast") or [], "topic": e.get("topic", ""), "accessory": e.get("accessory", "")}


def render_clip(e, i, out_mp4, secs):
    """Renderiza la escena i a un mp4 de 720x1280 a 30 fps y guarda sus eventos de sonido en <clip>.sfx.json."""
    out_mp4 = Path(out_mp4)
    n = len(e["narration"])
    sc = Scene(spec_from_episode(e, i), ctx_from_episode(e), i, n, secs)
    frames = int(round(secs * FPS))
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "20", "-pix_fmt", "yuv420p", "-an", str(out_mp4)]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        for f in range(frames):
            pr.stdin.write(sc.frame(f / FPS).tobytes())
    finally:
        pr.stdin.close(); pr.wait()
    out_mp4.with_suffix(".sfx.json").write_text(json.dumps(sc.ev))
    return out_mp4
