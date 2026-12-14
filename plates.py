"""Biblioteca de fondos FOTORREALISTAS por lugar (82 lugares: dia y noche), generados gratis con el Stable Diffusion local (CPU)
y guardados en data/plates (el workflow los cachea). Se construye poco a poco entre vueltas; si falta una placa, la escena usa el
fondo procedural de cutout_bg. Los personajes cutout se dibujan encima (parallax, zoom lento, tinte de luz)."""
import os, time, random
from pathlib import Path
import cv2, numpy as np
from store import DATA, jload, jsave

PLATES = DATA / "plates"

# id, etiqueta, mundo procedural de respaldo (cutout_bg), descripcion EN, interior?, tiene version de noche?
PLACES = [
    ("street", "calle con tiendas", "street", "a sunny city street with colorful small shops, sidewalk and trees", 0, 1),
    ("park", "parque", "park", "a green city park with trees, a path and a bench", 0, 1),
    ("beach", "playa", "beach", "a tropical beach with palm trees, white sand and turquoise sea", 0, 1),
    ("forest", "bosque", "forest", "a forest with tall trees and a dirt trail, sunlight through the leaves", 0, 1),
    ("mountain_trail", "sendero de montaña", "mountain", "a mountain hiking trail with rocks and a view of the valley", 0, 1),
    ("farm", "granja", "farm", "a farm with a red barn, green fields and a wooden fence", 0, 1),
    ("market", "mercado al aire libre", "fair", "a lively outdoor fruit and vegetable market with colorful stalls and awnings", 0, 1),
    ("harbor", "puerto con barcos", "harbor", "a small harbor with wooden docks and fishing boats", 0, 1),
    ("playground", "parque infantil", "park", "a children playground with swings and a slide", 0, 1),
    ("plaza", "plaza del pueblo", "city", "a charming town square with a fountain and old buildings", 0, 1),
    ("bridge", "puente sobre un río", "city", "a stone bridge over a calm river with trees on the banks", 0, 1),
    ("lake", "lago", "pond", "a calm lake with a small wooden pier and mountains in the distance", 0, 1),
    ("canyon", "cañón del desierto", "canyon", "a desert canyon with red rocks and a clear sky", 0, 1),
    ("meadow", "pradera con flores", "meadow", "a green meadow with wildflowers and rolling hills", 0, 1),
    ("garden", "jardín", "park", "a beautiful backyard garden with flowers, grass and a small greenhouse", 0, 1),
    ("rooftop", "azotea de la ciudad", "city", "a city rooftop with a view over buildings and the skyline", 0, 1),
    ("train_station", "estación de tren", "station", "a train station platform with a train and a big clock", 0, 1),
    ("airport_field", "pista de aeropuerto", "airfield", "a small airfield runway with a hangar and a little plane", 0, 1),
    ("camping", "campamento", "forest", "a camping site with a tent and a campfire ring near pine trees", 0, 1),
    ("snow_village", "pueblo nevado", "arctic", "a snowy village with cozy wooden houses and pine trees", 0, 1),
    ("river", "orilla de un río", "pond", "a river bank with smooth stones, reeds and clear water", 0, 1),
    ("fairground", "feria con juegos", "fair", "a fun fairground with a ferris wheel and colorful game booths", 0, 1),
    ("neighborhood", "barrio con casas", "street", "a quiet suburban neighborhood street with houses and front lawns", 0, 1),
    ("highway", "carretera", "street", "an open country road with fields on both sides", 0, 1),
    ("waterfall", "cascada", "jungle", "a waterfall in a lush green forest with a pool of water", 0, 1),
    ("jungle", "selva", "jungle", "a lush tropical jungle with big leaves and vines", 0, 1),
    ("savanna", "sabana", "savanna", "an african savanna with acacia trees and golden grass", 0, 1),
    ("lighthouse", "faro en un acantilado", "beach", "a white lighthouse on a grassy cliff above the sea", 0, 1),
    ("school_yard", "patio de la escuela", "park", "a school yard with a basketball court and a school building", 0, 1),
    ("zoo", "zoológico", "savanna", "a zoo path with green bushes, trees and a wooden sign", 0, 1),
    ("kitchen", "cocina", "kitchen", "a bright cozy home kitchen with wooden cabinets, a table and a window", 1, 1),
    ("workshop", "taller", "workshop", "an inventor workshop with a wooden workbench, tools on the wall and shelves", 1, 1),
    ("classroom", "salón de clases", "museum", "a school classroom with a chalkboard, desks and big windows", 1, 0),
    ("library", "biblioteca", "museum", "a big library with tall wooden bookshelves and warm lamps", 1, 0),
    ("living_room", "sala de la casa", "kitchen", "a cozy living room with a sofa, a rug and a window", 1, 1),
    ("bedroom", "cuarto", "kitchen", "a tidy kid bedroom with a bed, a desk and toys", 1, 1),
    ("garage", "garaje", "workshop", "a home garage with a workbench, boxes and a bicycle", 1, 1),
    ("laboratory", "laboratorio", "lab", "a bright science laboratory with benches, glass flasks and equipment", 1, 1),
    ("museum", "museo", "museum", "a spacious museum hall with display cases and high ceilings", 1, 0),
    ("supermarket", "supermercado", "museum", "a colorful supermarket aisle with shelves full of products", 1, 0),
    ("bakery", "panadería", "kitchen", "a warm bakery with fresh bread on wooden shelves and a counter", 1, 0),
    ("cafe", "cafetería", "kitchen", "a cozy cafe with small tables, a counter and plants", 1, 1),
    ("toy_shop", "juguetería", "museum", "a colorful toy shop with shelves full of toys", 1, 0),
    ("gym", "gimnasio", "museum", "a school gymnasium with a wooden floor and basketball hoops", 1, 0),
    ("attic", "ático", "workshop", "a cozy attic with wooden beams, old boxes and a small round window", 1, 1),
    ("barn", "establo", "farm", "the inside of a rustic barn with hay bales and wooden beams", 1, 0),
    ("office", "oficina", "museum", "a modern office with desks, computers and big windows", 1, 0),
    ("restaurant", "restaurante", "kitchen", "a friendly restaurant dining room with tables and warm lights", 1, 1),
    ("moon_surface", "superficie lunar", "moon", "the gray surface of the moon with craters, the earth and stars in the black sky", 0, 0),
    ("mars_surface", "Marte", "mars", "the red desert surface of mars with rocks and a dusty orange sky", 0, 0),
    ("space_station", "estación espacial", "station", "the inside of a clean futuristic space station with round windows showing earth", 1, 0),
    ("orbit_earth", "órbita terrestre", "orbit", "planet earth seen from orbit with a glowing blue atmosphere and stars", 0, 0),
    ("launch_site", "base de lanzamiento", "airfield", "a rocket launch site with a tall rocket on the pad and a clear sky", 0, 1),
    ("observatory", "observatorio", "lab", "an observatory room with a big telescope and a round dome ceiling", 1, 1),
]
NEG = "people, person, human, face, hands, text, letters, watermark, logo, cartoon, drawing, blurry, deformed, nsfw, nude"

CATALOG = {}
for _id, _lab, _world, _desc, _ind, _night in PLACES:
    CATALOG[_id] = dict(id=_id, place=_id, label=_lab, world=_world, indoor=bool(_ind), night=False,
                        prompt=f"photograph of {_desc}, no people, empty scene, wide shot, natural daylight, realistic, sharp focus, vertical composition, high detail")
    if _night:
        CATALOG[_id + "_night"] = dict(id=_id + "_night", place=_id, label=_lab + " de noche", world=_world, indoor=bool(_ind), night=True,
                                       prompt=f"photograph of {_desc}, at blue hour dusk, no people, empty scene, wide shot, bright glowing warm lights and lit windows, cool blue sky, realistic, sharp focus, vertical composition, high detail")
IDS = list(CATALOG)
SPACE_IDS = {"moon_surface", "mars_surface", "space_station", "orbit_earth", "launch_site", "observatory", "observatory_night", "launch_site_night", "desert"}
_mem = {}


def get(loc):
    return CATALOG.get(str(loc or "").strip().lower())


def path(loc):
    return PLATES / f"{loc}.jpg"


def have(loc):
    p = path(loc)
    return get(loc) is not None and p.exists() and p.stat().st_size > 5000


def is_night(loc):
    c = get(loc)
    return bool(c and c["night"])


def ids_for(series):
    """Lugares permitidos por serie: espacio_curioso usa los espaciales + unos terrestres; las demas, solo terrestres."""
    if series == "espacio_curioso":
        return [i for i in IDS if i in SPACE_IDS or CATALOG[i]["place"] in ("canyon", "mountain_trail", "lake", "beach", "meadow", "rooftop")]
    return [i for i in IDS if CATALOG[i]["place"] not in ("moon_surface", "mars_surface", "space_station", "orbit_earth", "launch_site")]


def menu(series=None):
    """Lista compacta para el prompt del guionista."""
    return ", ".join(ids_for(series))


def load(loc, w, h):
    """Placa redimensionada para cubrir w x h (BGR, con cache)."""
    k = (loc, w, h)
    if k not in _mem:
        im = cv2.imread(str(path(loc)))
        s = max(w / im.shape[1], h / im.shape[0])
        im = cv2.resize(im, (int(im.shape[1] * s) + 1, int(im.shape[0] * s) + 1), interpolation=cv2.INTER_CUBIC)
        g = float(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).mean())      # exposicion automatica: las placas nocturnas no deben quedar negras
        if g < 75:
            im = cv2.convertScaleAbs(im, alpha=min(3.2, 80.0 / max(g, 8.0)), beta=8)
        blur = cv2.GaussianBlur(im, (0, 0), 1.2)
        _mem[k] = cv2.addWeighted(im, 1.35, blur, -0.35, 0)
    return _mem[k]


def repair(locs, rng, recent=(), n=None, allowed=None):
    """Normaliza las ubicaciones del guion: ids validos, cambio de lugar cada 2-4 escenas, minimo 3 lugares, evitando los usados hace poco."""
    n = n or len(locs)
    allowed = list(allowed or IDS)
    out = []
    for x in list(locs)[:n] + [None] * max(0, n - len(locs)):
        x = str(x or "").strip().lower().replace(" ", "_")
        if x not in allowed:
            base = x.replace("_night", "")
            x = base if base in allowed else None
        out.append(x)
    recent = set(recent)

    def pick(avoid):
        pool = [i for i in allowed if i not in avoid and i not in recent and CATALOG[i]["place"] not in {CATALOG[a]["place"] for a in avoid if a in CATALOG}]
        return rng.choice(pool or [i for i in allowed if i not in avoid])

    for i in range(n):
        if out[i] is None:
            out[i] = out[i - 1] if i else pick(set())
    # tramos de maximo 4 escenas: al pasarse, el lugar nuevo ocupa las siguientes 3 escenas
    i, run = 1, 1
    while i < n:
        run = run + 1 if out[i] == out[i - 1] else 1
        if run > 4:
            new = pick({out[i - 1]})
            for j in range(i, min(i + 3, n)):
                out[j] = new
            run = len(range(i, min(i + 3, n)))
            i += run
            continue
        i += 1
    # sin tramos sueltos de 1 escena entre dos lugares (evita parpadeo)
    for i in range(1, n - 1):
        if out[i] != out[i - 1] and out[i] != out[i + 1] and out[i - 1] == out[i + 1]:
            out[i] = out[i - 1]
    # al menos 3 lugares distintos
    k = 0
    while len(set(out)) < 3 and k < 6:
        j = rng.randrange(n // 3, n)
        out[j:j + 3] = [pick(set(out))] * len(out[j:j + 3]); k += 1
    return out


# ---------- generacion de placas (SD local, gratis) ----------
def _gen(loc, seed=0):
    import localimg
    PLATES.mkdir(parents=True, exist_ok=True)
    tmp = PLATES / f"{loc}.png"
    c = CATALOG[loc]
    base = seed or (__import__("zlib").crc32(loc.encode()) % 100000)
    for k in range(2):                      # el filtro de seguridad de SD a veces devuelve una imagen negra: se reintenta con otra semilla
        localimg.generate(c["prompt"], NEG, tmp, seed=base + 777 * k, w=448, h=784, steps=6, guidance=2.0, tries=1, check=False)
        im = cv2.imread(str(tmp))
        if im is not None and float(im.mean()) > 14:
            cv2.imwrite(str(path(loc)), im, [cv2.IMWRITE_JPEG_QUALITY, 90])
            tmp.unlink(missing_ok=True)
            return
    tmp.unlink(missing_ok=True)
    base_ = CATALOG[loc]["place"]
    if CATALOG[loc]["night"] and have(base_):         # respaldo: la placa de noche se saca de la de dia (oscurece + tinte azul + viñeta)
        d = cv2.imread(str(path(base_))).astype("float32")
        d = d * 0.55
        d[..., 0] *= 1.35; d[..., 2] *= 0.8
        hh, ww = d.shape[:2]
        yy, xx = np.mgrid[0:hh, 0:ww].astype("float32")
        v = np.clip(1.15 - (((xx - ww / 2) / ww) ** 2 + ((yy - hh / 2) / hh) ** 2) * 1.6, 0.5, 1.0)[..., None]
        cv2.imwrite(str(path(loc)), np.clip(d * v + 6, 0, 255).astype("uint8"), [cv2.IMWRITE_JPEG_QUALITY, 90])
        return
    (PLATES / f"{loc}.skip").write_text("x")
    raise RuntimeError("placa demasiado oscura/vacia tras 2 intentos")


def ensure(locs, max_new=4, deadline=None):
    """Genera las placas que falten (maximo max_new, sin pasar de 'deadline' = time.time() limite). Devuelve cuantas creo."""
    import localimg
    if not localimg.available():
        return 0
    made = 0
    for loc in dict.fromkeys(l for l in locs if get(l) and not have(l)):
        if made >= max_new or (deadline and time.time() > deadline):
            break
        t = time.time()
        try:
            _gen(loc)
            made += 1
            print(f"[plates] {loc} listo ({time.time() - t:.0f}s)", flush=True)
        except Exception as ex:
            print(f"[plates] {loc} fallo: {str(ex)[:160]}", flush=True)
            break
    return made


def tick(deadline, wanted=()):
    """Una pasada del bot: primero las placas que piden los episodios en curso, luego el resto del catalogo (hasta 80+)."""
    todo = [l for l in IDS if not have(l) and not (PLATES / f"{l}.skip").exists()]
    if not todo:
        return
    first = [l for l in wanted if l in todo]
    rest = [l for l in todo if l not in first]
    random.Random(7).shuffle(rest)
    n = ensure(first + rest, max_new=12, deadline=deadline)
    have_n = len([l for l in IDS if have(l)])
    print(f"[plates] biblioteca: {have_n}/{len(IDS)} (nuevas esta vuelta: {n})", flush=True)
    try:
        import localimg
        localimg.unload()
    except Exception:
        pass


CROWD_PLACES = {"market", "plaza", "fairground", "school_yard", "playground", "street", "zoo", "beach", "gym", "classroom", "museum", "supermarket", "cafe",
                "restaurant", "train_station", "park", "harbor", "bakery", "toy_shop", "office", "launch_site"}


def assign_crowds(locs, beats, rng, video_prob=0.4):
    """En algunos videos (40%), 1 a 3 escenas muestran multitud de 8-30 titeres chicos reaccionando (donde la historia lo pide:
    lugares publicos o momento de impacto). Devuelve una lista de dicts {n, mode} o None por escena."""
    out = [None] * len(locs)
    if rng.random() > video_prob:
        return out
    cand = [i for i, l in enumerate(locs) if (CATALOG.get(l) or {}).get("place") in CROWD_PLACES or (i < len(beats) and beats[i] == "impact")]
    rng.shuffle(cand)
    chosen = []
    for i in cand:
        if all(abs(i - j) > 2 for j in chosen) and i > 0:
            chosen.append(i)
        if len(chosen) >= rng.randint(1, 3):
            break
    for i in chosen:
        b = beats[i] if i < len(beats) else ""
        mode = rng.choice(["cheer", "jump", "gasp"]) if b == "impact" else rng.choice(["cheer", "gasp", "run", "jump"])
        out[i] = {"n": rng.randint(8, 30), "mode": mode}
    return out
