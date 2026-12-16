"""Compositor: planos (escenario + objetos + personajes + pasto delante) con camara lineal, graficos emergentes y subtitulos.
Renderiza en paralelo por grupos de planos y une con ffmpeg."""
import math, os, json, subprocess, time, hashlib
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageFilter
from . import scenes as S, characters as C, props as P, overlay as O
from .gfx import W, H, np_over, emoji, rgb

FPS = 30
SHOT_MAX = 2.9
BIG = {"hole", "plane", "ship", "terminal", "bridge", "building", "tower", "house", "bus", "truck", "tractor", "car", "carousel", "fence", "parachute"}
R_MAP = {"wide": 66, "medium": 140, "close": 235}
BLUR = {"wide": 0, "medium": 1.4, "close": 4.5}
POP_SFX = {"calendar": "pop", "counter": "pop", "number": "boing", "label": "pop", "cross": "clonk", "check": "ding", "arrow": "whoosh",
           "bars": "whoosh", "cross_section": "whoosh", "emoji": "pop", "exclaim": "pop", "question": "boing"}


def _num(v, default=0.0):
    try:
        return float(v)
    except Exception:
        import re as _re
        m = _re.search(r"-?\d+(?:[.,]\d+)?", str(v))
        return float(m.group(0).replace(",", ".")) if m else default


def _norm_prop(p):
    if isinstance(p, str):
        return {"name": p}
    return dict(p or {})


def plan(story, timeline):
    shots, events = [], []
    for i, (ln, tl) in enumerate(zip(story["lines"], timeline)):
        dur = tl["end"] - tl["start"]
        words = tl["words"]
        k = max(1, math.ceil(dur / SHOT_MAX)) if not ln.get("no_split") else 1
        cuts = [tl["start"]]
        for j in range(1, k):
            target = tl["start"] + dur * j / k
            ws = min(words, key=lambda w: abs(w[0] - target))[0] if words else target
            if ws - cuts[-1] > 0.9 and tl["end"] - ws > 0.9:
                cuts.append(ws)
        cuts.append(tl["end"])
        pop = ln.get("popup") or None
        pop_t = None
        if pop:
            at = str(pop.get("at") or "").lower().strip()
            pop_t = tl["start"] + 0.12
            if at:
                for w in words:
                    if w[2].lower().strip(".,¡!¿?").startswith(at[:5]):
                        pop_t = w[0]; break
            events.append((pop_t, pop.get("sfx") or POP_SFX.get(pop.get("type"), "pop"), 0.55))
        if ln.get("bubble"):
            events.append((tl["start"] + 0.1, "pop", 0.45))
        for sx in ln.get("sfx") or []:
            if isinstance(sx, str):
                sx = {"name": sx}
            t = tl["start"] + float(sx.get("offset", 0.0))
            if sx.get("at"):
                for w in words:
                    if w[2].lower().startswith(str(sx["at"]).lower()[:5]):
                        t = w[0]; break
            events.append((t, sx.get("name", "pop"), float(sx.get("gain", 0.6))))
        for j in range(len(cuts) - 1):
            a, b = cuts[j], cuts[j + 1]
            sh = {"line": i, "sub": j, "start": a, "end": b}
            has_pop = pop is not None and (a - 0.01 <= pop_t < b or (j == len(cuts) - 2 and pop_t >= b))
            sh["popup"] = pop if has_pop else None
            sh["pop_t"] = pop_t
            sh["bubble"] = ln.get("bubble") if j == 0 else None
            base = ln.get("shot", "medium")
            if j == 0 or has_pop:
                sh["framing"] = base; sh["camera"] = ln.get("camera", "static")
            else:
                nch = len(ln.get("characters") or [])
                alt = {"medium": "close" if nch else "wide", "close": "medium", "wide": "medium" if nch else "wide"}[base]
                sh["framing"] = alt if j % 2 == 1 else base
                sh["camera"] = ["push_in", "static", "pan_right", "static"][(i + j) % 4] if ln.get("camera", "static") == "static" else "static"
            shots.append(sh)
    return shots, events


class ShotRenderer:
    def __init__(self, story, sh, env, words):
        self.story, self.sh, self.env = story, sh, env
        ln = story["lines"][sh["line"]]
        self.ln = ln
        seed = int(story.get("seed", 7))
        setting = ln.get("setting", "field")
        if setting not in S.SETTINGS:
            setting = "field"
        f = sh["framing"]
        self.f = f
        sc = S.build(setting, seed)
        self.hy = sc["hy"]
        LW, LH = S.LW, S.LH
        world = S.blurred_back(setting, seed, BLUR[f]).copy()
        cast = story.get("cast", {})
        chars = [c for c in (ln.get("characters") or []) if c.get("id") in cast][:3]
        focus = None
        if sh.get("bubble"):
            focus = sh["bubble"].get("who")
        if not focus:
            for c in chars:
                if c.get("talk"):
                    focus = c["id"]; break
        if f == "close" and chars:
            fc = [c for c in chars if c["id"] == focus] or chars[:1]
            chars = fc
        self.focus = focus or (chars[0]["id"] if chars else None)
        R = R_MAP[f]
        top = (LH - H) / 2
        if f == "wide":
            feet = self.hy + 0.36 * (LH - self.hy)
        elif f == "medium":
            feet = top + 0.975 * H
        else:
            feet = top + 1.22 * H
        xs = {0: [], 1: [0.5], 2: [0.3, 0.7], 3: [0.2, 0.5, 0.8]}[len(chars)]
        x0 = (LW - W) / 2
        self.chars = []
        for c, fx in zip(chars, xs):
            if c.get("x") is not None:
                fx = _num(c["x"], fx)
            self.chars.append(dict(c, wx=x0 + fx * W, wy=feet, R=R, spec=cast[c["id"]]))
        # objetos
        static = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
        self.dyn = []
        props = [_norm_prop(p) for p in (ln.get("props") or [])][:3]
        for k, p in enumerate(props):
            name = p.get("name")
            if name not in P.PROPS:
                continue
            big = name in BIG
            if name in ("cloud", "bird"):
                size = P.PROP_SCALE.get(name, 2) * 70 * (1 + 0.3 * k)
                px = x0 + _num(p.get("x", 0.25 + 0.5 * (k % 2)), 0.5) * W
                py = self.hy * (0.35 + 0.12 * k)
            elif not chars:
                size = P.PROP_SCALE.get(name, 4) * R_MAP["medium"] * (0.75 if big else 1.6)
                size = min(size, LW * (1.05 if name in ("plane", "terminal", "bridge", "ship") else 0.8))
                px = x0 + _num(p.get("x", 0.5 if k == 0 else (0.25 if k == 1 else 0.78)), 0.5) * W
                py = (top + 0.8 * H) if f != "wide" else self.hy + 0.38 * (LH - self.hy)
                if name in ("plane", "parachute") and S.build(setting, seed)["kind"] == "out" and not p.get("anim") == "sink":
                    py = self.hy + 0.12 * (LH - self.hy)
                if k > 0 and not big:
                    size *= 0.6
            elif big:
                scale = {"wide": 0.85, "medium": 0.42, "close": 0.24}[f]
                size = P.PROP_SCALE.get(name, 6) * R * scale
                size = min(size, LW * 1.0)
                px = x0 + _num(p.get("x", 0.5 if len(chars) != 1 else 0.72), 0.5) * W
                py = self.hy + (0.3 if f == "wide" else 0.14) * (LH - self.hy) if f != "close" else self.hy + 0.1 * (LH - self.hy)
                if f == "wide":
                    py = feet - R * 0.2
            else:
                size = P.PROP_SCALE.get(name, 1.5) * R
                ref = self.chars[min(k, len(self.chars) - 1)]
                px = _num(p["x"], 0.5) * W + x0 if p.get("x") is not None else ref["wx"] + ref["R"] * (1.6 if k % 2 == 0 else -1.6)
                py = feet
            kw = {kk: vv for kk, vv in p.items() if kk in ("color", "text", "seed")}
            im, anc = P.PROPS[name](int(max(40, size)), **kw)
            if p.get("angle"):
                im, anc = _rotate(im, anc, _num(p["angle"]))
            if BLUR[f] > 0 and (big and chars):
                im = im.filter(ImageFilter.GaussianBlur(BLUR[f] * 0.8))
            item = dict(im=np.array(im), anc=anc, x=px, y=py, anim=p.get("anim"), name=name)
            if item["anim"]:
                self.dyn.append(item)
            else:
                ox, oy = int(px - anc[0]), int(py - anc[1])
                from .gfx import _safe_paste
                _safe_paste(static, im, ox, oy)
        world.alpha_composite(static)
        self.world = np.ascontiguousarray(np.array(world.convert("RGB")))
        fg = sc.get("fg") if f != "wide" or sc["kind"] == "out" else None
        self.fg = np.array(fg) if fg is not None else None
        # camara
        cam = sh.get("camera", "static")
        cx, cy = LW / 2, LH / 2
        z0 = z1 = 1.0
        c0 = c1 = (cx, cy)
        if cam == "push_in":
            z1 = 1.09
            if self.chars:
                fc = next((c for c in self.chars if c["id"] == self.focus), self.chars[0])
                c1 = (cx + (fc["wx"] - cx) * 0.3, cy - 40)
        elif cam == "pull_out":
            z0 = 1.1
        elif cam == "pan_left":
            z0 = z1 = 1.05; c0 = (cx + 70, cy); c1 = (cx - 70, cy)
        elif cam == "pan_right":
            z0 = z1 = 1.05; c0 = (cx - 70, cy); c1 = (cx + 70, cy)
        elif cam == "tilt_up":
            z0 = z1 = 1.05; c0 = (cx, cy + 80); c1 = (cx, cy - 80)
        elif cam == "tilt_down":
            z0 = z1 = 1.05; c0 = (cx, cy - 80); c1 = (cx, cy + 80)
        self.cam = (z0, z1, c0, c1)
        # personajes pre-renderizados al tamano maximo
        zmax = max(z0, z1)
        self.words = words
        self.chunks = O.chunk_words(words)

    def _M(self, z, c, par=1.0):
        LW, LH = S.LW, S.LH
        ccx = LW / 2 + (c[0] - LW / 2) * par
        ccy = LH / 2 + (c[1] - LH / 2) * par
        return np.float32([[z, 0, W / 2 - ccx * z], [0, z, H / 2 - ccy * z]]), (ccx, ccy)

    def frame(self, t):
        sh = self.sh
        u = (t - sh["start"]) / max(1e-3, sh["end"] - sh["start"])
        z0, z1, c0, c1 = self.cam
        z = z0 + (z1 - z0) * u
        c = (c0[0] + (c1[0] - c0[0]) * u, c0[1] + (c1[1] - c0[1]) * u)
        M, cc = self._M(z, c)
        out = cv2.warpAffine(self.world, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        tl = t - sh["start"]
        # objetos animados
        for d in self.dyn:
            x, y, ang = d["x"], d["y"], 0
            a = d["anim"]
            img = d["im"]
            if a == "drive_right":
                x += (u - 0.5) * 700
            elif a == "drive_left":
                x -= (u - 0.5) * 700
            elif a == "shake":
                x += math.sin(tl * 60) * 6
            elif a == "sink":
                k = min(1, u * 1.3)
                y += img.shape[0] * 0.45 * k
            elif a == "bounce":
                y -= abs(math.sin(tl * 6)) * 40
            sx = (x - cc[0]) * z + W / 2; sy = (y - cc[1]) * z + H / 2
            im2 = cv2.resize(img, (max(1, int(img.shape[1] * z)), max(1, int(img.shape[0] * z))), interpolation=cv2.INTER_AREA) if abs(z - 1) > 0.01 else img
            if a == "sink":
                cut = int(im2.shape[0] - (d["anc"][1] * z) + (img.shape[0] * 0.45 * min(1, u * 1.3)) * z)
                keep = max(1, im2.shape[0] - max(0, int((y - d["y"]) * z)))
                im2 = im2[:keep]
            np_over(out, im2, int(sx - d["anc"][0] * z), int(sy - d["anc"][1] * z))
        # personajes
        fi = int(t * FPS)
        lev = float(self.env[fi]) if fi < len(self.env) else 0.0
        for i, ch in enumerate(self.chars):
            talk = ch.get("talk") or (sh.get("bubble") and sh["bubble"].get("who") == ch["id"])
            mouth = (2 if lev > 0.09 else 1 if lev > 0.035 else 0) if talk else 0
            expr = ch.get("expr", "neutral")
            if ch.get("expr2") and u > 0.5:
                expr = ch["expr2"]
            look = 0.0
            if len(self.chars) > 1:
                look = 0.6 if ch["wx"] < S.LW / 2 else -0.6
            Rr = int(ch["R"] * z)
            im, feet = C.render(ch["spec"], expr, ch.get("pose", "down"), mouth, look, tl, Rr)
            arr = np.asarray(im)
            wx = ch["wx"]
            if ch.get("pose") == "walk":
                wx += (u - 0.5) * ch["R"] * 3 * (1 if ch.get("dir", 1) > 0 else -1)
            bob = math.sin(2 * math.pi * (tl * 0.8 + i * 0.37)) * ch["R"] * 0.03
            sx = (wx - cc[0]) * z + W / 2
            sy = (ch["wy"] - cc[1]) * z + H / 2 + bob
            np_over(out, arr, int(sx - feet[0]), int(sy - feet[1]))
            ch["_top"] = (sx, sy - feet[1] + 0.0, arr.shape[0])
        # pasto delante
        if self.fg is not None:
            Mf, _ = self._M(z * 1.0, c, 1.25)
            fgw = cv2.warpAffine(self.fg, Mf, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
            ys = np.where(fgw[:, :, 3].max(axis=1) > 0)[0]
            if len(ys):
                y0 = int(ys[0])
                np_over(out, fgw[y0:], 0, y0)
        # globo de dialogo
        b = sh.get("bubble")
        if b and b.get("text"):
            who = next((c for c in self.chars if c["id"] == b.get("who")), self.chars[0] if self.chars else None)
            bx, by = (W / 2, H * 0.3)
            if who and "_top" in who:
                bx, by = who["_top"][0], max(260, who["_top"][1] - 20)
            bim = O.bubble(b["text"])
            s = O.ease_pop(tl - 0.1, 0.22)
            if s > 0:
                arr = np.asarray(bim)
                if abs(s - 1) > 0.01:
                    arr = cv2.resize(arr, (max(1, int(arr.shape[1] * s)), max(1, int(arr.shape[0] * s))))
                bx = min(max(bx, arr.shape[1] / 2 + 30), W - arr.shape[1] / 2 - 30)
                np_over(out, arr, int(bx - arr.shape[1] / 2), int(max(40, by - arr.shape[0])))
        # grafico emergente
        p = sh.get("popup")
        if p and not getattr(self, "_pop_bad", False):
            try:
                self._popup(out, p, t - sh["pop_t"], u)
            except Exception as ex:
                self._pop_bad = True
                print("[facts] popup omitido:", p.get("type"), str(ex)[:120], flush=True)
        # subtitulo
        for a_, b_, txt in self.chunks:
            if a_ <= t < b_:
                im = np.asarray(O.caption(txt))
                k = 1 + 0.12 * max(0, 1 - (t - a_) / 0.09)
                if k > 1.001:
                    im = cv2.resize(im, (int(im.shape[1] * k), int(im.shape[0] * k)))
                np_over(out, im, int(W / 2 - im.shape[1] / 2), int(H * 0.79 - im.shape[0] / 2))
                break
        return out

    def _popup(self, out, p, tp, u):
        if tp < 0:
            return
        typ = p.get("type")
        s = O.ease_pop(tp)
        pos = (W / 2, H * 0.2)
        im = None
        if typ == "calendar":
            im = O.calendar(str(p.get("title", ""))[:12].upper(), str(p.get("value", "")))
        elif typ == "counter":
            a, b = _num(p.get("from", 0)), _num(p.get("to", 100), 100)
            k = O.ease_out(tp / 1.4)
            v = int(round(a + (b - a) * k))
            im = O.calendar(str(p.get("title", ""))[:12].upper(), f"{v:,}".replace(",", ".") + str(p.get("suffix", "")))
            s = max(s, 0.001)
        elif typ == "number":
            im = O.big_text(str(p.get("value", "")).upper(), p.get("color", "#ffd23f"), p.get("icon"))
            pos = (W / 2, H * 0.34)
        elif typ == "label":
            im = O.label(str(p.get("text") or p.get("value", "")), p.get("icon"))
            pos = (W / 2, H * 0.17)
        elif typ == "cross":
            im = O.cross(p.get("icon"), p.get("text"), min(1, tp / 0.35))
            pos = (W / 2, H * 0.3)
        elif typ == "check":
            im = O.check(str(p.get("text", "")))
            pos = (W / 2, H * 0.28)
        elif typ == "arrow":
            im = O.arrow(p.get("direction", "right"), p.get("color", "#ff8a1f"), int(min(760, max(420, _num(p.get("length", 560), 560)))), min(1, tp / 0.4), str(p.get("text", "")))
            pos = (W * min(0.9, max(0.1, _num(p.get("x", 0.5), 0.5))), H * min(0.8, max(0.1, _num(p.get("y", 0.36), 0.36))))
            s = 1.0
        elif typ == "bars":
            items = [(str(it.get("label", "")), max(0.01, _num(it.get("value", 1), 1)), it.get("icon")) for it in (p.get("items") or []) if isinstance(it, dict)][:3]
            if items:
                im = O.bars(items, min(1.0, tp / 0.8))
                pos = (W / 2, H * 0.3)
        elif typ == "cross_section":
            obj = None
            if p.get("object") in P.PROPS:
                obj = _prop_cached(p["object"])
            wave = _num(p.get("wave", 0)) * min(1, tp / 0.8)
            im = O.cross_section(p.get("top", "#d9f0fb"), p.get("bottom", "#1f6fb8"), p.get("label_top", ""), p.get("label_bottom", ""),
                                 wave, tp * 5.0, _num(p.get("crack", 0)) * min(1, max(0, tp - 0.6) / 0.5), obj)
            pos = (W / 2, H * 0.36)
        elif typ == "emoji":
            im = emoji(p.get("icon") or p.get("value") or "❗", 330)
            pos = (W / 2, H * 0.3)
        elif typ in ("exclaim", "question"):
            im = O.big_text("!" if typ == "exclaim" else "?", "#e5322d" if typ == "exclaim" else "#ffd23f", None, 200)
            fc = next((c for c in self.chars if c["id"] == self.focus and "_top" in c), None)
            pos = (fc["_top"][0] + 60, fc["_top"][1] - 60) if fc else (W / 2, H * 0.25)
        if im is None or s <= 0:
            return
        arr = np.asarray(im)
        bobk = 1 + 0.02 * math.sin(tp * 5)
        k = s * bobk
        if abs(k - 1) > 0.005:
            arr = cv2.resize(arr, (max(1, int(arr.shape[1] * k)), max(1, int(arr.shape[0] * k))), interpolation=cv2.INTER_LINEAR)
        np_over(out, arr, int(pos[0] - arr.shape[1] / 2), int(pos[1] - arr.shape[0] / 2))


_pc = {}


def _prop_cached(name):
    if name not in _pc:
        _pc[name] = P.PROPS[name](420)[0]
    return _pc[name]


def _rotate(im, anc, ang):
    w, h = im.size
    r = im.rotate(ang, expand=True, resample=Image.BICUBIC)
    return r, (r.width / 2 + (anc[0] - w / 2), r.height / 2 + (anc[1] - h / 2) * 0.9)


def _render_group(args):
    story, shots, env, words, part, idx = args
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(part)]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = 0
    for sh in shots:
        try:
            r = ShotRenderer(story, sh, env, words)
        except Exception as ex:
            print("[facts] plano simplificado:", str(ex)[:150], flush=True)
            st2 = json.loads(json.dumps(story))
            st2["lines"][sh["line"]]["props"] = []
            r = ShotRenderer(st2, dict(sh, popup=None), env, words)
        f0, f1 = int(round(sh["start"] * FPS)), int(round(sh["end"] * FPS))
        for fi in range(f0, f1):
            pr.stdin.write(r.frame(fi / FPS).tobytes())
            n += 1
    pr.stdin.close(); pr.wait()
    return idx, n


def render_video(story, shots, env, words, total, mix_wav, out_mp4, work, workers=None):
    work = Path(work)
    workers = workers or max(1, min(8, os.cpu_count() or 2))
    # grupos contiguos con carga parecida
    tot = sum(s["end"] - s["start"] for s in shots)
    groups, cur, acc = [], [], 0.0
    for s in shots:
        cur.append(s); acc += s["end"] - s["start"]
        if acc >= tot / workers and len(groups) < workers - 1:
            groups.append(cur); cur, acc = [], 0.0
    if cur:
        groups.append(cur)
    parts = [work / f"part{i:02d}.mp4" for i in range(len(groups))]
    args = [(story, g, env, words, parts[i], i) for i, g in enumerate(groups)]
    t0 = time.time()
    if workers > 1:
        import multiprocessing as mp
        with mp.get_context("fork").Pool(len(groups)) as pool:
            res = pool.map(_render_group, args)
    else:
        res = [_render_group(a) for a in args]
    print(f"[facts] frames={sum(n for _, n in res)} en {time.time() - t0:.1f}s con {len(groups)} procesos", flush=True)
    lst = work / "parts.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(mix_wav),
                    "-c:v", "copy", "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-ar", "44100", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out_mp4)], check=True, cwd=work)
    return out_mp4
