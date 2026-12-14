"""Reparto aleatorio de personajes para las series cutout: 1 a 4 personajes por historia (mas probable 2-3), sacados de un gran
pool de variaciones (color de piel, camisa, pelo, sombrero, lentes, ojos, tamano, accesorio, voz). No repite repartos recientes (historial)."""
import random, hashlib

SKINS = ["#FFF1D6", "#FFE7C2", "#FFD9E0", "#E6F7D2", "#D9EEFF", "#FFF3B0", "#F6C9A0", "#E3AE7C", "#C98B5B", "#A8693F", "#C9B6FF", "#BFF0D0"]
SHIRTS = ["#FF5252", "#FF9100", "#FFD600", "#00C853", "#00B8D4", "#2979FF", "#7C4DFF", "#E040FB", "#FF4081", "#26A69A", "#8D6E63", "#FFFFFF", "#37474F", "#C6FF00"]
HAIR_STYLES = ["short", "spiky", "curly", "long", "ponytail", "bun", "mohawk"]            # + "none" (calvo)
HAIR_COLORS = ["#2B1B12", "#5A3A1E", "#C58B3C", "#F2D16B", "#D84315", "#9E9E9E", "#3F51B5", "#E91E63"]
HAT_STYLES = ["cap", "beanie", "tophat", "cowboy", "chef", "hardhat", "crown"]             # + "none"
HAT_COLORS = ["#FF5252", "#2979FF", "#FFD600", "#00C853", "#7C4DFF", "#FF9100", "#FFFFFF", "#37474F"]
GLASSES = ["none", "round", "sun"]
EYES = ["dots", "round", "lashes", "tired"]
SIZES = [0.86, 1.0, 1.12]
OUTFITS = ["none", "bowtie", "scarf", "backpack", "cape", "apron"]
M_NAMES = ["Nico", "Tito", "Beto", "Pepe", "Mateo", "Hugo", "Kiko", "Omar", "Teo", "Ramón", "Iván", "Bruno", "Leo", "Otto", "Fito", "Raúl", "Saúl", "Gael", "Marco", "Rey",
           "Dino", "Axel", "Chino", "Mario", "Joel", "Elio", "Rafa", "Toño", "Quique", "Dani"]
F_NAMES = ["Lola", "Mia", "Rita", "Luna", "Coco", "Sol", "Ana", "Nora", "Lia", "Zoe", "Jade", "Pilar", "Gala", "Maya", "Yaya", "Cleo", "Bea", "Vera", "Alma", "Inés",
           "Tina", "Lupe", "Nena", "Fefa", "Pau", "Rosi", "Mari", "Susi", "Eva", "Noa"]
NAMES = M_NAMES + F_NAMES
# voces edge-tts en espanol (gratis). 'kind' decide el tono (pitch) y la velocidad
MALE = ["es-MX-JorgeNeural", "es-ES-AlvaroNeural", "es-CO-GonzaloNeural", "es-AR-TomasNeural", "es-US-AlonsoNeural", "es-CL-LorenzoNeural", "es-PE-AlexNeural",
        "es-VE-SebastianNeural", "es-DO-EmilioNeural", "es-CU-ManuelNeural", "es-UY-MateoNeural", "es-PA-RobertoNeural", "es-GT-AndresNeural", "es-EC-LuisNeural"]
FEMALE = ["es-MX-DaliaNeural", "es-ES-ElviraNeural", "es-CO-SalomeNeural", "es-AR-ElenaNeural", "es-US-PalomaNeural", "es-CL-CatalinaNeural", "es-PE-CamilaNeural",
          "es-VE-PaolaNeural", "es-DO-RamonaNeural", "es-UY-ValentinaNeural", "es-CU-BelkysNeural", "es-PA-MargaritaNeural", "es-ES-XimenaNeural"]
KINDS = {  # tipo -> (genero, pitch, rate)
    "hombre": ("M", "+0Hz", "+8%"), "mujer": ("F", "+0Hz", "+8%"), "niño": ("M", "+38Hz", "+10%"), "niña": ("F", "+32Hz", "+10%"),
    "abuelo": ("M", "-14Hz", "-6%"), "abuela": ("F", "-10Hz", "-6%"), "robot": ("M", "-28Hz", "+0%"), "grave": ("M", "-18Hz", "+4%"),
}
WEIGHTS = {1: 0.12, 2: 0.38, 3: 0.34, 4: 0.16}


def _sig(c):
    return "|".join(str(c[k]) for k in ("skin", "shirt", "hair", "hat", "glasses", "eyes", "size", "outfit"))


def appearance_count():
    hair = len(HAIR_STYLES) * len(HAIR_COLORS) + 1
    hat = len(HAT_STYLES) * len(HAT_COLORS) + 1
    return len(SKINS) * len(SHIRTS) * hair * hat * len(GLASSES) * len(EYES) * len(SIZES) * len(OUTFITS)


def voice_count():
    return (len(MALE) + len(FEMALE)) * len(KINDS)


def stats():
    """Numeros reales del pool: variaciones por personaje y repartos posibles (1 a 4 personajes, con nombre y voz)."""
    A, N, V = appearance_count(), len(NAMES), voice_count()
    per = A * N * V
    from math import comb
    cast_k = {k: comb(per, k) for k in (1, 2, 3, 4)}
    return dict(skins=len(SKINS), shirts=len(SHIRTS), hair=len(HAIR_STYLES) * len(HAIR_COLORS) + 1, hats=len(HAT_STYLES) * len(HAT_COLORS) + 1, glasses=len(GLASSES),
                eyes=len(EYES), sizes=len(SIZES), outfits=len(OUTFITS), names=N, voices=len(MALE) + len(FEMALE), voice_kinds=len(KINDS),
                appearances=A, characters_with_name_voice=per, casts={k: v for k, v in cast_k.items()}, casts_total=sum(cast_k.values()))


def _character(rng, name, kind, used_voices, narrator_voice):
    g, pitch, rate = KINDS[kind]
    pool = [v for v in (MALE if g == "M" else FEMALE) if v not in used_voices and v != narrator_voice] or (MALE if g == "M" else FEMALE)
    voice = rng.choice(pool)
    hair = "none" if rng.random() < 0.12 else rng.choice(HAIR_STYLES) + ":" + rng.choice(HAIR_COLORS)
    hat = "none" if rng.random() < 0.55 else rng.choice(HAT_STYLES) + ":" + rng.choice(HAT_COLORS)
    size = rng.choice(SIZES)
    if kind in ("niño", "niña"):
        size = SIZES[0]
    c = dict(name=name, kind=kind, skin=rng.choice(SKINS), shirt=rng.choice(SHIRTS), hair=hair, hat=hat, glasses=rng.choice(GLASSES), eyes=rng.choice(EYES), size=size,
             outfit=rng.choice(OUTFITS), voice=dict(voice=voice, pitch=pitch, rate=rate))
    if kind in ("robot",):
        c.update(skin="#CFD8DC", hair="none", eyes="round", hat=("none" if rng.random() < .6 else "hardhat:#FFD600"))
    return c


def describe(c):
    """Descripcion corta en espanol (para el guionista) y en ingles (look_en, para los prompts)."""
    es = {"hombre": "hombre", "mujer": "mujer", "niño": "niño", "niña": "niña", "abuelo": "abuelo", "abuela": "abuela", "robot": "robot", "grave": "señor"}[c["kind"]]
    bits = [es]
    h = c["hat"].split(":")[0]
    if h != "none":
        bits.append({"cap": "con gorra", "beanie": "con gorro", "tophat": "con sombrero de copa", "cowboy": "con sombrero vaquero", "chef": "con gorro de chef", "hardhat": "con casco", "crown": "con corona"}[h])
    if c["glasses"] != "none":
        bits.append("con lentes")
    return " ".join(bits)


def make_cast(rng, recent_sigs=(), recent_names=(), narrator_voice="", n=None, series="", kinds=None):
    """Reparto aleatorio de 1 a 4 personajes. Devuelve lista de dicts con name, apariencia, voz (y look_en para los prompts)."""
    if n is None:
        n = rng.choices(list(WEIGHTS), weights=list(WEIGHTS.values()))[0]
    recent_sigs, recent_names = set(recent_sigs), set(recent_names)
    kinds_fixed = kinds
    if kinds_fixed:
        n = len(kinds_fixed)
    for _ in range(20):
        kinds = list(kinds_fixed) if kinds_fixed else [rng.choices(list(KINDS), weights=[5, 5, 2, 2, 1, 1, 1, 1])[0] for _ in range(n)]
        names = []
        for kd in kinds:
            pool = [x for x in (M_NAMES if KINDS[kd][0] == "M" else F_NAMES) if x not in recent_names and x not in names] or [x for x in NAMES if x not in names]
            names.append(rng.choice(pool))
        used, cast = set(), []
        for nm, kd in zip(names, kinds):
            c = _character(rng, nm, kd, used, narrator_voice)
            used.add(c["voice"]["voice"]); cast.append(c)
        if not any(_sig(c) in recent_sigs for c in cast):
            break
    for c in cast:
        c["desc_es"] = describe(c)
        c["look_en"] = "a cute simple cartoon character with a big round head, dot eyes, egg-shaped body and stick legs" + (
            "" if c["hat"] == "none" else ", wearing a " + c["hat"].split(":")[0]) + ("" if c["glasses"] == "none" else ", glasses")
        c["sig"] = _sig(c)
    return cast


def var_tuple(c):
    """Tupla hashable para el cache de sprites."""
    hs, hc = (c["hair"].split(":") + ["#000"])[:2] if c["hair"] != "none" else ("none", "")
    ts, tc = (c["hat"].split(":") + ["#000"])[:2] if c["hat"] != "none" else ("none", "")
    return (hs, hc, ts, tc, c["glasses"], c["eyes"], c["outfit"])
