"""Guion con Gemini (la misma clave y modelo gratis que usa el bot) en formato JSON de escenas. Si falla, usa una historia de reserva."""
import os, json, re, random
from pathlib import Path
from . import scenes as S, characters as C, props as P

HERE = Path(__file__).resolve().parent
POPUPS = ["calendar", "counter", "number", "label", "cross", "check", "arrow", "bars", "cross_section", "emoji", "exclaim", "question"]
CAMERAS = ["static", "push_in", "pull_out", "pan_left", "pan_right", "tilt_up", "tilt_down"]
ANIMS = ["drive_left", "drive_right", "shake", "sink", "bounce"]

SYSTEM = """Eres el guionista de un canal de YouTube Shorts en español (público de República Dominicana y Latinoamérica) que copia el formato de 'Weird Little Facts':
una persona hace algo que parece TONTO o imposible, a propósito; un rival o jefe arrogante se burla; pasa el tiempo y el rival parece ganar; la física/ciencia
hace que el rival falle de forma espectacular; al final se explica la ciencia REAL con palabras simples; la última frase es corta y cierra el bucle con el gancho.
Sin intro, sin despedida, sin pedir suscripción. Los hechos científicos deben ser 100 % reales y verificables."""

PROMPT = """Escribe UNA historia nueva (tema distinto de: {avoid}).
Reglas:
- OBLIGATORIO: entre 15 y 18 elementos en "lines", cada uno de 8 a 16 palabras; total 180-230 palabras (50-60 s). Español neutro con chispa.
- Usa SOLO fenómenos famosos y bien documentados (dilatación térmica, efecto suelo, resonancia, presión, inercia, etc.); no inventes causas ni cifras.
- Historia concreta con 2 personajes con nombre (protagonista y rival arrogante), escenas visuales claras, y un dato de física/ciencia REAL y famoso, explicado bien.
- Línea 1 = gancho tipo "Este X hizo Y... a propósito." Última línea = remate corto que repite el gancho.
- Las últimas 4-5 líneas explican la ciencia real (usa popups cross_section, arrow, bars, number).
- Una línea con globo de diálogo del rival burlándose (campo bubble, texto distinto a la narración, max 9 palabras).
- Escenarios permitidos: {settings}
- Objetos permitidos: {props}  (objeto = string o {{"name":..,"color":"#hex","text":"..","x":0..1,"anim":uno de {anims},"angle":grados}})
- Expresiones: {exprs}. Poses: {poses}.
- Pelos: {hairs}. Sombreros: {hats}. Ropa: {outfits}. skin: light|tan|brown|dark.
- popup.type: {popups}. Campos: calendar(title,value) counter(title,from,to) number(value,icon emoji,color) label(text,icon) cross(icon o text) check(text) arrow(direction,text,color) bars(items:[{{label,value,icon}}]) cross_section(object,top,bottom,label_top,label_bottom,wave 0-1.2,crack 0-1) emoji(icon) exclaim question. Opcional "at": palabra de la línea donde aparece.
- camera: {cameras} (la mayoría static). shot: wide|medium|close. sfx opcional: lista de {{"name": pop|boing|whoosh|clonk|crack|splash|ding|impact|wind|horn|engine|laugh, "at": palabra}}.
- Título: máx 60 caracteres, 1-2 palabras en MAYÚSCULAS y 1-2 emojis al final, estilo "Hizo su puente 15 CM más CORTO… a propósito🌉".
Ejemplo de estilo y formato (fragmento de otra historia, NO la copies): {example}
Devuelve SOLO JSON:
{{"title":"","description":"2 frases + 4 hashtags","tags":["..."],"cast":{{"id":{{"hair":"","hair_color":"#hex","hat":"","hat_color":"#hex","outfit":"","color":"#hex","pants":"#hex","skin":"","beard":false,"glasses":false}}}},
"lines":[{{"text":"","setting":"","shot":"medium","camera":"static","characters":[{{"id":"","expr":"","pose":"","talk":false}}],"props":[],"popup":null,"bubble":null,"sfx":[]}}]}}"""


MODELS = ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash"]


def _gen(prompt, system):
    """Gemini gratis (misma GEMINI_API_KEY del bot). Prueba modelos flash fuertes y si no, el cliente del bot."""
    try:
        from google import genai
        from google.genai import types
        from store import cfg
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        conf = types.GenerateContentConfig(system_instruction=system, max_output_tokens=12000, response_mime_type="application/json", temperature=1.0)
        for m in (cfg().get("facts_engine") or {}).get("models") or MODELS:
            try:
                r = client.models.generate_content(model=m, contents=prompt, config=conf)
                if r.text:
                    print("[facts] guion con", m, flush=True)
                    return r.text
            except Exception as e:
                print("[facts] modelo", m, "no disponible:", str(e)[:90], flush=True)
    except Exception as e:
        print("[facts] cliente Gemini:", str(e)[:120], flush=True)
    import story as _st
    return _st._gen(prompt, system=system, as_json=True)


def _example():
    try:
        d = json.loads((HERE / "stories" / "hielo_lento.json").read_text())
        keep = [d["lines"][i] for i in (0, 2, 6, 11, 15)]
        return json.dumps({"title": d["title"], "cast": d["cast"], "lines": keep}, ensure_ascii=False)
    except Exception:
        return ""


def _split_long(lines, maxw=17):
    out = []
    for ln in lines:
        words = ln["text"].split()
        if len(words) <= maxw:
            out.append(ln); continue
        parts, cur = [], []
        for w in words:
            cur.append(w)
            if len(cur) >= 6 and (w[-1:] in ",.;:…" ) and len(words) - sum(len(p) for p in parts) - len(cur) >= 4:
                parts.append(cur); cur = []
        if cur:
            parts.append(cur)
        for k, pw in enumerate(parts):
            x = dict(ln); x["text"] = " ".join(pw)
            if k > 0:
                x["popup"] = None; x["bubble"] = None; x["sfx"] = []
                x["shot"] = {"medium": "close", "close": "medium", "wide": "medium"}.get(ln.get("shot", "medium"), "medium") if x.get("characters") else ln.get("shot", "medium")
            out.append(x)
    return out


def _json(t):
    t = t.strip()
    m = re.search(r"\{.*\}", t, re.S)
    return json.loads(m.group(0) if m else t)


def validate(d):
    if not isinstance(d, dict):
        raise ValueError("no es objeto")
    if "lines" not in d:
        for v in d.values():
            if isinstance(v, dict) and "lines" in v:
                d = v; break
    lines = _split_long([l for l in (d.get("lines") or []) if isinstance(l, dict)])
    if not (10 <= len(lines) <= 26):
        raise ValueError(f"lineas={len(lines)}")
    cast = d.get("cast") or {}
    if isinstance(cast, list):
        cast = {c.get("id", f"p{i}"): c for i, c in enumerate(cast)}
    d["cast"] = cast
    words = 0
    for ln in lines:
        ln["text"] = str(ln.get("text", "")).strip()
        words += len(ln["text"].split())
        if ln.get("setting") not in S.SETTINGS:
            ln["setting"] = lines[0].get("setting") if lines[0].get("setting") in S.SETTINGS else "field"
        if ln.get("shot") not in ("wide", "medium", "close"):
            ln["shot"] = "medium"
        if ln.get("camera") not in CAMERAS:
            ln["camera"] = "static"
        chars = []
        for c in ln.get("characters") or []:
            if isinstance(c, str):
                c = {"id": c}
            if c.get("id") in cast:
                if c.get("expr") not in C.EXPRESSIONS:
                    c["expr"] = "neutral"
                if c.get("pose") not in C.POSES:
                    c["pose"] = "down"
                chars.append(c)
        ln["characters"] = chars[:3]
        pr = []
        for p in ln.get("props") or []:
            name = p if isinstance(p, str) else (p or {}).get("name")
            if name in P.PROPS:
                if isinstance(p, dict) and p.get("anim") not in ANIMS:
                    p.pop("anim", None)
                pr.append(p)
        ln["props"] = pr[:3]
        pp = ln.get("popup")
        if not isinstance(pp, dict) or pp.get("type") not in POPUPS:
            ln["popup"] = None
        b = ln.get("bubble")
        if isinstance(b, str):
            ln["bubble"] = {"who": chars[0]["id"] if chars else None, "text": b}
        elif not isinstance(b, dict) or not b.get("text"):
            ln["bubble"] = None
        if ln["bubble"] and not any(c["id"] == ln["bubble"].get("who") for c in chars):
            if chars:
                ln["bubble"]["who"] = chars[0]["id"]
            else:
                ln["bubble"] = None
    if not (140 <= words <= 300):
        raise ValueError(f"palabras={words}")
    d["lines"] = [l for l in lines if l["text"]]
    d.setdefault("title", d["lines"][0]["text"][:60])
    d.setdefault("description", "")
    d.setdefault("tags", ["datos curiosos", "ciencia", "shorts"])
    d["seed"] = int(d.get("seed") or random.randint(1, 9999))
    return d


REF_TOPICS = ["puente más corto / juntas de dilatación", "pasto alto en el aeropuerto", "paracaídas con agujero", "60 horas en un barco hundido",
              "camión lento sobre el hielo"]


def write_story(avoid=()):
    avoid = list(avoid)[-40:] + REF_TOPICS
    p = PROMPT.format(avoid="; ".join(avoid) or "ninguno", settings=", ".join(S.SETTINGS), props=", ".join(sorted(P.PROPS)), anims=ANIMS,
                      exprs=", ".join(C.EXPRESSIONS), poses=", ".join(C.POSES), hairs=", ".join(C.HAIRS), hats=", ".join(C.HATS),
                      outfits=", ".join(C.OUTFITS), popups=", ".join(POPUPS), cameras=", ".join(CAMERAS), example=_example())
    last = None
    for attempt in range(3):
        try:
            return validate(_json(_gen(p, SYSTEM)))
        except Exception as e:
            last = e
            print("[facts] guion invalido, reintento:", e, flush=True)
    raise last


def fallback_story(avoid=()):
    files = sorted((HERE / "stories").glob("*.json"))
    for f in files:
        d = json.loads(f.read_text())
        if d["title"] not in avoid:
            return validate(d)
    raise RuntimeError("sin historias de reserva sin usar")
