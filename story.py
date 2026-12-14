import os, json, re, random, difflib, datetime as dt
import prompts, variety, plates, cast as cast_mod, series as series_mod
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


def _unwrap(d):
    """El modelo a veces envuelve el JSON ({"episodio": {...}}) o usa otro nombre de clave: se normaliza."""
    if isinstance(d, dict) and "narration" not in d:
        for v in d.values():
            if isinstance(v, dict) and "narration" in v:
                return v
        for a, b in (("narracion", "narration"), ("lineas", "narration"), ("escenas", "clips")):
            if a in d and b not in d:
                d[b] = d[a]
    return d


def _fill_clip_defaults(d):
    """Completa props/action que falten (el modelo pequeño los omite): solo se reintenta si faltan en mas del 60 % de los clips."""
    bad = [i for i, x in enumerate(d["clips"]) if not isinstance(x, dict) or not x.get("props") or not x.get("action")]
    if len(bad) > 0.6 * len(d["clips"]):
        return bad
    for i in bad:
        x = d["clips"][i]
        x = x if isinstance(x, dict) else {"prompt": str(x)}
        kw = x.get("keywords") or ([str(x["callout"])] if x.get("callout") else [])
        x["props"] = x.get("props") or ([str(k) for k in kw][:1] or ["idea"])
        x["action"] = x.get("action") or "gesticulando con energía"
        d["clips"][i] = x
    return []


def _arc(N, words):
    """Estructura obligatoria del guion: la historia SIEMPRE se resuelve antes del bucle final."""
    return (f"ESTRUCTURA OBLIGATORIA de las {N} líneas (cada una de máx {words} palabras): "
            f"L1 = GANCHO con número y paradoja. L2-L3 = reto/rivalidad y qué está en juego. "
            f"L4-L{N - 5} = escalada: obstáculos, quejas, gags repetidos o paso del tiempo con números; la tensión sube y hay al menos un fracaso. "
            f"L{N - 4} = clímax visual. L{N - 3} = RESOLUCIÓN: el giro o remate que responde a la paradoja del gancho y cierra el reto (se ve el resultado con un objeto en las manos). "
            f"L{N - 2} y L{N - 1} = el DATO REAL explicado, conectado con la resolución (es parte del remate: 'por eso...'). "
            f"L{N} = cierre en bucle: un último chiste o frase que vuelve a la 1ª línea DESPUÉS de resolver la historia. "
            "PROHIBIDO terminar con cliffhanger, pregunta abierta, 'continuará' o dejar el reto sin resolver; el final debe dar satisfacción.")


def _resolution_problem(d, N):
    r = str(d.get("resolucion", "")).strip()
    if len(r) < 25:
        return "\nFalta 'resolucion': una frase que explique cómo se resuelve la historia y responde a la paradoja del gancho."
    last = " ".join(map(str, d["narration"][-2:])).lower()
    if re.search(r"continuar[aá]|pr[oó]ximo (cap|video)|\.\.\.\s*$|\?\s*$", str(d["narration"][-1]).lower()) or "continuará" in last:
        return "\nEl final no puede ser cliffhanger ni pregunta abierta: cierra la historia con la resolución y un remate en bucle."
    return ""


def _json(text):
    m = re.search(r"\{.*\}", text, re.S)
    return json.loads(m.group(0))


def refresh_trends():
    c = cfg()
    if jload(DATA / "trends.json", {}).get("date") == today():
        return
    st = state()
    if st.get("trends_try") == today():          # un solo intento al dia: no gastar peticiones de Gemini en cada vuelta
        return
    st["trends_try"] = today()
    save_state(st)
    try:
        txt = _gen(f"Busca qué formatos, temas y ganchos están funcionando hoy en YouTube Shorts para este nicho: {c['niche']}. "
                   "Resume en 6 viñetas cortas y accionables, en español. Incluye solo lo que encontraste.", search=True).strip()
        if txt:
            jsave(DATA / "trends.json", {"date": today(), "text": txt})
    except Exception as e:
        print("tendencias fallo:", e)


def trends_text():
    return jload(DATA / "trends.json", {}).get("text", "(sin tendencias todavía)")


def _new_frutas_episode():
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
        "un golpe de impacto y un FINAL SATISFACTORIO que RESUELVE la historia con un giro o remate (nunca un cliffhanger). Cada episodio debe ser NUEVO y seguir la combinación indicada (mundo, trama, estilo). "
        "REGLA DE ORO: todo lo que dice la narración SE VE. Cada línea nombra al menos UN objeto concreto (mapa, llave, balón, helado, cámara, trofeo, linterna, volante, cuerda...) "
        "y UNA acción física visible (corre, salta, lanza, abre, levanta, columpia...). Prohibido narrar ideas abstractas (traición, secreto, miedo) sin un objeto en las manos. "
        "Ese objeto lo SOSTIENE el personaje con las manos o la acción la hace con el cuerpo, y la cámara muestra manos y cuerpo (nunca primeros planos extremos de la cara). "
        "FORMATO GANADOR (referencia): historia inventada con un DATO REAL al final. "
        "1) GANCHO en la 1ª línea: una afirmación paradójica con un NÚMERO ('Mango construyó su puente 15 centímetros más corto, a propósito'). "
        "2) Preséntalo como un reto o rivalidad con un objetivo claro. 3) Un jefe o amigo se queja con una frase corta de diálogo. "
        "4) Un gag repetido o un paso del tiempo con números (abril, junio, julio / 45°, 46°). 5) Clímax visual. "
        "6) RESOLUCIÓN: el giro que responde a la paradoja del gancho, y luego el dato real explicado como parte del remate. 7) LA ÚLTIMA LÍNEA, ya resuelta la historia, encaja con la 1ª (final en bucle). " + _arc(N, 9) + " "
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
            "narration": f"lista de EXACTAMENTE {N} líneas habladas, máx 9 palabras cada una (la 1ª es el gancho); CONCRETAS y visuales: cada una con un objeto y una acción; la historia sube en tensión y se RESUELVE antes de la última línea",
            "resolucion": "UNA frase: cómo se resuelve el reto del gancho (el giro final)",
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
            "summary": "2 frases que incluyan el giro y cómo termina", "cliffhanger": "1 frase con el remate final (la historia ya está resuelta)",
            "question": "pregunta corta (máx 9 palabras) para que el público comente",
            "description": "2 líneas con palabras clave y el nombre de los personajes",
            "tags": "de 10 a 15 palabras clave en español",
        },
    }, ensure_ascii=False)
    feedback = ""
    for _ in range(4):
        if feedback:
            print("[guion] reintento por:", feedback.strip()[:200], flush=True)
        try:
            _raw = _gen(user + feedback, system=system, as_json=True)
            d = _unwrap(_json(_raw))
            if not d.get("narration"):
                print("[guion] respuesta sin narration; claves:", list(d)[:12], "| inicio:", _raw[:240].replace("\n", " "), flush=True)
        except Exception as ex:
            print(f"[guion] intento {_ + 1}/4 fallo: {type(ex).__name__}: {str(ex)[:220]}", flush=True)
            feedback = "\nTu respuesta anterior no fue JSON válido. Devuelve SOLO el JSON."
            continue
        if not (N - 3 <= len(d.get("narration", [])) <= N + 3 and len(d.get("narration", [])) == len(d.get("clips", []))):
            print(f"[guion] intento {_ + 1}/4: {len(d.get('narration', []))} lineas / {len(d.get('clips', []))} clips (se piden {N})", flush=True)
            feedback = f"\nDebe haber unas {N} líneas de narración y el MISMO número de clips."
            continue
        bad = _fill_clip_defaults(d)
        if bad:
            feedback = f"\nLos clips {bad} no tienen props (objetos en las manos) y action (acción visible). Complétalos todos."
            continue
        pr = _resolution_problem(d, N)
        if pr:
            feedback = pr
            continue
        sim = max([difflib.SequenceMatcher(None, d["title"].lower(), t.lower()).ratio() for t in b["used_titles"]] or [0])
        if sim > 0.7:
            feedback = "\nEse título se parece demasiado a uno anterior. Cambia la trama y el título."
            continue
        break
    else:
        raise RuntimeError("No se pudo generar un episodio válido")
    N = len(d["narration"])

    raw = [x if isinstance(x, dict) else {"prompt": str(x)} for x in d["clips"]]
    clips = [prompts.build(x, i, c, b, combo) for i, x in enumerate(raw)]
    clips_short = [prompts.build_short(x, i, combo) for i, x in enumerate(raw)]
    beats = [prompts.norm_beat(x.get("beat"), i, N) for i, x in enumerate(raw)]
    e = {
        "n": n, "title": d["title"][:70], "hook": d.get("hook") or d["narration"][0], "narration": d["narration"], "clips": clips, "clips_short": clips_short,
        "beats": beats, "combo": combo, "seed": combo["seed"], "series": "frutas",
        "voice": series_mod.get("frutas")["voice"], "voice_rate": series_mod.get("frutas")["voice_rate"], "fact": str(d.get("fact", ""))[:240],
        "callouts": [str(x.get("callout") or "")[:22] for x in raw],
        "props": [prompts._props(x) for x in raw], "actions": [str(x.get("action") or "")[:80] for x in raw],
        "keywords": [prompts.keywords_for(x) for x in raw],
        "summary": d.get("summary", ""), "cliffhanger": d.get("cliffhanger", ""), "resolucion": str(d.get("resolucion", ""))[:200], "description": d["description"],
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


# ======================================================================================
#  SERIES DE DATOS: historia inventada + dato REAL (datos_raros, animales_curiosos, inventos_locos, espacio_curioso)
# ======================================================================================
FACT_RULES = (
    "REGLAS DE SEGURIDAD DEL DATO (obligatorias): 1) El dato final debe ser un hecho BIEN ESTABLECIDO, de nivel enciclopedia o libro escolar, que se pueda comprobar fácilmente. "
    "2) Si no estás 100% seguro de una cifra, usa 'unos', 'cerca de' o no la menciones; nunca inventes cifras reales, fechas ni nombres. "
    "3) Nada de consejos médicos, de salud, de dietas ni de seguridad; nada peligroso para imitar (fuego, electricidad, químicos, alturas, retos). "
    "4) Nada de política, religión, personas reales vivas ni marcas; sólo ciencia, naturaleza, historia o inventos conocidos. "
    "5) Lo inventado es SOLO la historia (personajes, rivalidad, el hueco de 15 cm, etc.) y debe quedar claro que es una historia; el dato del final sí es real. "
    "6) En 'verificacion' indica dónde se comprueba (por ejemplo: 'NASA', 'Enciclopedia Británica', 'libro de física').")
BAD_FACT = re.compile(r"medicament|dosis|tratamiento|diagn[oó]stic|\bcura(r|rse)?\b|int[eé]ntalo|pru[eé]balo en casa|receta m[eé]dica|no lo hagas en casa", re.I)


def _new_fact_episode(sid):
    c, b = cfg(), bible()
    s = series_mod.get(sid)
    n = len(ep_list()) + 1
    N = s.get("clips", c["clips_per_episode"])
    hist = series_mod.load()
    ctx = series_mod.pick_context(sid, hist)
    cast_list = cast_mod.make_cast(random.Random(ctx["seed"] + 17), (hist.get("casts") or [])[-60:], (hist.get("cast_names") or [])[-10:], s["voice"], series=sid)
    hook_style = random.choice(HOOKS)
    recent_titles = [u.get("title", "") for u in hist["used"] if u.get("series") == sid][-15:] + b.get("used_titles", [])[-10:]
    recent_locs = list(dict.fromkeys((hist.get("locs") or [])[-24:]))
    system = (
        f"Eres el guionista de la serie de YouTube Shorts '{s['label']}', en {s['language']}. Cada video es una MICROHISTORIA INVENTADA, graciosa y para toda la familia, "
        "que termina con un DATO REAL verificable. " + FACT_RULES + " "
        f"FORMATO ({N} líneas, 40-60 s): 1) GANCHO en la 1ª línea: una afirmación paradójica con un NÚMERO ('El ingeniero construyó su puente más corto, a propósito'), se entiende en 2 segundos. "
        "2) Presenta un reto o rivalidad con objetivo claro. 3) Alguien (jefe, rival, amigo) se queja con una frase corta. "
        "4) Gag repetido o paso del tiempo con números (días, meses, grados). 5) Clímax visual. 6) Pago final y DATO REAL explicado en una o dos frases claras. "
        "7) La ÚLTIMA línea termina de forma que encaje con la 1ª (final en bucle), sin pedir suscripciones. "
        "REGLA DE ORO: todo lo que dice la narración SE VE: cada línea nombra al menos un objeto concreto y una acción física visible; el personaje lo SOSTIENE con las manos o lo hace con el cuerpo; nada de ideas abstractas sin imagen. "
        "ORIGINALIDAD: historia, personajes, nombres, título y chistes 100% originales; NO copies ni imites guiones, títulos ni personajes de otros canales (por ejemplo, no uses historias de puentes con 'ca-clonc'). "
        + s["ep_extra"] + " Responde SOLO con JSON válido."
    )
    user = json.dumps({
        "serie": s["label"], "tema": {"categoria": ctx.get("category", ""), "dato_base": ctx.get("topic", "")},
        "mundo": ctx.get("world_es", "") + " - " + ctx.get("world_en", ""), "paleta": ctx.get("palette_en", ""),
        "personaje_base_en_ingles": s["char_en"], "accesorio_sugerido": ctx.get("accessory", ""), "diseno_de_personajes": s["char_es"],
        "estilo_de_gancho": hook_style, "titulos_usados_recientes": recent_titles,
        "reparto_de_esta_historia": [{"name": c_["name"], "descripcion": c_["desc_es"]} for c_ in cast_list],
        "reglas_del_reparto": "Usa EXACTAMENTE estos personajes y nombres (son " + str(len(cast_list)) + "). Reparte al menos 4 líneas habladas por los personajes (speaker) a lo largo de la historia"
                              + (", como diálogo entre ellos" if len(cast_list) > 1 else "") + "; el resto lo narra el narrador. Cada personaje con diálogo debe salir en 'who' de esa escena.",
        "formato": {
            "title": "máx 60 caracteres, sin #; fórmula: " + s["title_rule"] + "; NO copies títulos existentes",
            "hook": "primera frase hablada, máx 12 palabras, paradoja con un número; debe ser igual a narration[0]",
            "narration": f"lista de EXACTAMENTE {N} líneas habladas, máx 7 palabras cada una; concretas y visuales; sigue la ESTRUCTURA OBLIGATORIA; el dato real va en las líneas {N - 2} y {N - 1}",
            "resolucion": "UNA frase: cómo se resuelve el reto del gancho (el giro final)",
            "fact": "UNA frase con el dato real y correcto en que se basa la historia",
            "verificacion": "dónde se puede comprobar el dato",
            "emojis": f"lista de EXACTAMENTE {N} emojis, uno por línea",
            "clips": (f"lista de EXACTAMENTE {N} objetos, uno por línea: prompt (EN INGLÉS, escena y acción física concreta, sin texto escrito), "
                      "props (lista EN INGLÉS de 1-2 objetos que sostiene), action (EN INGLÉS, acción corporal visible), "
                      "keywords (lista ES con palabras exactas de la narración del objeto/acción), "
                      "callout (ES, máx 3 palabras, etiqueta grande con el dato clave de la escena: '15 CM', '¿PARA QUÉ?', '45°'; vacío si no aplica; al menos 3 escenas con callout), "
                      "expression (una de: happy, open, worried, angry, surprised, sleepy, proud), sign (texto corto ES de 1-2 palabras si el objeto es un cartel/rótulo, si no vacío), "
                      "camera (EN INGLÉS), setting (EN INGLÉS, rincón del mundo indicado), "
                      "location (id EXACTO de esta lista: " + plates.menu(sid) + ". MUNDO ABIERTO: la historia viaja por varios lugares; cambia de lugar cada 2-4 escenas según avanza la trama, alterna interiores y exteriores y usa _night cuando sea de noche; "
                      "estos lugares se usaron hace poco, evítalos: " + ", ".join(recent_locs) + "), "
                      "who (lista de nombres del reparto que salen en cuadro), speaker (nombre EXACTO del personaje que DICE la línea en voz alta; la línea narration[i] es entonces su frase en primera persona, corta, sin 'dijo'; vacío '' si la narra el narrador), beat (calm, tense, action o impact; al menos 3 'action' y 1 'impact', la última 'impact')"),
            "summary": "2 frases", "question": "pregunta corta (máx 9 palabras) para comentar",
            "description": "2 líneas con palabras clave del tema", "tags": "de 8 a 12 palabras clave en español",
        },
    }, ensure_ascii=False)
    feedback = ""
    for _ in range(4):
        if feedback:
            print("[guion] reintento por:", feedback.strip()[:200], flush=True)
        try:
            _raw = _gen(user + feedback, system=system, as_json=True)
            d = _unwrap(_json(_raw))
            if not d.get("narration"):
                print("[guion] respuesta sin narration; claves:", list(d)[:12], "| inicio:", _raw[:240].replace("\n", " "), flush=True)
        except Exception as ex:
            print(f"[guion] intento {_ + 1}/4 fallo: {type(ex).__name__}: {str(ex)[:220]}", flush=True)
            feedback = "\nTu respuesta anterior no fue JSON válido. Devuelve SOLO el JSON."
            continue
        if not (N - 3 <= len(d.get("narration", [])) <= N + 3 and len(d.get("narration", [])) == len(d.get("clips", []))):
            print(f"[guion] intento {_ + 1}/4: {len(d.get('narration', []))} lineas / {len(d.get('clips', []))} clips (se piden {N})", flush=True)
            feedback = f"\nDebe haber unas {N} líneas de narración y el MISMO número de clips."
            continue
        bad = _fill_clip_defaults(d)
        if bad:
            feedback = f"\nLos clips {bad} no tienen props y action. Complétalos todos."
            continue
        pr = _resolution_problem(d, N)
        if pr:
            feedback = pr
            continue
        names_ = {c_["name"].lower() for c_ in cast_list}
        talk_ = sum(1 for x in d["clips"] if isinstance(x, dict) and str(x.get("speaker", "")).strip().lower() in names_)
        if talk_ < 3 and _ < 2:
            feedback = f"\nSolo {talk_} líneas tienen speaker válido; deben ser al menos 4, con el nombre EXACTO de un personaje del reparto."
            continue
        fact = str(d.get("fact", "")).strip()
        if len(fact) < 20 or not str(d.get("verificacion", "")).strip():
            feedback = "\nFalta el dato real ('fact') o dónde verificarlo ('verificacion')."
            continue
        if BAD_FACT.search(fact + " " + " ".join(map(str, d["narration"]))):
            feedback = "\nEl texto contiene consejos médicos o de riesgo. Reescribe sin eso: sólo un dato de ciencia/historia seguro."
            continue
        tl = d["title"].lower()
        sim = max([difflib.SequenceMatcher(None, tl, t.lower()).ratio() for t in recent_titles] or [0])
        simref = max([difflib.SequenceMatcher(None, tl, t.lower()).ratio() for t in series_mod.REF_TITLES] or [0])
        if sim > 0.7 or simref > 0.85 or "puente" in tl and "caclon" in tl.replace("-", ""):
            feedback = "\nEl título se parece demasiado a otro. Haz un título 100% original."
            continue
        break
    else:
        raise RuntimeError("No se pudo generar un episodio válido (" + sid + ")")
    N = len(d["narration"])
    locs = plates.repair([(x or {}).get("location") if isinstance(x, dict) else None for x in d["clips"]], random.Random(ctx["seed"]), recent_locs, N, plates.ids_for(sid))
    for x, l_ in zip(d["clips"], locs):
        if isinstance(x, dict):
            x["location"] = l_
    by_name = {c_["name"].lower(): c_["name"] for c_ in cast_list}
    rr_ = random.Random(ctx["seed"] + 5)
    speakers = []
    for x in d["clips"]:
        sp_ = by_name.get(str((x or {}).get("speaker", "")).strip().lower(), "") if isinstance(x, dict) else ""
        speakers.append(sp_)
        if isinstance(x, dict):
            x["speaker"] = sp_
            who_ = [by_name[w.lower()] for w in (x.get("who") or []) if isinstance(w, str) and w.lower() in by_name]
            if sp_ and sp_ not in who_:
                who_.append(sp_)
            x["who"] = who_ or [c_["name"] for c_ in rr_.sample(cast_list, min(len(cast_list), rr_.choice((1, 2))))]
    beats_ = [str((x or {}).get("beat", "")) if isinstance(x, dict) else "" for x in d["clips"]]
    for x, cw in zip(d["clips"], plates.assign_crowds(locs, beats_, rr_)):
        if isinstance(x, dict) and cw:
            x["crowd"] = cw

    cast = cast_list
    raw = [x if isinstance(x, dict) else {"prompt": str(x)} for x in d["clips"]]
    longs, shorts = zip(*[prompts.build_series(x, i, s, ctx, cast) for i, x in enumerate(raw)])
    beats = [prompts.norm_beat(x.get("beat"), i, N) for i, x in enumerate(raw)]
    combo = {"series": sid, "music": ctx.get("music", "marimba"), "seed": ctx["seed"], "palette": ctx.get("palette"), "world": ctx.get("world")}
    e = {
        "n": n, "series": sid, "title": d["title"][:70], "hook": d.get("hook") or d["narration"][0], "narration": d["narration"],
        "clips": list(longs), "clips_short": list(shorts), "neg_short": prompts.SERIES_SHORT_NEG, "beats": beats, "combo": combo, "seed": ctx["seed"],
        "props": [prompts._props(x) for x in raw], "actions": [str(x.get("action") or "")[:80] for x in raw],
        "keywords": [prompts.keywords_for(x) for x in raw], "callouts": [str(x.get("callout") or "")[:22] for x in raw],
        "speakers": speakers, "fact": fact[:260], "resolucion": str(d.get("resolucion", ""))[:200], "verify": str(d.get("verificacion", ""))[:160], "topic": ctx.get("topic", ""), "cast": cast,
        "summary": d.get("summary", ""), "description": d.get("description", ""), "tags": d.get("tags", [])[:12],
        "hook_style": hook_style, "question": str(d.get("question", ""))[:90], "emojis": [str(x)[:8] for x in d.get("emojis", [])][:N],
        "voice": s["voice"], "voice_rate": s["voice_rate"], "cta_text": s.get("cta_text", ""),
        "renderer": s.get("renderer", "sd"), "cap_y": s.get("cap_y", 1250), "caption_plain": bool(s.get("caption_plain")), "accessory": ctx.get("accessory", ""),
        "scenes": [{k: x.get(k) for k in ("prompt", "props", "action", "who", "setting", "callout", "expression", "sign", "camera", "location", "speaker", "crowd") if k in x} for x in raw],
        "status": "waiting_clips", "created": dt.datetime.now().isoformat(timespec="seconds"),
    }
    ep_save(e)
    (ep_dir(n) / "clips").mkdir(exist_ok=True)
    (ep_dir(n) / "prompts.txt").write_text("\n\n".join(f"CLIP {i}\n{p}" for i, p in enumerate(longs, 1)), encoding="utf-8")
    b.setdefault("used_titles", []).append(e["title"])
    save_bible(b)
    series_mod.record(ctx, e["title"], e["hook"], n, hist=hist)
    try:
        h2 = series_mod.load()
        h2["locs"] = (h2.get("locs", []) + list(dict.fromkeys(locs)))[-80:]
        h2["casts"] = (h2.get("casts", []) + [c_["sig"] for c_ in cast_list])[-120:]
        h2["cast_names"] = (h2.get("cast_names", []) + [c_["name"] for c_ in cast_list])[-40:]
        series_mod.save(h2)
    except Exception as ex:
        print("historial de lugares/reparto no guardado:", str(ex)[:100], flush=True)
    return e


def new_episode(series_id=None):
    """Crea el episodio de la serie que toca hoy (una de cada serie al dia, orden barajado) o de la indicada."""
    sid = series_id or series_mod.next_series() or random.choice(series_mod.enabled_ids())
    if sid == "frutas":
        return _new_frutas_episode()
    return _new_fact_episode(sid)
