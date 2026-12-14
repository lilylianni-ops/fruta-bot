"""Ayudas visuales/sonoras para los Shorts: subtitulos ASS palabra por palabra,
gancho, CTA, barra de progreso, emojis en PNG y efecto de sonido 'whoosh'.
Todo con ffmpeg/Pillow, sin dependencias nuevas ni servicios externos."""
import re, subprocess
from pathlib import Path

W, H = 1080, 1920
YELLOW, MINT, ORANGE, PINK = "&H0000D4FF", "&H007FFF00", "&H0040A0FF", "&H00C080FF"
HILITE = [YELLOW, MINT, ORANGE, PINK]
FONT = "DejaVu Sans"
FONTS_DIR = "/usr/share/fonts/truetype/dejavu"

EMOJI_FONTS = ["/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
               "/usr/share/fonts/noto/NotoColorEmoji.ttf",
               "/usr/share/fonts/truetype/noto-color-emoji/NotoColorEmoji.ttf"]
# palabra clave -> emoji (respaldo cuando el guion no trae emojis)
EMOJI_KEYS = [("secreto", "🤫"), ("chisme", "🗣️"), ("traici", "😱"), ("celos", "😡"), ("amor", "😍"),
              ("beso", "😘"), ("mentir", "🤥"), ("miente", "🤥"), ("pelea", "🥊"), ("grit", "📢"),
              ("llor", "😭"), ("risa", "😂"), ("colmado", "🏪"), ("nevera", "🧊"), ("dinero", "💰"),
              ("fuego", "🔥"), ("sorpresa", "😲"), ("verdad", "👀"), ("boda", "💍")]
EMOJI_DEFAULT = ["😱", "🔥", "😂", "🍉", "👀", "🤫", "😡", "💥"]


def _ts(t):
    t = max(t, 0)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02}:{t % 60:05.2f}"


def _nk(s):
    import unicodedata
    return "".join(ch for ch in unicodedata.normalize("NFD", re.sub(r"[^\w]", "", s or "")) if unicodedata.category(ch) != "Mn").lower()


def _is_kw(word, kws):
    w = _nk(word)
    return bool(w) and any(w == k or (len(k) >= 4 and (w.startswith(k[:5]) or k.startswith(w[:5])) and len(w) >= 4) for k in kws)


def _clean(s):
    return re.sub(r"[{}\\]", "", s).replace("\n", " ").strip()


def _chunks(words, max_words=3, max_chars=19):
    """Agrupa palabras en bloques cortos (corta en signos de puntuacion)."""
    out, cur = [], []
    for w in words:
        cur.append(w)
        chars = sum(len(x[0]) for x in cur) + len(cur)
        if len(cur) >= max_words or chars >= max_chars or re.search(r"[.,;:!?¿¡…]$", w[0]):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def build_ass(words, total, hook="", hook_secs=2.2, cta="", cta_secs=2.8, progress=True, cap_y=1250, keywords=(), callouts=(), plain=False):
    """words: [(texto, inicio_s, fin_s)] en tiempo absoluto del video."""
    head = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: %d\nPlayResY: %d\nWrapStyle: 0\nScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,"
        "Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
        f"Style: Cap,{FONT},92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,1,0,1,9,3,5,60,60,60,1\n"
        f"Style: Hook,{FONT},104,{YELLOW},{YELLOW},&H00000000,&H96000000,-1,0,0,0,100,100,1,0,1,10,4,8,70,70,60,1\n"
        f"Style: Cta,{FONT},74,&H00FFFFFF,&H00FFFFFF,&H002A2AE0,&H002A2AE0,-1,0,0,0,100,100,1,0,3,22,0,5,60,60,60,1\n"
        f"Style: Call,{FONT},118,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,2,0,1,12,4,8,40,40,60,1\n"
        f"Style: Bar,{FONT},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n\n"
        "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n"
    ) % (W, H)
    ev = []
    # barra de progreso (se llena de izquierda a derecha durante todo el video)
    if progress and total > 0:
        ms = int(total * 1000)
        ev.append(f"Dialogue: 0,{_ts(0)},{_ts(total)},Bar,,0,0,0,,{{\\an7\\pos(0,1896)\\p1\\1c{YELLOW}&\\fscx0\\t(0,{ms},\\fscx100)}}m 0 0 l {W} 0 {W} 18 0 18{{\\p0}}")
    # gancho
    if hook:
        ev.append(f"Dialogue: 2,{_ts(0)},{_ts(hook_secs)},Hook,,0,0,0,,{{\\an8\\pos({W // 2},300)\\fad(0,220)"
                  f"\\fscx82\\fscy82\\t(0,160,\\fscx110\\fscy110)\\t(160,320,\\fscx100\\fscy100)}}{_clean(hook).upper()}")
    # subtitulos palabra por palabra
    chunks = _chunks(words)
    kws = [_nk(k) for k in keywords if k]
    for ci, ch in enumerate(chunks):
        color = "&HFFFFFF" if plain else HILITE[ci % len(HILITE)]
        nxt = chunks[ci + 1][0][1] if ci + 1 < len(chunks) else total
        for k, w in enumerate(ch):
            start = w[1]
            end = ch[k + 1][1] if k + 1 < len(ch) else min(w[2] + 0.12, nxt)
            if end <= start:
                end = start + 0.12
            parts = []
            for j, x in enumerate(ch):
                t = _clean(x[0]).upper()
                if j == k and _is_kw(x[0], kws):  # palabra del objeto/accion: color distinto y salto mas grande
                    parts.append(f"{{\\c{'&H00E6FF&' if plain else '&HFFFF00&'}\\fscx135\\fscy135\\t(0,100,\\fscx158\\fscy158)\\t(100,260,\\fscx130\\fscy130)}}{t}{{\\r}}")
                elif j == k:
                    parts.append(f"{{\\c{color}&\\fscx120\\fscy120\\t(0,90,\\fscx132\\fscy132)\\t(90,200,\\fscx115\\fscy115)}}{t}{{\\r}}")
                else:
                    parts.append(t)
            ev.append(f"Dialogue: 1,{_ts(start)},{_ts(end)},Cap,,0,0,0,,{{\\an5\\pos({W // 2},{cap_y})}}{' '.join(parts)}")
    # etiquetas grandes del dato clave (estilo "15 CM", "¿PARA QUÉ?"): entran con rebote en el tercio superior
    for (a, b, txt) in callouts:
        a = max(a, hook_secs + 0.05 if a < hook_secs else a)
        if b - a < 0.6 or not txt.strip():
            continue
        col = "&H0000E6FF&" if any(ch.isdigit() for ch in txt) else "&H00FFFFFF&"
        ev.append(f"Dialogue: 2,{_ts(a)},{_ts(b)},Call,,0,0,0,,{{\\an8\\pos({W // 2},330)\\c{col}\\fscx55\\fscy55"
                  f"\\t(0,170,\\fscx118\\fscy118)\\t(170,300,\\fscx100\\fscy100)\\fad(0,140)}}{_clean(txt).upper()}")
    # CTA final
    if cta and total > cta_secs:
        s = total - cta_secs
        ev.append(f"Dialogue: 3,{_ts(s)},{_ts(total)},Cta,,0,0,0,,{{\\an5\\pos({W // 2},1470)\\fad(150,0)"
                  f"\\fscx70\\fscy70\\t(0,200,\\fscx112\\fscy112)\\t(200,360,\\fscx100\\fscy100)}}{_clean(cta).upper()}")
    return head + "\n".join(ev) + "\n"


def pick_emoji(text, i, given=None):
    if given:
        return given
    low = (text or "").lower()
    for k, e in EMOJI_KEYS:
        if k in low:
            return e
    return EMOJI_DEFAULT[i % len(EMOJI_DEFAULT)]


def emoji_png(emoji, out, size=230):
    """Renderiza un emoji a color en PNG transparente. None si no hay fuente/Pillow."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return None
    for fp in EMOJI_FONTS:
        if Path(fp).exists():
            try:
                f = ImageFont.truetype(fp, 109)
                img = Image.new("RGBA", (136, 128), (0, 0, 0, 0))
                ImageDraw.Draw(img).text((0, 0), emoji, font=f, embedded_color=True)
                bbox = img.getbbox()
                if not bbox:
                    return None
                img = img.crop(bbox).resize((size, int(size * (bbox[3] - bbox[1]) / (bbox[2] - bbox[0]))), Image.LANCZOS)
                img.save(out)
                return Path(out)
            except Exception as ex:
                print("emoji fallo:", str(ex)[:120], flush=True)
                return None
    return None


def make_whoosh(out):
    """Efecto 'whoosh' sintetico (ruido rosa filtrado), sin licencias."""
    r = subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anoisesrc=d=0.5:c=pink:a=0.6",
                        "-af", "highpass=f=500,lowpass=f=7000,afade=t=in:d=0.22,afade=t=out:st=0.22:d=0.28,volume=1.6",
                        str(out)], capture_output=True)
    return Path(out) if r.returncode == 0 else None


def make_impact(out):
    """Golpe de impacto sintetico: 'thump' grave + chasquido de ruido (sin licencias)."""
    r = subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=52:duration=0.45",
                        "-f", "lavfi", "-i", "anoisesrc=d=0.3:c=white:a=0.9",
                        "-filter_complex",
                        "[0]afade=t=in:d=0.005,afade=t=out:st=0.04:d=0.4,volume=3.2[a];"
                        "[1]highpass=f=1200,lowpass=f=9000,afade=t=out:st=0.02:d=0.28,volume=0.9[b];"
                        "[a][b]amix=inputs=2:normalize=0,alimiter=limit=0.95", str(out)], capture_output=True)
    return Path(out) if r.returncode == 0 else None
