import os, json, re, random, difflib, datetime as dt
import prompts, variety, plates, cast as cast_mod, series as series_mod
from google import genai
from google.genai import types
from store import *

HOOKS = [
    "pregunta que duele", "secreto revelado", "cliffhanger inmediato", "traición en el primer segundo",
    "confesión inesperada", "apuesta o reto", "contradicción", "rumor que se riega", "descubrimiento peligroso",
    "persecución que ya empezó", "peligro inminente", "explosión o derrumbe", "robo en pleno golpe",
    "promesa imposible", "objeto que no debería existir", "regla rota a la primera", "mensaje de texto sorpresa",
    "reloj que se detuvo", "foto vieja encontrada", "sonido que nadie explica", "invitado inesperado en la puerta",
    "mapa del tesoro", "apuesta perdida", "último intento", "descubrimiento en el sótano",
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
    """El modelo a veces envuelve el JSON ({\"episodio\": : {...}}) o usa otro nombre de clave: se normaliza."""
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


_ARCS = [
    # A: escalada clasica -> clímax -> resolución -> dato -> bucle
    lambda N, w: (f"ESTRUCTURA OBLIGATORIA de las {N} líneas (cada una de máx {w} palabras): "
        f"L1 = GANCHO con número y paradoja. L2-L3 = reto/rivalidad y qué está en juego. "
        f"L4-L{N - 5} = escalada: obstáculos, quejas, gags repetidos o paso del tiempo con números; la tensión sube y hay al menos un fracaso. "
        f"L{N - 4} = clímax visual. L{N - 3} = RESOLUCIÓN: el giro o remate que responde a la paradoja del gancho y cierra el reto (se ve el resultado con un objeto en las manos). "
        f"L{N - 2} y L{N - 1} = el DATO REAL explicado, conectado con la resolución (es parte del remate: 'por eso...'). "
        f"L{N} = cierre en bucle: un último chiste o frase que vuelve a la 1ª línea DESPUÉS de resolver la historia. "
        "PROHIBIDO terminar con cliffhanger, pregunta abierta, 'continuará' o dejar el reto sin resolver; el final debe dar satisfacción."),
    # B: empieza en el problema -> flashback del origen -> vuelta al presente y resolución
    lambda N, w: (f"ESTRUCTURA OBLIGATORIA de las {N} líneas (cada una de máx {w} palabras): "
        f"L1 = GANCHO: el problema ya está explotando (el colmado en llamas de risas, la carrera perdida). "
        f"L2-L{N // 2} = cómo empezó todo: el origen del conflicto o del reto, con un objeto concreto en escena. "
        f"L{N // 2 + 1}-L{N - 4} = vuelta al presente: intentos de arreglo que fallan con humor, sube la tensión. "
        f"L{N - 3} = RESOLUCIÓN: el giro que responde al gancho y cierra la historia (resultado visible con objeto en las manos). "
        f"L{N - 2} y L{N - 1} = el DATO REAL explicado como parte del remate. "
        f"L{N} = cierre en bucle que vuelve a la 1ª línea ya resuelta. "
        "PROHIBIDO cliffhanger o dejar cabos sueltos; el final debe dar satisfacción."),
    # C: reto aceptado -> una cadena de intentos numerados -> la sorpresa final
    lambda N, w: (f"ESTRUCTURA OBLIGATORIA de las {N} líneas (cada una de máx {w} palabras): "
        f"L1 = GANCHO: el reto o la apuesta con número ('3 intentos para...'). "
        f"L2-L3 = por qué importa y quién se apunta. "
        f"L4-L{N - 5} = INTENTOS numerados: cada intento falla de forma distinta y más graciosa, con un gag o queja corta; el último intento es el clímax visual. "
        f"L{N - 3} = RESOLUCIÓN: el intento que funciona por una razón inesperada; se ve el resultado con objeto en las manos. "
        f"L{N - 2} y L{N - 1} = el DATO REAL explicado, conectado con el remate. "
        f"L{N} = cierre en bucle que encaja con la 1ª línea. "
        "PROHIBIDO cliffhanger o reto sin resolver; el final debe dar satisfacción."),
]


def _arc(N, words):
    """Elige una de las 3 estructuras narrativas (rotación por episodio = menos fórmula)."""
    return random.choice(_ARCS)(N, words)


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
    if st.get("trends_try") == today():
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
    hook_style = random.choice([h for h in HOOKS if h not in b["used_hooks"][-8:]] or HOOKS)
    combo = variety.pick()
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
        "biblia_del_mundo": {
            "faccciones": b.get("factions", []),
            "lugares": b.get("locations", []),
            "bromas_recurrentes": b.get("running_gags", []),
            "reglas": b.get("world_rules", ""),
            "tono": b.get("tone", ""),
        },
        "instruccion_biblia": "Usa la biblia del mundo: puede aparecer cualquier personaje de la lista (no solo los invitados), una facción o un lugar recurrente, y si encaja, una broma recurrente. La historia debe sentirse parte de ESTE mundo.",
        "tendencias_de_hoy": trends_text(), "estilo_de_gancho": hook_style,
        "titulos_usados_recientes": b["used_titles"][-15:],
        "formato": {
            "title": "máx 60 caracteres, sin #, fórmula: personaje + hizo algo raro con un NÚMERO o palabra en MAYÚSCULAS + \\u2026 + 'a propósito' o giro, 1 emoji al final",
            "hook": "primera frase hablada, máx 12 palabras, paradoja con un número, golpea en 2 segundos; debe ser igual a narration[0]",
            "fact": "UNA frase con el dato real o curiosidad verdadera en que se basa la historia",
            "narration": f"lista de EXACTAMENTE {N} líneas habladas, máx 9 palabras cada una (la 1ª es el gancho); CONCRETAS y visuales: cada una con un objeto y una acción; la historia sube en tensión y se RESUELVE antes de la última línea",
            "resolucion": "UNA frase: cómo se resuelve el reto del gancho (el giro final)",
            "emojis": f"lista de EXACTAMENTE {N} emojis, uno por línea",
            "clips": f"lista de EXACTAMENTE {N} objetos, uno por línea de narración, con: prompt (EN INGLÉS), props, action, keywords, callout, camera, setting, who, beat",
            "summary": "2 frases que incluyan el giro y cómo termina",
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
                print("[guion] respuesta sin narration", flush=True)
        except Exception as ex:
            print(f"[guion] intento fallo: {str(ex)[:220]}", flush=True)
            feedback = "\nTu respuesta anterior no fue JSON válido. Devuelve SOLO el JSON."
            continue
        if not (N - 3 <= len(d.get("narration", [])) <= N + 3 and len(d.get("narration", [])) == len(d.get("clips", []))):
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
        "voice": random.choice(c.get("voices") or [series_mod.get("frutas")["voice"]]), "voice_rate": f"+{random.randint(4, 14)}%", "fact": str(d.get("fact", ""))[:240],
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


def _new_fact_episode(series_id):
    """Series que usan el motor de datos raros (facts_engine): delega en core.generate_facts."""
    import core
    return core.generate_facts()


def new_episode(series_id=None):
    """Crea el episodio de la serie que toca hoy (una de cada serie al dia, orden barajado) o de la indicada."""
    sid = series_id or series_mod.next_series() or random.choice(series_mod.enabled_ids())
    if sid == "frutas":
        return _new_frutas_episode()
    return _new_fact_episode(sid)
