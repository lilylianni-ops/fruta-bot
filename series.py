"""Series del bot - versión restaurada."""
import hashlib, random, datetime as dt
from store import DATA, jload, jsave, cfg

HISTORY = DATA / "history.json"

SERIES = {
    "frutas": dict(
        label="Frutas Novelas", kind="frutas", voice="es-DO-RamonaNeural", voice_rate="+8%",
        language="español dominicano", clips=16,
        cta_text="▶ Suscríbete",
        hashtags="#Shorts #Frutas",
        tags=["frutas", "novela"],
        footer="Capítulo de Frutas Novelas.",
        title_rule="personaje + acción",
    ),
    "datos_raros": dict(
        renderer="cutout", label="Datos Raros", kind="hechos", voice="es-MX-JorgeNeural", voice_rate="+12%",
        language="español latino", clips=18, cta_text="", hashtags="#shorts #curiosidades",
        tags=["datos raros"], footer="Dato real.", title_rule="dato",
        style_short="bright cartoon", style_long="bright cartoon world",
        char_es="personaje simple", char_en="simple character",
        accessories=["hat"], palettes=[("sunny", "yellow")], worlds=[("city", "ciudad", "city")],
        music=["pizz"], particles="dust", ep_extra="", desc_intro="Dato:",
    ),
}
ORDER = ["frutas", "datos_raros"]
REF_TITLES = []

def enabled_ids():
    return list(ORDER)

def get(sid):
    s = dict(SERIES.get(sid, SERIES["frutas"])); s["id"] = sid
    return s

def load():
    h = jload(HISTORY, {"used": []})
    h.setdefault("used", []); h.setdefault("plans", {}); h.setdefault("topics", {})
    return h

def save(h):
    jsave(HISTORY, h)

def _today():
    return dt.date.today().isoformat()

def day_plan(day=None, hist=None, ids=None):
    day = day or _today()
    h = hist if hist is not None else load()
    ids = list(ids or enabled_ids())
    plan = h["plans"].get(day)
    if plan:
        return plan
    order = ids[:]
    random.Random("series|" + day).shuffle(order)
    h["plans"][day] = order
    return order

def used_today(day=None, hist=None):
    day = day or _today()
    h = hist if hist is not None else load()
    return {u.get("series", "frutas") for u in h["used"] if u.get("day") == day}

def next_series(day=None, hist=None):
    day = day or _today()
    h = hist if hist is not None else load()
    done = used_today(day, h)
    plan = day_plan(day, h)
    for s in plan:
        if s not in done:
            return s
    return None

def record(ctx, title, hook, n, hist=None):
    h = hist if hist is not None else load()
    h["used"].append({"series": ctx.get("series", "frutas"), "day": _today(), "title": title, "n": n})
    save(h)

def pick_context(sid, hist):
    return {"series": sid, "seed": 1, "music": "marimba"}

def tags(e):
    return get(e.get("series", "frutas")).get("tags", [])
