"""Animación 2.5D en CPU (sin GPU, sin servicios de pago): convierte una imagen fija en un clip con movimiento real NIVEL DIOS.

1. Separa el personaje del fondo (rembg/u2netp ONNX local; si falla, GrabCut de OpenCV; si falla, una elipse).
2. Rellena el hueco del fondo (inpaint) y lo desenfoca (profundidad de campo).
3. Mueve las capas por separado en cada fotograma: paralaje de cámara EXTREMO, respiración, rebote al \"hablar\",
   squash & stretch INTENSO, inclinación, temblor, golpe de impacto con sacudida de cámara y destello POTENTE,
   partículas (polvo, brasas, lluvia, chispas), líneas de velocidad, viñeta y grano.
Todo con numpy/OpenCV; ~5-8 s de CPU por clip de 5 s. MODO DIOS ACTIVADO."""
import math, random, re, subprocess
from pathlib import Path
import numpy as np
import cv2

W, H, FPS = 720, 1280, 30
BEAT_K = {"calm": 0.9, "tense": 1.4, "action": 2.4, "impact": 2.8, "epic": 3.2}
_session = None


def _cover(img, w=W, h=H):
    ih, iw = img.shape[:2]
    s = max(w / iw, h / ih)
    r = cv2.resize(img, (int(iw * s) + 1, int(ih * s) + 1), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    y0, x0 = (r.shape[0] - h) // 2, (r.shape[1] - w) // 2
    return r[y0:y0 + h, x0:x0 + w]


def _grabcut(img):
    try:
        w, h = W // 3, H // 3
        small = cv2.resize(img, (w, h))
        mask = np.zeros((h, w), np.uint8)
        cv2.grabCut(small, mask, (int(.08 * w), int(.1 * h), int(.84 * w), int(.82 * h)),
                    np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_RECT)
        return cv2.resize(((mask == 1) | (mask == 3)).astype(np.float32), (W, H))
    except Exception:
        return None


def _ellipse():
    m = np.zeros((H, W), np.float32)
    cv2.ellipse(m, (W // 2, int(H * .58)), (int(W * .34), int(H * .32)), 0, 0, 360, 1.0, -1)
    return m


def _ok(m):
    return m is not None and 0.04 < float((m > 0.5).mean()) < 0.8


def _mask(img):
    global _session
    m = None
    try:
        from rembg import remove, new_session
        from PIL import Image
        if _session is None:
            _session = new_session("u2netp")
        pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        m = np.array(remove(pil, session=_session, only_mask=True)).astype(np.float32) / 255
    except Exception as ex:
        print("[animate] rembg no disponible:", str(ex)[:100], flush=True)
    if not _ok(m):
        m = _grabcut(img)
    if not _ok(m):
        m = _ellipse()
    # quita manchas pequeñas y suaviza el borde
    b = (m > 0.5).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(b)
    keep = np.zeros_like(b)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] > 0.012 * W * H:
            keep[lab == i] = 1
    if keep.sum() == 0:
        keep = b
    m = m * cv2.dilate(keep, np.ones((9, 9), np.uint8)).astype(np.float32)
    m = cv2.GaussianBlur(m, (0, 0), 1.4)
    m = np.clip((m - 0.12) / 0.76, 0, 1)
    return cv2.erode(m, np.ones((2, 2), np.uint8))


def _plate(img, m):
    sw, sh = W // 2, H // 2
    small = cv2.resize(img, (sw, sh), interpolation=cv2.INTER_AREA)
    ms = cv2.dilate((cv2.resize(m, (sw, sh)) > 0.2).astype(np.uint8), np.ones((17, 17), np.uint8))
    inp = cv2.inpaint(small, ms, 7, cv2.INPAINT_TELEA)
    bg = cv2.resize(inp, (W, H), interpolation=cv2.INTER_CUBIC)
    return cv2.GaussianBlur(bg, (0, 0), 4.5)


def _M3(s=1.0, sx=1.0, sy=1.0, rot=0.0, shear=0.0, tx=0.0, ty=0.0, anchor=(W / 2, H / 2)):
    c, sn = math.cos(rot), math.sin(rot)
    A = np.array([[c, -sn], [sn, c]]) @ np.array([[s * sx, shear], [0.0, s * sy]])
    a = np.array(anchor, dtype=np.float64)
    out = np.eye(3)
    out[:2, :2] = A
    out[:2, 2] = a - A @ a + np.array([tx, ty])
    return out


class _Particles:
    def __init__(self, kind, rng, n=120):
        self.kind, self.rng = kind, rng
        self.x = np.array([rng.uniform(0, W) for _ in range(n)])
        self.y = np.array([rng.uniform(0, H) for _ in range(n)])
        self.z = np.array([rng.uniform(0.25, 1.0) for _ in range(n)])
        self.ph = np.array([rng.uniform(0, 6.28) for _ in range(n)])

    def draw(self, canvas, t, front):
        sel = self.z > 0.62 if front else self.z <= 0.62
        for x0, y0, z, ph in zip(self.x[sel], self.y[sel], self.z[sel], self.ph[sel]):
            if self.kind == "rain":
                x = (x0 - 260 * t * z) % W
                y = (y0 + 1500 * t * z) % H
                cv2.line(canvas, (int(x), int(y)), (int(x + 10 * z), int(y - 38 * z)), (215, 205, 190), 1 if z < .8 else 2)
            elif self.kind == "embers":
                x = (x0 + 30 * math.sin(t * 2 + ph) * z) % W
                y = (y0 - 160 * t * z) % H
                r = max(1, int((2 + 3 * z) * (0.6 + 0.4 * math.sin(t * 9 + ph))))
                cv2.circle(canvas, (int(x), int(y)), r + (3 if front else 0), (30, 120 + int(90 * z), 255), -1)
            else:  # polvo / motas de luz / chispas
                x = (x0 + 22 * math.sin(t * 0.9 + ph) + 40 * t * z) % W
                y = (y0 + 18 * math.cos(t * 0.7 + ph) - 25 * t * z) % H
                cv2.circle(canvas, (int(x), int(y)), int(1 + 3 * z) + (3 if front else 0), (215, 235, 255), -1)


def _speed_lines(rng, k=10):
    out = []
    for _ in range(k):
        c = np.zeros((H, W), np.uint8)
        cx, cy = W / 2, H * 0.47
        for _ in range(180):
            a = rng.uniform(0, 6.283)
            r1, r2 = rng.uniform(0.42, 0.55) * H, rng.uniform(0.75, 1.0) * H
            cv2.line(c, (int(cx + r1 * math.cos(a)), int(cy + r1 * math.sin(a))),
                     (int(cx + r2 * math.cos(a)), int(cy + r2 * math.sin(a))), 255, rng.choice((1, 1, 2, 3)))
        out.append(cv2.GaussianBlur(c, (3, 3), 0).astype(np.float32) / 255)
    return out


def _kind(context):
    c = (context or "").lower()
    if re.search(r"rain|storm|tormenta|lluvia|monsoon", c):
        return "rain"
    if re.search(r"volcan|lava|fire|flam|burn|ember|explo|forge|heist|explosion|impacto", c):
        return "embers"
    return "dust"


def render_clip(png, out_mp4, secs=4.5, beat="tense", idx=0, context="", seed=None):
    img = cv2.imread(str(png))
    if img is None:
        raise RuntimeError("no se pudo leer la imagen")
    img = _cover(img)
    m = _mask(img)
    bg = _plate(img, m)
    ys, xs = np.where(m > 0.5)
    feet = (float(xs.mean()), float(ys.max())) if len(xs) else (W / 2, H * .85)
    pm = np.dstack([img.astype(np.float32) * m[..., None], m * 255.0]).astype(np.float32)
    k = BEAT_K.get(beat, 1.4)
    # zoom maximo que mantiene TODO el personaje (manos y objeto incluidos) dentro del cuadro con 3 % de margen
    smax = 2.1
    if len(xs):
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        for lo, hi, c, mlo, mhi in ((x0, x1, W / 2, 0.03 * W, 0.97 * W), (y0, y1, H / 2, 0.03 * H, 0.97 * H)):
            if lo < c:
                smax = min(smax, (c - mlo) / max(c - lo, 1))
            if hi > c:
                smax = min(smax, (mhi - c) / max(hi - c, 1))
    smax = max(1.0, smax)
    pan_lim = max(0.0, (smax - 1.0)) * 180  # si no hay holgura, casi no hay paneo
    rng = random.Random(seed if seed is not None else idx * 977 + 13)
    nrng = np.random.default_rng(idx + 5)
    parts = _Particles(_kind(context), rng)
    lines = _speed_lines(rng) if beat in ("action", "impact", "epic") else None
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vign = (1 - 0.28 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2)[..., None].clip(0.55, 1)
    grain = [nrng.normal(0, 2.8, (H, W, 1)).astype(np.float32) for _ in range(5)]
    cam = idx % 4
    n = int(secs * FPS)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", str(Path(out_mp4).resolve())]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for f in range(n):
            t, p = f / FPS, f / max(n - 1, 1)
            # --- cámara (paralaje EXTREMO: el fondo se mueve menos que el personaje)
            zc = 0.18 * k * (p if cam in (0, 2) else 1 - p if cam == 1 else 0.5 + 0.5 * math.sin(p * 3))
            zc = min(zc, max(smax - 1.0 - 0.02, 0.0))
            pan = (p - 0.5) * 110 * k * (1 if cam in (2, 0) else -1)
            pan = max(-pan_lim, min(pan_lim, pan))
            shake = np.zeros(2)
            flash = 0.0
            if beat in ("impact", "epic"):
                d = math.exp(-t * 4.8)
                shake += 28 * d * np.array([math.sin(t * 210), math.cos(t * 190)])
                flash = 0.85 * math.exp(-t * 7.5)
            elif beat == "action":
                shake += 7.5 * np.array([nrng.normal(), nrng.normal()])
            elif beat == "tense":
                shake += 2.2 * np.array([nrng.normal(), nrng.normal()])
            cam_bg = _M3(s=1.15 + 0.45 * zc, tx=-pan * 0.35 + shake[0] * .6, ty=shake[1] * .6)
            cam_sub = _M3(s=1.0 + 1.15 * zc, tx=pan * 0.9 + shake[0], ty=shake[1])
            # --- animación del personaje (anclada a los pies) — NIVEL DIOS
            env = max(0.0, math.sin(2 * math.pi * 4.8 * t) + 0.7 * math.sin(2 * math.pi * 8.1 * t + 1.3)) / 1.6
            env *= 0.55 + 0.45 * abs(math.sin(2 * math.pi * 0.9 * t + idx))
            sy = 1 + 0.018 * math.sin(2 * math.pi * 0.8 * t) + 0.042 * env
            sx = 1 - 0.009 * math.sin(2 * math.pi * 0.8 * t) - 0.022 * env
            bob = -(6 + 5 * k) * math.sin(2 * math.pi * (1.1 + 0.6 * k) * t) - 4.5 * env
            lean = (0.024 + 0.028 * k) * math.sin(2 * math.pi * 0.6 * t + idx)
            rot = 0.016 * math.sin(2 * math.pi * 0.9 * t + 1)
            tx = (32 * math.sin(2 * math.pi * 0.9 * t) if beat in ("action", "epic") else 0.0)
            if beat in ("impact", "epic"):
                d = math.exp(-t * 4.2)
                spring = math.cos(2 * math.pi * 3.4 * t)
                sy *= 1 - 0.22 * d * spring
                sx *= 1 + 0.15 * d * spring
                rot += 0.08 * d * math.sin(2 * math.pi * 7 * t)
            anim = _M3(sx=sx, sy=sy, rot=rot, shear=lean, tx=tx, ty=bob, anchor=feet)
            Ms = cam_sub @ anim
            bgw = cv2.warpAffine(bg, cam_bg[:2], (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
            sw = cv2.warpAffine(pm, Ms[:2], (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
            a = sw[..., 3:4] / 255.0
            out = bgw
            # partículas lejanas (detrás del personaje)
            cv_back = np.zeros((H, W, 3), np.uint8)
            parts.draw(cv_back, t, False)
            out = np.clip(out + cv_back.astype(np.float32) * 0.65, 0, 255)
            out = sw[..., :3] + out * (1 - a)
            cv_front = np.zeros((H, W, 3), np.uint8)
            parts.draw(cv_front, t, True)
            out = np.clip(out + cv2.GaussianBlur(cv_front, (9, 9), 0).astype(np.float32) * 0.85, 0, 255)
            if lines is not None:
                out = np.clip(out + lines[(f // 2) % len(lines)][..., None] * (90 if beat == "action" else 140), 0, 255)
            out = out * vign + grain[f % 5]
            if flash > 0.01:
                out = out * (1 - flash) + 255 * flash
            pr.stdin.write(np.clip(out, 0, 255).astype(np.uint8).tobytes())
    finally:
        pr.stdin.close()
        pr.wait()
    if pr.returncode:
        raise RuntimeError("ffmpeg fallo al codificar el clip animado")
    return Path(out_mp4)
