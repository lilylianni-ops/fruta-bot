"""Sistema de SERIES NIVEL DIOS: el bot rota múltiples series distintas y cada día sube UNA de cada una (nunca dos de la misma serie el mismo día).
- Orden del día: se baraja de forma determinista por fecha (no es igual al de ayer) y se guarda en data/history.json.
- Dedupe dentro de cada serie: temas (catálogo topics.py), mundo, paleta y música no se repiten hasta agotar el catálogo.
- Cada serie define su propio estilo de imagen, paleta, personajes, voz (edge-tts), plantilla de título/descripción/hashtags.
Todo gratis y local; sin tocar secretos. MODO DIOS: acción, aventura, chismes, novelas, películas, noticias y tendencias al máximo."""
import hashlib, random, datetime as dt
from store import DATA, jload, jsave, cfg
import topics as _topics

HISTORY = DATA / "history.json"

# ids de musica sintetizada (music.py)
_M_HAPPY = ["marimba", "chip", "pizz", "funk", "disco"]

SERIES = {
    "frutas": dict(
        label="Frutas Novelas", kind="frutas", voice="es-DO-RamonaNeural", voice_rate="+8%",
        language="español dominicano, informal, dramático y viral", clips=16,
        cta_text="▶ Suscríbete · la novela continúa",
        hashtags="#Shorts #FrutasNovelas #NovelaDeFrutas #NivelDios",
        tags=["novela de frutas", "frutas novelas", "colmado", "humor dominicano", "animación", "comedia", "republica dominicana", "nivel dios"],
        footer="🍉 Capítulo {n} de Frutas Novelas: aventuras de frutas hiperrealistas en un mundo abierto. Suscríbete y activa la campanita 🔔.",
        title_rule="personaje + aventura o reto con un número o palabra en MAYÚSCULAS; 1 emoji al final",
    ),
    "datos_raros": dict(
        renderer="cutout", cap_y=1560, caption_plain=True,
        label="Datos Raros", kind="hechos", voice="es-MX-JorgeNeural", voice_rate="+12%",
        language="español latino neutro, claro, cercano y con humor viral", clips=18,
        cta_text="", hashtags="#shorts #curiosidades #datosraros #ciencia #viral",
        tags=["datos raros", "curiosidades", "datos curiosos", "ciencia", "ingeniería", "historia", "sabías que", "aprende", "viral"],
        footer="Una historia inventada con un dato real al final. ¿Cuál quieres ver ahora? 👇",
        title_rule="personaje + hizo algo raro con un NÚMERO o palabra en MAYÚSCULAS + … + 'a propósito' o giro; 1 emoji al final",
        style_short="bright saturated 3d render of a simple flat cartoon world, clean shapes, sunny colorful scene",
        style_long="bright saturated 3D-rendered world with simple flat cartoon characters, clean rounded shapes, sunny colorful lighting, kid friendly, vertical 9:16",
        char_es="personaje tierno y simple: cabeza grande redonda, ojos de punto, sonrisa pequeña, cuerpo en forma de huevo, piernas de palito",
        char_en="a cute simple cartoon character with a big round head, dot eyes, tiny smile, egg-shaped body, thin stick legs and tiny arms",
        accessories=["a yellow hard hat", "a red bow tie", "round glasses", "a blue cap", "a green scarf", "a white lab coat", "an orange vest", "a purple beret"],
        palettes=[("sunny", "bright saturated palette of sunny yellow and sky blue"), ("orange", "bright saturated palette of orange and teal"),
                  ("mint", "bright saturated palette of mint green and coral"), ("rose", "bright saturated palette of hot pink and cyan"),
                  ("lime", "bright saturated palette of lime green and royal blue"), ("sand", "bright saturated palette of canyon red, sand and blue sky")],
        worlds=[("canyon", "cañón del desierto", "sunny desert canyon with orange rock walls and a blue sky"),
                ("city", "ciudad de juguete", "bright toy-like city street with colorful buildings"),
                ("harbor", "puerto", "sunny harbor with boats, cranes and blue water"),
                ("lab", "laboratorio", "colorful science laboratory with big gadgets"),
                ("farm", "granja", "bright green farm with a red barn and windmill"),
                ("mountain", "montaña", "snowy mountain pass with a road and pine trees"),
                ("museum", "museo", "bright museum hall with old objects and statues"),
                ("beach", "costa", "sunny coast with cliffs, a lighthouse and turquoise sea")],
        music=["pizz", "pizz", "funk", "marimba"], particles="dust",
        ep_extra="Personajes siempre simples y tiernos (cabeza grande, ojos de punto, cuerpo de huevo, piernas de palito) con un accesorio distinto en cada historia; invéntales nombres originales.",
        desc_intro="Historia inventada con un dato real:",
    ),
    "animales_curiosos": dict(
        renderer="cutout", cap_y=1560, caption_plain=True,
        label="Animales Curiosos", kind="hechos", voice="es-US-PalomaNeural", voice_rate="+8%",
        language="español latino neutro, tierno y divertido, para toda la familia", clips=18,
        cta_text="", hashtags="#shorts #animales #curiosidades #naturaleza #viral",
        tags=["animales curiosos", "animales", "naturaleza", "datos de animales", "curiosidades", "fauna", "sabías que"],
        footer="Una historia animada con un dato real sobre un animal. 🐾 ¡Suscríbete para más!",
        title_rule="animal + hizo algo sorprendente con un NÚMERO o palabra en MAYÚSCULAS + …; 1 emoji de animal al final",
        style_short="cute 3d cartoon animal diorama, soft toy-like shapes, bright natural saturated colors, sunny light",
        style_long="cute 3D cartoon animal characters with big dot eyes and simple rounded bodies, soft toy-like materials, bright saturated natural colors, sunny light, kid friendly, vertical 9:16",
        char_es="animal protagonista tierno estilo dibujos, ojos grandes de punto, cuerpo redondeado simple; el animal real del dato",
        char_en="a cute cartoon animal with big dot eyes and a simple rounded body",
        accessories=["a tiny backpack", "a little scarf", "a small hat", "a tiny cape", "a flower on its head"],
        palettes=[("meadow", "bright saturated palette of grass green and sky blue"), ("sunset", "bright saturated palette of orange and pink sunset"),
                  ("reef", "bright saturated palette of turquoise and coral"), ("snow", "bright saturated palette of icy blue and white with red accents"),
                  ("savanna", "bright saturated palette of golden yellow and warm orange"), ("jungle", "bright saturated palette of emerald green and sun yellow")],
        worlds=[("savanna", "sabana", "bright African savanna with acacia trees and golden grass"),
                ("reef", "arrecife", "colorful coral reef with clear turquoise water"),
                ("jungle", "selva", "lush bright jungle with big leaves and flowers"),
                ("arctic", "polo", "bright arctic ice field with blue sky and snow"),
                ("forest", "bosque", "sunny forest with tall trees and a stream"),
                ("pond", "laguna", "bright pond with lily pads and reeds"),
                ("farmyard", "granja", "sunny farmyard with a wooden fence and hay"),
                ("mountain", "montaña", "bright green mountain meadow with flowers")],
        music=["pizz", "pizz", "marimba", "funk"], particles="dust",
        ep_extra="El protagonista es el animal real del dato (en estilo tierno de dibujos); puede haber un segundo animal como rival o amigo.",
        desc_intro="Dato real sobre este animal:",
    ),
    "inventos_locos": dict(
        renderer="cutout", cap_y=1560, caption_plain=True,
        label="Inventos Locos", kind="hechos", voice="es-ES-AlvaroNeural", voice_rate="+12%",
        language="español neutro, enérgico y divertido, para toda la familia", clips=18,
        cta_text="", hashtags="#shorts #inventos #curiosidades #historia #viral",
        tags=["inventos", "inventos locos", "historia de los inventos", "curiosidades", "ciencia", "sabías que", "aprende"],
        footer="Una historia inventada sobre un invento con datos reales. 💡 ¡Suscríbete!",
        title_rule="inventor + intentó algo absurdo con un NÚMERO o palabra en MAYÚSCULAS + …; 1 emoji al final",
        style_short="retro workshop cartoon, bright saturated colors, clean shapes with soft 3d shading, brass gadgets and gears",
        style_long="bright saturated cartoon inventor's workshop with gears, gadgets and blueprints, simple cute characters, clean shapes with soft 3D shading, kid friendly, vertical 9:16",
        char_es="inventor tierno y simple: cabeza grande, ojos de punto, gafas de aviador, cuerpo de huevo, piernas de palito",
        char_en="a cute simple cartoon inventor with a big round head, dot eyes, goggles on its forehead, egg-shaped body, thin stick legs",
        accessories=["brass goggles", "a leather apron", "a tall top hat", "a tool belt", "a lab coat"],
        palettes=[("brass", "bright saturated palette of brass yellow and teal"), ("sky", "bright saturated palette of sky blue and orange"),
                  ("retro", "bright saturated retro palette of mustard, red and cream"), ("mint", "bright saturated palette of mint and magenta"),
                  ("blue", "bright saturated palette of electric blue and sunny yellow")],
        worlds=[("workshop", "taller", "colorful inventor's workshop with gears, shelves and blueprints"),
                ("fair", "feria de inventos", "bright science fair with banners and gadgets"),
                ("airfield", "campo de vuelo", "sunny grass airfield with a small old airplane"),
                ("kitchen", "cocina antigua", "bright old-fashioned kitchen with pots and gadgets"),
                ("street", "calle antigua", "sunny old town street with lamp posts"),
                ("lab", "laboratorio", "bright laboratory with glass tubes and sparks of color")],
        music=["pizz", "pizz", "chip", "funk"], particles="dust",
        ep_extra="El protagonista es un inventor simple y tierno; el invento falla de forma graciosa (nunca peligrosa) hasta funcionar. El dato real es la historia verdadera del invento.",
        desc_intro="La historia real del invento:",
    ),
    "espacio_curioso": dict(
        renderer="cutout", cap_y=1560, caption_plain=True,
        label="Espacio Curioso", kind="hechos", voice="es-AR-TomasNeural", voice_rate="+6%",
        language="español latino neutro, asombrado y divertido, para toda la familia", clips=18,
        cta_text="", hashtags="#shorts #espacio #astronomia #curiosidades #viral",
        tags=["espacio", "astronomía", "planetas", "universo", "curiosidades del espacio", "sabías que", "ciencia"],
        footer="Una historia cósmica con un dato real. 🚀 ¡Suscríbete para viajar más lejos!",
        title_rule="astronauta o planeta + hizo algo increíble con un NÚMERO o palabra en MAYÚSCULAS + …; 1 emoji al final",
        style_short="colorful cartoon space scene, bright saturated colors, cute planets and stars, clean shapes with soft 3d shading",
        style_long="bright saturated cartoon space scene with cute planets, stars and a small spaceship, simple cute characters, clean shapes with soft 3D shading, kid friendly, vertical 9:16",
        char_es="astronauta tierno y simple: casco redondo de cristal, ojos de punto, traje blanco en forma de huevo, piernas de palito",
        char_en="a cute simple cartoon astronaut with a big round glass helmet, dot eyes, white egg-shaped suit, thin stick legs",
        accessories=["an orange stripe on the suit", "a small flag patch", "a yellow backpack", "a tiny antenna on the helmet"],
        palettes=[("nebula", "bright saturated palette of magenta, purple and cyan"), ("sun", "bright saturated palette of orange, yellow and deep blue"),
                  ("teal", "bright saturated palette of teal and pink"), ("blue", "bright saturated palette of royal blue and golden stars"),
                  ("rose", "bright saturated palette of rose and mint")],
        worlds=[("moon", "superficie lunar", "colorful cartoon moon surface with craters and Earth in the sky"),
                ("station", "estación espacial", "bright cartoon space station interior with big windows"),
                ("mars", "Marte", "cartoon red Mars landscape with a small rover"),
                ("saturn", "anillos de Saturno", "cartoon view near Saturn's colorful rings"),
                ("orbit", "órbita terrestre", "cartoon orbit view with the blue Earth below"),
                ("comet", "cometa", "cartoon comet with a glowing tail across a starry sky")],
        music=["pizz", "pizz", "chip", "flute"], particles="dust",
        ep_extra="El protagonista es un astronauta simple y tierno (o un planeta con carita); el dato real es el hecho astronómico.",
        desc_intro="Dato real del espacio:",
    ),
    "accion_extrema": dict(
        label="Acción Extrema", kind="frutas", voice="es-MX-JorgeNeural", voice_rate="+15%",
        language="español latino enérgico, dramático y viral", clips=16,
        cta_text="▶ Sigue para más acción · no te lo pierdas",
        hashtags="#Shorts #AccionExtrema #Viral #NivelDios",
        tags=["acción", "aventura", "viral", "drama", "persecución", "impacto", "animación", "latino"],
        footer="🔥 Acción extrema con personajes de IA. Suscríbete para más episodios épicos.",
        title_rule="personaje + acción extrema con NÚMERO o palabra en MAYÚSCULAS; 1 emoji de fuego o impacto",
    ),
    "aventura_epica": dict(
        label="Aventura Épica", kind="frutas", voice="es-AR-TomasNeural", voice_rate="+10%",
        language="español latino épico, asombrado y viral", clips=16,
        cta_text="▶ La aventura continúa · suscríbete",
        hashtags="#Shorts #AventuraEpica #Epico #NivelDios",
        tags=["aventura", "épico", "viaje", "tesoro", "exploración", "viral", "animación"],
        footer="🚀 Aventuras épicas con personajes hiperrealistas. ¡Suscríbete!",
        title_rule="personaje + aventura épica con NÚMERO o palabra en MAYÚSCULAS; 1 emoji",
    ),
    "chismes_novelas": dict(
        label="Chismes y Novelas", kind="frutas", voice="es-DO-RamonaNeural", voice_rate="+12%",
        language="español dominicano, chismoso, dramático y viral", clips=16,
        cta_text="▶ Comenta si quieres el siguiente chisme",
        hashtags="#Shorts #Chismes #Novelas #Drama #Viral",
        tags=["chisme", "novela", "drama", "traición", "secreto", "viral", "latino"],
        footer="💬 Chismes y novelas con frutas y personajes de IA. ¡Dale like y comenta!",
        title_rule="chisme o secreto con NÚMERO o palabra en MAYÚSCULAS; 1 emoji",
    ),
    "historias_peliculas": dict(
        label="Historias y Películas", kind="frutas", voice="es-ES-AlvaroNeural", voice_rate="+8%",
        language="español neutro, cinematográfico y viral", clips=16,
        cta_text="▶ Sigue para más historias épicas",
        hashtags="#Shorts #Historias #Peliculas #Epico #Viral",
        tags=["historia", "película", "épico", "drama", "aventura", "viral", "animación"],
        footer="🎬 Historias estilo película con personajes de IA. Suscríbete.",
        title_rule="título cinematográfico con NÚMERO o palabra en MAYÚSCULAS; 1 emoji",
    ),
    "noticias_tendencias": dict(
        label="Noticias y Tendencias", kind="frutas", voice="es-MX-JorgeNeural", voice_rate="+10%",
        language="español latino, actual, enérgico y viral", clips=16,
        cta_text="▶ Comenta qué tendencia quieres ver",
        hashtags="#Shorts #Noticias #Tendencias #Viral #Hoy",
        tags=["noticias", "tendencias", "actualidad", "viral", "hoy", "latino"],
        footer="📰 Noticias y tendencias del día con estilo viral. ¡Suscríbete!",
        title_rule="tendencia o noticia con NÚMERO o palabra en MAYÚSCULAS; 1 emoji",
    ),
}
ORDER = ["frutas", "datos_raros", "animales_curiosos", "inventos_locos", "espacio_curioso", "accion_extrema", "aventura_epica", "chismes_novelas", "historias_peliculas", "noticias_tendencias"]

# titulos de referencia que NO se pueden imitar (originalidad)
REF_TITLES = ["Hizo su puente 15 CM más CORTO… a propósito"]


def enabled_ids():
    """Series activas segun config.json (lista 'series'); por defecto las 5."""
    lst = cfg().get("series")
    if not lst:
        return list(ORDER)
    out = [s["id"] for s in lst if s.get("enabled", True) and s["id"] in SERIES]
    return out or list(ORDER)


def get(sid):
    s = dict(SERIES[sid]); s["id"] = sid
    for o in cfg().get("series") or []:
        if o.get("id") == sid:
            s.update({k: v for k, v in o.items() if k not in ("id",)})
    return s


# ---------- historial ----------
def load():
    h = jload(HISTORY, {"used": []})
    h.setdefault("used", []); h.setdefault("plans", {}); h.setdefault("topics", {})
    return h


def save(h):
    h["used"] = h["used"][-2000:]
    for d in sorted(h["plans"])[:-45]:
        h["plans"].pop(d, None)
    jsave(HISTORY, h)


def _today():
    return dt.date.today().isoformat()


def day_plan(day=None, hist=None, ids=None):
    """Orden de las series de ese dia: barajado por fecha (determinista), distinto del de ayer y guardado."""
    day = day or _today()
    h = hist if hist is not None else load()
    ids = list(ids or enabled_ids())
    plan = h["plans"].get(day)
    if plan and sorted(plan) == sorted(ids):
        return plan
    rng = random.Random("series|" + day)
    order = ids[:]
    rng.shuffle(order)
    prev = [d for d in sorted(h["plans"]) if d < day]
    if prev and len(order) > 1 and h["plans"][prev[-1]] and order[0] == h["plans"][prev[-1]][-1]:
        order.append(order.pop(0))      # el primero de hoy no repite el ultimo de ayer
    h["plans"][day] = order
    return order


def used_today(day=None, hist=None):
    day = day or _today()
    h = hist if hist is not None else load()
    return {u.get("series", "frutas") for u in h["used"] if u.get("day") == day}


def next_series(day=None, hist=None):
    """Serie que toca ahora: la primera del orden del dia que aun no se subio hoy. None si ya salieron todas."""
    day = day or _today()
    own = hist is None
    h = hist if hist is not None else load()
    fresh = day not in h["plans"]
    done = used_today(day, h)
    plan = day_plan(day, h)
    if own and fresh:
        save(h)                                  # el orden del dia queda guardado (history.json)
    for sid in plan:
        if sid not in done:
            return sid
    return None


# ---------- contexto por video (series de datos) ----------
def topic_id(text):
    return hashlib.md5(text.encode("utf-8")).hexdigest()[:8]


def pick_context(sid, hist=None, seed=None):
    """Tema (sin repetir en la serie), mundo, paleta, musica y accesorio para un video nuevo de una serie de datos."""
    s = get(sid)
    h = hist if hist is not None else load()
    rng = random.Random(seed if seed is not None else random.SystemRandom().randrange(10 ** 9))
    allt = _topics.topics(sid)
    ctx = {"series": sid, "seed": rng.randrange(10 ** 9)}
    if allt:
        used = set(h["topics"].get(sid, []))
        pool = [t for t in allt if topic_id(t[1]) not in used]
        if not pool:                               # catalogo agotado: se reinicia dejando los 30 mas recientes bloqueados
            h["topics"][sid] = h["topics"].get(sid, [])[-30:]
            used = set(h["topics"][sid])
            pool = [t for t in allt if topic_id(t[1]) not in used] or allt
        cat, text = rng.choice(pool)
        ctx.update(category=cat, topic=text, topic_id=topic_id(text))
    rec = [u for u in h["used"] if u.get("series") == sid][-4:]

    def choose(key, items, n):
        ban = {u.get(key) for u in rec[-n:]}
        pool = [x for x in items if x[0] not in ban] or list(items)
        return rng.choice(pool)
    if s.get("worlds"):
        w = choose("world", s["worlds"], 3); ctx.update(world=w[0], world_en=w[2], world_es=w[1])
    if s.get("palettes"):
        p = choose("palette", s["palettes"], 3); ctx.update(palette=p[0], palette_en=p[1])
    if s.get("music"):
        pool = [m for m in s["music"] if m not in {u.get("music") for u in rec[-2:]}] or s["music"]
        ctx["music"] = rng.choice(pool)
    if s.get("accessories"):
        ctx["accessory"] = rng.choice(s["accessories"])
    return ctx


def record(ctx, title="", hook="", n=0, day=None, hist=None, save_now=True):
    """Anota el video en data/history.json (serie, dia, tema, mundo, paleta, musica). El workflow lo commitea."""
    h = hist if hist is not None else load()
    keep = ("series", "topic_id", "world", "palette", "music", "seed", "style", "plot", "camera", "vehicle")
    e = {k: ctx.get(k) for k in keep if k in ctx}
    e.update(series=ctx.get("series", "frutas"), day=day or _today(), title=title, hook=hook, n=n,
             ts=int(dt.datetime.now().timestamp()))
    h["used"].append(e)
    if ctx.get("topic_id"):
        h["topics"].setdefault(ctx["series"], []).append(ctx["topic_id"])
    if save_now:
        save(h)
    return e


# ---------- plantillas de titulo / descripcion / tags ----------
def description(e, c=None):
    s = get(e.get("series", "frutas"))
    parts = []
    if e.get("hook"):
        parts.append(e["hook"].strip())
    if e.get("description"):
        parts.append(e["description"].strip())
    if e.get("fact"):
        parts.append((("La historia es inventada, pero el dato es real: " if s["kind"] != "frutas" else "Dato real: ") + str(e["fact"]).strip()))
    if e.get("question"):
        parts.append(f"💬 {e['question']} ¡Cuéntamelo en los comentarios!")
    parts.append(s["footer"].format(n=e.get("n", "")))
    parts.append("Contenido creado con ayuda de IA.")
    parts.append(s["hashtags"])
    return "\n\n".join(parts)[:4900]


def tags(e):
    s = get(e.get("series", "frutas"))
    return list(s.get("tags", []))
