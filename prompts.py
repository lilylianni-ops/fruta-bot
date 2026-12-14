"""Prompts de imagen hiperrealistas y consistentes para los clips (Gemini / Pollinations).
Cada personaje tiene un descriptor FIJO que se repite en todas las escenas donde aparece."""
import re, unicodedata
from store import cfg

STYLE = ("Ultra-detailed hyperrealistic photoreal cinematic still, Pixar-meets-photoreal anthropomorphic fruit characters "
         "with arms and legs, real fruit skin texture with pores, speckles, tiny bruises and water droplets, subsurface scattering, "
         "expressive human-like eyes and emotional faces, dramatic cinematic lighting with rim light and volumetric haze, "
         "shallow depth of field, motion blur on fast movement, dynamic action pose, epic scale, anamorphic lens, "
         "film grain, blockbuster color grading, vertical 9:16 composition, 8k")
NEG = ("cartoon, flat colors, 2d, vector, illustration, clipart, sketch, anime, text, letters, subtitles, "
       "watermark, logo, signature, blurry face, deformed, extra limbs, nsfw, nude")

# Descriptores fijos (ingles: los modelos de imagen responden mejor). Clave = nombre sin acentos.
LOOKS = {
    "mango": ("MANGO: a handsome anthropomorphic Tommy-Atkins mango, glossy red-orange-yellow skin with natural speckles and a green blush "
              "near the stem, a small waxy leaf on top, expressive hazel eyes with thick brows, thin charming mustache, mischievous smirk, "
              "wearing an open light-blue guayabera shirt and a thin gold chain"),
    "pina": ("PINA: an anthropomorphic pineapple woman, rugged golden-brown diamond-patterned skin, tall crown of sharp green leaves like "
             "voluminous hair, fierce green eyes with long lashes, bold red lipstick, wearing a red leather jacket and red high heels"),
    "fresa": ("FRESA: a small anthropomorphic strawberry, deep red glossy skin covered in tiny golden seeds, green leafy cap with a pink bow, "
              "big innocent glistening brown eyes, rosy cheeks, wearing a tiny denim jacket"),
    "sandia": ("DONA SANDIA: a large anthropomorphic watermelon matriarch, dark green striped waxy rind, a cracked-open patch of red flesh with "
               "black seeds on her belly, stern dark eyes behind round glasses, pink hair rollers, a flowered apron, hands on hips"),
    "aguacate": ("AGUACATE: a sly anthropomorphic avocado, bumpy dark-green pebbled skin, one raised eyebrow, a black leather coat and "
                 "dark sunglasses pushed down his nose"),
}
ENVIRONMENTS = [
    "dense tropical jungle with shafts of light and mist", "rainy neon-lit Caribbean city street at night, chase scene",
    "violent tropical storm at sea on a rocking boat", "erupting volcano with flowing lava and embers in the air",
    "crowded night market during a heist, lanterns and crates flying", "rooftops of a colorful Caribbean town at golden hour",
    "dark cave with glowing crystals and dripping water", "the colorful Dominican corner store (colmado) at dusk, dramatic backlight",
]
CAMERA_BY_BEAT = {
    "calm": "slow push-in, eye-level medium close-up, soft shallow depth of field",
    "tense": "dutch angle close-up on the eyes, shallow depth of field, tense mood",
    "action": "low-angle wide shot with a wide-angle lens, strong motion blur and flying debris, dynamic diagonal composition",
    "impact": "extreme close-up at the moment of impact, shockwave, sparks and debris frozen mid-air, dramatic backlight",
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


def build(clip, i=0, c=None, b=None):
    """clip: dict {prompt, camera, setting, who, beat} o texto. Devuelve el prompt de imagen completo."""
    c = c or cfg()
    if not isinstance(clip, dict):
        clip = {"prompt": str(clip)}
    scene = (clip.get("prompt") or "").strip()
    keys = _who(clip, scene)
    looks = " | ".join(LOOKS[k] for k in keys)
    if not looks and b:  # personajes personalizados del bible.json
        looks = " | ".join(f"{x['name']}: {x.get('visual', '')}" for x in b.get("characters", []) if _norm(x["name"]) in _norm(scene))
    beat = norm_beat(clip.get("beat"), i, 8)
    cam = (clip.get("camera") or CAMERA_BY_BEAT[beat]).strip()
    setting = (clip.get("setting") or ENVIRONMENTS[i % len(ENVIRONMENTS)]).strip()
    style = c.get("image_style") or STYLE
    neg = c.get("image_negative") or NEG
    out = (f"{style}. SCENE: {scene[:420]}. LOCATION: {setting[:160]}. CAMERA: {cam[:160]}. "
           f"CHARACTERS (keep them exactly consistent): {looks}. AVOID: {neg}.")
    return out


# ---- version corta (<= ~75 tokens) para modelos con limite de 77 tokens (Stable Diffusion local) ----
# Fruta primero ("living ... fruit character (not human)"): si no, el modelo dibuja personas.
SHORT_LOOKS = {
    "mango": "a living mango fruit character (not human) with a cartoon face, big green eyes, thin mustache, glossy orange-red skin, wearing an open blue shirt and shorts",
    "pina": "a living pineapple fruit character (not human) with a face, big angry eyes, spiky golden skin, green leaf crown, wearing a red leather jacket",
    "fresa": "a living strawberry fruit character (not human) with a cute face, huge eyes, red seeded skin, green leaf cap with pink bow, tiny denim jacket",
    "sandia": "a living watermelon fruit character (not human), stern grandmother face, round glasses, green striped rind, pink hair rollers, flowered apron",
    "aguacate": "a living avocado fruit character (not human) with a sly face, dark green bumpy skin, sunglasses, black coat",
}
SHORT_MINI = {
    "mango": "a living mango fruit character (not human) with mustache, blue shirt",
    "pina": "a living pineapple fruit character (not human) with leaf crown, red jacket",
    "fresa": "a living strawberry fruit character (not human) with green cap, pink bow",
    "sandia": "a living watermelon fruit granny (not human) with glasses, apron",
    "aguacate": "a living avocado fruit character (not human) with sunglasses",
}
SHORT_NEG = ("human, person, woman, man, girl, boy, nude, naked, topless, breasts, human skin, human body, text, watermark, "
             "blurry, deformed, lowres, flat cartoon, nsfw")


def build_short(clip, i=0):
    """Prompt corto (<=77 tokens de CLIP) para SD local: el 1er personaje con descriptor completo, el 2do resumido."""
    if not isinstance(clip, dict):
        clip = {"prompt": str(clip)}
    scene = (clip.get("prompt") or "").strip()[:95]
    keys = _who(clip, scene)
    if keys:
        looks = SHORT_LOOKS[keys[0]] + ("".join(", and " + SHORT_MINI[k] for k in keys[1:2]))
    else:
        looks = "a living fruit character (not human) with a face, arms and legs"
    beat = norm_beat(clip.get("beat"), i, 8)
    cam = (clip.get("camera") or CAMERA_BY_BEAT[beat]).split(",")[0][:32]
    setting = (clip.get("setting") or ENVIRONMENTS[i % len(ENVIRONMENTS)])[:42]
    return f"3d animated movie still, {looks}, {scene}, {setting}, {cam}, dramatic lighting, photorealistic"
