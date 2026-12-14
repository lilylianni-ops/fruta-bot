"""Prompts de imagen consistentes y brillantes para los clips (Gemini y Stable Diffusion local).
- Cada personaje tiene un descriptor FIJO que se repite en todas las escenas donde aparece.
- La ACCION y los OBJETOS que menciona la narracion van al principio del prompt (y con peso en SD local):
  "lo que se dice con palabras se ve en pantalla: el personaje lo sostiene con las manos o lo hace".
- Paleta base: colorida, saturada y apta para ninos (nada oscuro, sucio ni violento)."""
import re, unicodedata
from store import cfg
import variety

STYLE = ("photorealistic cinematic still, hyperrealistic open world look, ultra detailed, sharp focus, vibrant realistic colors, "
         "anthropomorphic fruit characters with real fruit skin texture and small arms, hands and legs, expressive eyes, vertical 9:16 composition, 8k")
NEG = ("human, person, woman, man, girl, boy, nude, naked, topless, human skin, text, letters, subtitles, watermark, logo, "
       "gun, weapon, knife, sword, blood, violence, police, fire, explosion, horror, scary, dark, gloomy, cartoon, illustration, plastic, "
       "blurry, deformed, extra limbs, missing hands, fused fingers, nsfw")

# ---- reparto base e invitados: descriptor largo (Gemini) / corto (SD) / mini (2o personaje) ----
LOOKS = {
    "mango": ("MANGO: a handsome anthropomorphic mango, glossy red-orange-yellow skin with natural speckles, a small waxy leaf on top, "
              "expressive green eyes, thin mustache, small arms, hands and legs, wearing an open light-blue guayabera shirt"),
    "pina": ("PINA: an anthropomorphic pineapple lady, golden diamond-patterned skin, tall crown of green leaves, big bright eyes, "
             "small arms, hands and legs, wearing a red jacket and red boots"),
    "fresa": ("FRESA: a small anthropomorphic strawberry, glossy red skin with tiny golden seeds, green leafy cap with a pink bow, "
              "huge shiny eyes, small arms, hands and legs, wearing a tiny denim jacket"),
    "sandia": ("DONA SANDIA: a large anthropomorphic watermelon grandmother, green striped rind, round glasses, pink hair rollers, "
               "small arms, hands and legs, flowered apron"),
    "aguacate": "AGUACATE: a sly anthropomorphic avocado, bumpy green skin, one raised eyebrow, small arms, hands and legs, sunglasses",
    "banana": "BANANA: a cheerful anthropomorphic banana, bright yellow curved body, wide smile, small arms, hands and legs, red sneakers",
    "coco": "COCO: a round anthropomorphic coconut, hairy brown shell with a friendly face, small arms, hands and legs, straw hat",
    "limon": "LIMON: a zesty anthropomorphic lemon, bright yellow dimpled skin, green leaf, sharp eyes, small arms, hands and legs, sports headband",
    "uva": "UVA: a cluster of anthropomorphic purple grapes forming a little body, shiny skin, big eyes, small arms, hands and legs",
    "cereza": "CEREZA: a tiny anthropomorphic cherry pair with a green stem on top, glossy red skin, sweet eyes, small arms, hands and legs",
    "kiwi": "KIWI: a fuzzy anthropomorphic kiwi, brown fuzzy skin with a green cut face, black seeds, small arms, hands and legs, goggles",
    "papaya": "PAPAYA: a big anthropomorphic papaya, orange-green skin, warm smile, small arms, hands and legs, gardening gloves",
    "naranja": "NARANJA: a round anthropomorphic orange, dimpled bright orange skin, leaf on top, energetic eyes, small arms, hands and legs, scarf",
}
SHORT_LOOKS = {
    "mango": "a living mango fruit character, not human, expressive face, real fruit skin texture, big green eyes, mustache, glossy orange-red skin, small arms, hands and legs, blue shirt",
    "pina": "a living pineapple fruit character, not human, face, big eyes, golden skin, green leaf crown, small arms, hands and legs, red jacket",
    "fresa": "a living strawberry fruit character, not human, cute face, huge eyes, red seeded skin, green cap, pink bow, small arms, hands and legs",
    "sandia": "a living watermelon fruit granny, not human, glasses, green striped rind, pink hair rollers, apron, small arms, hands and legs",
    "aguacate": "a living avocado fruit character, not human, sly face, bumpy green skin, sunglasses, small arms, hands and legs",
    "banana": "a living banana fruit character, not human, big smile, bright yellow body, red sneakers, small arms, hands and legs",
    "coco": "a living coconut fruit character, not human, friendly face, hairy brown shell, straw hat, small arms, hands and legs",
    "limon": "a living lemon fruit character, not human, sharp eyes, yellow dimpled skin, sports headband, small arms, hands and legs",
    "uva": "a living grape cluster character, not human, shiny purple grapes, big eyes, small arms, hands and legs",
    "cereza": "a living cherry pair character, not human, glossy red, green stems, sweet eyes, small arms, hands and legs",
    "kiwi": "a living kiwi fruit character, not human, fuzzy brown skin, goggles, small arms, hands and legs",
    "papaya": "a living papaya fruit character, not human, orange skin, warm smile, gardening gloves, small arms, hands and legs",
    "naranja": "a living orange fruit character, not human, dimpled skin, energetic eyes, scarf, small arms, hands and legs",
}
SHORT_MINI = {k: re.sub(r", (small arms, hands and legs|big eyes|huge eyes|big green eyes).*", "", v) + ", small hands" for k, v in SHORT_LOOKS.items()}
SHORT_NEG = ("human, person, woman, man, girl, boy, nude, naked, topless, human skin, human body, text, watermark, gun, weapon, knife, sword, blood, "
             "police, fire, explosion, horror, dark, gloomy, cartoon, illustration, 3d render, plastic, blurry, deformed, missing hands, empty hands, extra limbs, out of focus, bokeh, nsfw")

ENVIRONMENTS = [w[2] for w in variety.WORLDS]
CAMERA_BY_BEAT = {
    "calm": "medium shot, full body, hands and props visible, gentle framing",
    "tense": "medium shot, hands and props clearly visible, slightly tilted camera",
    "action": "low-angle wide full-body shot, hands and props in frame, strong motion blur on movement",
    "impact": "medium full-body shot at the moment of impact, hands and props visible, flying confetti and dust",
}
BEATS = ("calm", "tense", "action", "impact")


def _norm(s):
    return "".join(ch for ch in unicodedata.normalize("NFD", s or "") if unicodedata.category(ch) != "Mn").lower()


def norm_beat(b, i=0, n=1):
    b = _norm(str(b or ""))
    if b in BEATS:
        return b
    if i == 0:
        return "tense"
    if i == n - 1:
        return "impact"
    return "impact" if i % 3 == 2 else "action"


def _who(clip, text):
    keys = []
    for w in clip.get("who") or []:
        nw = _norm(str(w))
        for k in LOOKS:
            if k in nw and k not in keys:
                keys.append(k)
    if not keys:
        nt = _norm(text)
        keys = [k for k in LOOKS if k in nt]
    return keys[:3]


def _props(clip):
    p = clip.get("props") or []
    if isinstance(p, str):
        p = [p]
    return [str(x).strip().rstrip(".") for x in p if str(x).strip()][:3]


def clause(clip):
    """'holding an old map in both hands, running' -> lo que se ve en manos y cuerpo del personaje."""
    props = _props(clip)
    act = str(clip.get("action") or "").strip().rstrip(".")
    parts = []
    if props:
        parts.append("holding " + " and ".join(props) + " in both hands")
    if act:
        parts.append(act)
    return ", ".join(parts)


def build(clip, i=0, c=None, b=None, combo=None):
    """Prompt largo (Gemini): estilo del combo + ACCION/objetos primero + escena + personajes fijos + que evitar."""
    c = c or cfg()
    if not isinstance(clip, dict):
        clip = {"prompt": str(clip)}
    scene = (clip.get("prompt") or "").strip()
    keys = _who(clip, scene)
    looks = " | ".join(LOOKS[k] for k in keys)
    if not looks and b:
        looks = " | ".join(f"{x['name']}: {x.get('visual', '')}" for x in b.get("characters", []) if _norm(x["name"]) in _norm(scene))
    beat = norm_beat(clip.get("beat"), i, 8)
    d = variety.details(combo) if combo else None
    cam = (clip.get("camera") or (d["camera"][2] if d else CAMERA_BY_BEAT[beat])).strip()
    setting = (clip.get("setting") or (d["world"][2] if d else ENVIRONMENTS[i % len(ENVIRONMENTS)])).strip()
    style = c.get("image_style") or (f"{d['style'][2]}, {d['palette'][2]}, bright cheerful lighting, vivid saturated colors, "
                                      "anthropomorphic fruit characters with small arms, hands and legs, expressive eyes, vertical 9:16, 8k" if d else STYLE)
    neg = c.get("image_negative") or NEG
    cl = clause(clip)
    key = f"KEY ACTION (must be clearly visible, hands and props inside the frame): the character is {cl}. " if cl else ""
    return (f"{style}. {key}SCENE: {scene[:360]}. LOCATION: {setting[:160]}. CAMERA: {cam[:160]}. "
            f"CHARACTERS (keep them exactly consistent): {looks}. AVOID: {neg}.")


def build_short(clip, i=0, combo=None):
    """Prompt para SD local (con pesos de compel): accion/objetos primero y reforzados, luego la fruta (no humano)."""
    if not isinstance(clip, dict):
        clip = {"prompt": str(clip)}
    scene = (clip.get("prompt") or "").strip()[:100]
    keys = _who(clip, scene)
    if keys:
        looks = SHORT_LOOKS[keys[0]] + "".join(", and " + SHORT_MINI[k] for k in keys[1:2])
    else:
        looks = "a living fruit character, not human, with a face, small arms, hands and legs"
    beat = norm_beat(clip.get("beat"), i, 8)
    d = variety.details(combo) if combo else None
    cam = (clip.get("camera") or (d["camera"][2] if d else CAMERA_BY_BEAT[beat])).split(",")[0][:40]
    setting = (clip.get("setting") or (d["world"][2] if d else ENVIRONMENTS[i % len(ENVIRONMENTS)]))[:90]
    style = d["style"][2].split(",")[0] if d else "photorealistic cinematic still"
    pal = d["palette"][2].split(",")[0] if d else "vibrant realistic colors"
    cl = clause(clip).replace("(", "").replace(")", "")
    act = f"({cl})1.45, " if cl else ""
    return (f"{style}, ({looks})1.35, {act}full body wide shot, sharp deep focus, {cam}, "
            f"{scene}, {setting}, {pal}, hyperrealistic, sharp focus, vibrant colors")


def keywords_for(clip):
    k = clip.get("keywords") or []
    if isinstance(k, str):
        k = [k]
    return [str(x).strip() for x in k if str(x).strip()][:6]
