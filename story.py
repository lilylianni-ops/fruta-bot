import os, json, re, random, difflib, datetime as dt
import prompts, variety
from google import genai
from google.genai import types
from store import *

HOOKS = [
    "pregunta que duele", "secreto revelado", "cliffhanger inmediato", "traición en el primer segundo",
    "confesión inesperada", "apuesta o reto", "contradicción", "rumor que se riega", "descubrimiento peligroso",
    "persecución que ya empezó", "peligro inminente", "explosión o derrumbe", "robo en pleno golpe",
]


def _candidates(client):
    names = [m.name.split("/")[-1] for m in client.models.list()]
    bad = ("image", "tts", "live", "audio", "embedding", "robotics", "omni", "preview", "exp")
    flash = [n for n in names if "flash" in n and not any(x in n for x in bad)]
    flash.sort(key=lambda n: ("lite" not in n, n), reverse=True)
    return flash


def _gen(prompt, system=None, search=False, as_json=False):
    conf = types.GenerateContentConfig(
        system_instruction=system, max_output_tokens=8192,
        response_mime_type="application/json" if as_json else None,
        tools=[types.Tool(google_search=types.GoogleSearch())] if search else None,
    )
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    model = cfg()["model"]
    models = [model] + [m for m in _candidates(client) if m != model]
    last = None
    for model in models:
        for attempt in (1, 2):
            try:
                r = client.models.generate_content(model=model, contents=prompt, config=conf)
                if model != cfg()["model"]:
                    c = cfg(); c["model"] = model
                    jsave(ROOT / "config.json", c)
                    print("Modelo cambiado a", model, flush=True)
                return r.text or ""
            except Exception as e:
                last = e
                msg = str(e).lower()
                if "429" in msg or "resource_exhausted" in msg or "404" in msg or "not found" in msg:
                    break
                if attempt == 1 and ("503" in msg or "unavailable" in msg):
                    continue
                break
    raise last


def _json(text):
    m = re.search(r"\{.*\}", text, re.S)
    return json.loads(m.group(0))


def refresh_trends():
    c = cfg()
    try:
        txt = _gen(f"Busca qué formatos, temas y ganchos están funcionando hoy en YouTube Shorts para este nicho: {c['niche']}. "
                   "Resume en 6 viñetas cortas y accionables, en español. Incluye solo lo que encontraste.", search=True).strip()
        if txt:
            jsave(DATA / "trends.json", {"date": today(), "text": txt})
    except Exception as e:
        print("tendencias fallo:", e)


def trends_text():
    return jload(DATA / "trends.json", {}).get("text", "(sin tendencias todavía)")


def new_episode():
    c, b = cfg(), bible()
    n = len(ep_list()) + 1
    N = c["clips_per_episode"]
    hook_style = random.choice([h for h in HOOKS if h not in b["used_hooks"][-4:]] or HOOKS)
    combo = variety.pick()          # mundo abierto: estilo x mundo x trama x paleta x camara x musica (sin repetir)
    det = variety.details(combo)
    guests = [prompts.LOOKS[g].split(":")[0].title() for g in combo["guests"]]
    system = (
        f"Eres el guionista de una serie de aventura y comedia INFANTIL, para toda la familia, protagonizada por frutas hiperrealistas dentro de un mundo abierto real (ciudad soleada estilo Miami, playas, carreteras, muelles, pantanos, ferias), para YouTube Shorts, en {c['language']}. "
        "Mezcla humor dominicano con emoción y aventura amable: carreras, tesoros, rescates, deportes, festivales, viajes, misterios. PROHIBIDO: armas, robos, policía, violencia, sangre, fuego, explosiones, terror o peligro real; los objetos en las manos son amables (mapa, llave, balón, helado, cámara, volante, trofeo, linterna, cuerda). "
        "Cada episodio tiene: un objetivo claro, algo en juego, un GIRO inesperado a mitad, una escena de persecución o peligro, "
        "un golpe de impacto y un CLIFFHANGER final. Cada episodio debe ser NUEVO y seguir la combinación indicada (mundo, trama, estilo). "
        "REGLA DE ORO: todo lo que dice la narración SE VE. Cada línea nombra al menos UN objeto concreto (mapa, llave, balón, helado, cámara, trofeo, linterna, volante, cuerda...) "
        "y UNA acción física visible (corre, salta, lanza, abre, levanta, columpia...). Prohibido narrar ideas abstractas (traición, secreto, miedo) sin un objeto en las manos. "
        "Ese objeto lo SOSTIENE el personaje con las manos o la acción la hace con el cuerpo, y la cámara muestra manos y cuerpo (nunca primeros planos extremos de la cara). "
        "FORMATO GANADOR (referencia): historia inventada con un DATO REAL al final. "
        "1) GANCHO en la 1ª línea: una afirmación paradójica con un NÚMERO ('Mango construyó su puente 15 centímetros más corto, a propósito'). "
        "2) Preséntalo como un reto o rivalidad con un objetivo claro. 3) Un jefe o amigo se queja con una frase corta de diálogo. "
        "4) Un gag repetido o un paso del tiempo con números (abril, junio, julio / 45°, 46°). 5) Clímax visual. "
        "6) Pago final con el dato real explicado en una frase. 7) LA ÚLTIMA LÍNEA TERMINA de forma que encaje con la 1ª (final en bucle). "
        "Ritmo de TikTok: frases CORTAS, una idea por línea. La primera línea es el GANCHO. "
        "Nada de odio, sexual ni personas reales. Responde SOLO con JSON válido."
    )
    user = json.dumps({
        "episodio": n, "mundo_base": b["setting"], "personajes": b["characters"],
        "invitados_de_este_video": guests,
        "combinacion_de_este_video": {
            "estilo_visual": det["style"][1] + " (hiperrealista)", "mundo": det["world"][1] + " - " + det["world"][2],
            "trama": det["plot"][1] + " | arco: " + det["plot"][2], "luz_y_clima": det["palette"][1], "vehiculo": det["vehicle"][1], "camara": det["camera"][1],
        },
        "episodios_anteriores": b["episodes"][-8:],
        "tendencias_de_hoy": trends_text(), "estilo_de_gancho": hook_style,
        "titulos_usados_recientes": b["used_titles"][-15:],
        "formato": {
            "title": "máx 60 caracteres, sin #, fórmula: personaje + hizo algo raro con un NÚMERO o palabra en MAYÚSCULAS + \u2026 + 'a propósito' o giro, 1 emoji al final (ej: 'Mango hizo su puente 15 CM más CORTO\u2026 a propósito🌉'); "
                     "NO empieces con 'El chisme' ni 'El secreto' y no repitas la estructura de los títulos usados; puede llevar 1 emoji al final",
            "hook": "primera frase hablada, máx 12 palabras, paradoja con un número, golpea en 2 segundos; debe ser igual a narration[0]",
            "fact": "UNA frase con el dato real o curiosidad verdadera en que se basa la historia (ej: el acero se dilata con el calor)",
            "narration": f"lista de EXACTAMENTE {N} líneas habladas, máx 9 palabras cada una (la 1ª es el gancho); CONCRETAS y visuales: cada una con un objeto y una acción; la historia sube en tensión",
            "emojis": f"lista de EXACTAMENTE {N} emojis, uno por línea",
            "clips": (f"lista de EXACTAMENTE {N} objetos, uno por línea de narración, con: "
                      "prompt (EN INGLÉS: qué pasa en la escena, acción física concreta; sin describir el aspecto de los personajes), "
                      "props (lista EN INGLÉS de 1 a 2 objetos que menciona la línea y que el personaje SOSTIENE, ej: ['an old treasure map'], ['a golden key']), "
                      "action (EN INGLÉS, verbo corporal visible, ej: 'running fast', 'swinging a wooden sword', 'jumping over a log'), "
                      "keywords (lista en ESPAÑOL con las palabras EXACTAS de la narración que nombran el objeto/acción, ej: ['mapa','corre']), "
                      "callout (ESPAÑOL, máx 3 palabras, ETIQUETA GRANDE en pantalla con el dato clave de esa escena: '15 CM', '¿PARA QUÉ?', '45°', '0 CM'; vacío si no aplica), "
                      "camera (EN INGLÉS; plano que muestre cuerpo y manos, varía en cada escena), "
                      "setting (EN INGLÉS: rincón del mundo indicado, distinto al de la escena anterior), "
                      "who (lista de personajes en cuadro, solo del reparto o invitados), "
                      "beat (uno de: calm, tense, action, impact; al menos 3 'action' y 1 'impact', la última 'impact')"),
            "summary": "2 frases que incluyan el giro", "cliffhanger": "1 frase",
            "question": "pregunta corta (máx 9 palabras) para que el público comente",
            "description": "2 líneas con palabras clave y el nombre de los personajes",
            "tags": "de 10 a 15 palabras clave en español",
        },
    }, ensure_ascii=False)
    feedback = ""
    for _ in range(4):
        try:
            d = _json(_gen(user + feedback, system=system, as_json=True))
        except Exception:
            feedback = "\nTu respuesta anterior no fue JSON válido. Devuelve SOLO el JSON."
            continue
        if len(d.get("narration", [])) != N or len(d.get("clips", [])) != N:
            feedback = f"\nDebe haber EXACTAMENTE {N} líneas de narración y {N} clips."
            continue
        bad = [i for i, x in enumerate(d["clips"]) if not isinstance(x, dict) or not x.get("props") or not x.get("action")]
        if bad:
            feedback = f"\nLos clips {bad} no tienen props (objetos en las manos) y action (acción visible). Complétalos todos."
            continue
        sim = max([difflib.SequenceMatcher(None, d["title"].lower(), t.lower()).ratio() for t in b["used_titles"]] or [0])
        if sim > 0.7:
            feedback = "\nEse título se parece demasiado a uno anterior. Cambia la trama y el título."
            continue
        break
    else:
        raise RuntimeError("No se pudo generar un episodio válido")

    raw = [x if isinstance(x, dict) else {"prompt": str(x)} for x in d["clips"]]
    clips = [prompts.build(x, i, c, b, combo) for i, x in enumerate(raw)]
    clips_short = [prompts.build_short(x, i, combo) for i, x in enumerate(raw)]
    beats = [prompts.norm_beat(x.get("beat"), i, N) for i, x in enumerate(raw)]
    e = {
        "n": n, "title": d["title"][:70], "hook": d.get("hook") or d["narration"][0], "narration": d["narration"], "clips": clips, "clips_short": clips_short,
        "beats": beats, "combo": combo, "seed": combo["seed"], "fact": str(d.get("fact", ""))[:240],
        "callouts": [str(x.get("callout") or "")[:22] for x in raw],
        "props": [prompts._props(x) for x in raw], "actions": [str(x.get("action") or "")[:80] for x in raw],
        "keywords": [prompts.keywords_for(x) for x in raw],
        "summary": d["summary"], "cliffhanger": d["cliffhanger"], "description": d["description"],
        "tags": d.get("tags", [])[:15], "hook_style": hook_style,
        "question": str(d.get("question", ""))[:90], "emojis": [str(x)[:8] for x in d.get("emojis", [])][:N],
        "status": "waiting_clips",
        "created": dt.datetime.now().isoformat(timespec="seconds"),
    }
    ep_save(e)
    (ep_dir(n) / "clips").mkdir(exist_ok=True)
    (ep_dir(n) / "prompts.txt").write_text(
        "\n\n".join(f"CLIP {i}\n{p}" for i, p in enumerate(clips, 1)), encoding="utf-8")
    b.setdefault("episodes", []).append({"n": n, "title": e["title"], "summary": e["summary"], "cliffhanger": e["cliffhanger"]})
    b["used_titles"].append(e["title"])
    b["used_hooks"].append(hook_style)
    save_bible(b)
    variety.record(combo, e["title"], e["hook"], n)
    return e
