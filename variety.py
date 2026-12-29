"""Mundo abierto: catalogo de variedad (estilo x mundo x trama x luz/clima x vehiculo x camara x musica = millones de combinaciones)
+ historial (data/history.json) para que NINGUNA combinacion ni trama se repita. Todo gratis y local.
Look: hiperrealista tipo "mundo abierto de videojuego" (ciudad soleada estilo Miami, playas, neones, carreteras, muelles, pantanos),
personajes de fruta fotorrealistas con brazos, manos y piernas pequenos. Contenido INFANTIL y para toda la familia:
sin armas, robos, violencia, sangre ni terror (carreras, tesoros, rescates, deportes, festivales, viajes, misterios amables)."""
import random, time
from store import DATA, jload, jsave

HISTORY = DATA / "history.json"

STYLES = [  # id, nombre, fragmento para el generador de imagen (ingles)
    ("cine35", "pelicula 35 mm", "photorealistic cinematic film still, 35mm lens, ultra detailed"),
    ("photo4k", "foto 4K natural", "ultra realistic 4k photograph, shot on a full-frame camera, natural light"),
    ("openworld", "captura de videojuego mundo abierto", "hyperrealistic open world video game screenshot, ray tracing, ultra detailed"),
    ("anamorph", "lente anamorfico", "anamorphic lens cinematic still, soft lens flare, shallow depth of field"),
    ("commercial", "foto publicitaria", "glossy commercial advertising photograph, crisp and vibrant, studio quality"),
    ("film90", "pelicula analogica", "analog film photograph, kodak portra colors, fine grain, warm nostalgic look"),
    ("action", "camara de accion", "action camera wide shot, sharp and dynamic, natural colors"),
    ("travel", "foto de viaje", "professional travel magazine photograph, vibrant realistic colors"),
    ("sports", "foto deportiva", "sports broadcast photograph, fast shutter, crisp motion, stadium lighting"),
    ("drone", "foto de dron", "high quality drone photograph, wide scene, ultra sharp"),
    ("instant", "foto instantanea", "polaroid instant photograph look, slightly faded, warm nostalgic tones"),
    ("hdr", "foto HDR vibrante", "vibrant hdr photograph, punchy saturated colors, ultra detailed"),
    ("storybook", "ilustracion de cuento", "storybook illustration style, soft painterly textures, whimsical and warm"),
    ("timelapse", "foto de lapso de tiempo", "timelapse photograph with light trails, dynamic sky, vivid colors"),
]
WORLDS = [  # id, nombre, ambiente (ingles), contexto de particulas
    ("miami", "avenida soleada estilo Miami", "sunny Miami-style city avenue with palm trees, pastel art deco buildings and parked convertibles", "dust"),
    ("boardwalk", "paseo maritimo de playa", "busy beach boardwalk with palm trees, ocean, volleyball nets and ice cream stands", "dust"),
    ("neon", "avenida de neones de noche", "festive neon-lit city avenue at night with colorful signs and string lights, wet reflective street", "rain"),
    ("highway", "carretera costera", "scenic coastal highway along the ocean with palm trees and a sunny sky", "dust"),
    ("rooftop", "terraza en azotea", "city rooftop terrace party with fairy lights, skyline and sunset sky", "dust"),
    ("marina", "marina y muelles", "sunny marina with wooden docks, white sailboats and seagulls", "dust"),
    ("swamp", "pantano con pasarela", "wooden boardwalk over a lush green swamp with friendly flamingos and herons", "dust"),
    ("fair", "feria y parque de diversiones", "bright amusement park with a ferris wheel, balloons and food stalls", "dust"),
    ("stadium", "estadio deportivo", "big sports stadium with green grass, cheering crowd and bright lights", "dust"),
    ("market", "mercado al aire libre", "colorful open air street market with fruit stands, awnings and bunting", "dust"),
    ("mountain", "camino de montana", "winding mountain road with pine forest, valley view and blue sky", "dust"),
    ("lighthouse", "faro en el puerto", "harbor with a red and white lighthouse, fishing boats and golden light", "dust"),
    ("desert", "ruta del desierto con restaurante", "desert road trip with a retro diner, cactus, red rocks and big sky", "dust"),
    ("resort", "isla turistica", "tropical island resort with pool, palm trees and turquoise water", "dust"),
    ("park", "gran parque de la ciudad", "large city park with a lake, tall trees, picnic tables and joggers far away", "dust"),
    ("pier", "muelle de pescadores", "sunny fishing pier with colorful boats, seagulls, crates and coiled ropes", "dust"),
    ("orchard", "huerto de frutas", "sunny fruit orchard with rows of leafy trees, wooden crates of fruit and a small barn", "dust"),
    ("lake", "orilla del lago", "calm lake shore with a wooden dock, pine trees, a small cabin and swans", "dust"),
    ("downtown", "centro de la ciudad", "bustling downtown with cozy cafes, bookstores, street performers and food carts", "dust"),
    ("airport", "aeropuerto pequeno", "small friendly airport with a propeller plane on the tarmac, control tower and luggage carts", "dust"),
    ("garden", "jardin botanico", "colorful botanical garden with exotic plants, a fountain, butterflies and stone paths", "dust"),
    ("mall", "centro comercial", "bright shopping mall interior with escalators, bright stores and a food court", "dust"),
]
PLOTS = [  # id, nombre, arco guia (espanol) para el LLM; todo apto para ninos
    ("race", "carrera amistosa", "reto -> preparar el vehiculo -> obstaculos graciosos -> ventaja inesperada -> final reñido y abrazo"),
    ("treasure", "busqueda del tesoro", "mapa -> pistas -> acertijo -> giro: el tesoro no es lo que parecia, es para compartir"),
    ("rescue", "rescate amable", "un amigo o mascota queda atrapado -> plan -> obstaculo -> rescate ingenioso -> celebracion"),
    ("sport", "partido o torneo", "entrenamiento -> nervios -> jugada loca -> remontada -> trofeo compartido"),
    ("festival", "preparar el festival", "falta algo para la fiesta -> buscar ayuda -> accidente cómico -> todos colaboran -> gran fiesta"),
    ("roadtrip", "viaje en carretera", "salida -> parada divertida -> imprevisto -> ayuda de un desconocido -> llegada con sorpresa"),
    ("mystery", "misterio amable", "algo desaparece (un pastel, una gorra) -> pistas -> sospechosos inocentes -> verdad inesperada"),
    ("friend", "ayudar a un amigo", "un amigo tiene un problema -> idea -> prueba fallida -> trabajo en equipo -> exito"),
    ("cooking", "concurso de cocina", "ingredientes -> caos en la cocina -> arreglo ingenioso -> juez sonriente"),
    ("talent", "show de talentos", "audicion -> nervios -> accidente -> espectaculo improvisado -> aplauso"),
    ("pet", "mascota perdida", "se pierde -> busqueda por varios lugares -> pista -> reencuentro"),
    ("build", "construir algo juntos", "idea -> piezas raras -> falla comica -> arreglo ingenioso -> resultado inesperado"),
    ("science", "experimento que sale mal", "hipotesis -> preparacion -> el experimento falla con humor -> plan B -> descubrimiento feliz"),
    ("band", "formar una banda", "cada uno trae un instrumento raro -> ensayo caotico -> pieza maestra improvisada -> primer concierto"),
    ("detective", "detective de barrio", "desaparece algo pequeno -> entrevistas comicas -> pista falsa -> verdad sencilla -> todo vuelve a la normalidad"),
    ("circus", "circo del barrio", "montar el show con lo que hay -> numero que no sale -> sorpresa del public -> gran final con acrobacias suaves"),
    ("garden", "huerto comunitario", "sembrar -> riego olvidado -> plaga de caracoles amables -> cosecha sorpresa -> fiesta de la cosecha"),
    ("camp", "primer campamento", "armar la tienda -> cena quemada -> cuento de terror amigable -> estrellas -> desayuno de campeon"),
    ("swap", "intercambio de objetos", "trueque con un amigo -> objeto equivocado -> cadena de intercambios -> objeto perfecto al final"),
]
PALETTES = [  # id, nombre, luz/clima (ingles); siempre vibrante y apto para todo publico
    ("sunset", "atardecer dorado", "golden hour sunset light, warm orange and pink sky, vibrant realistic colors"),
    ("noon", "mediodia soleado", "bright sunny noon, deep blue sky, vivid realistic colors"),
    ("bluehour", "hora azul", "blue hour dusk, glowing warm lights against a deep teal sky"),
    ("neon", "noche de neones", "festive night with colorful neon lights, magenta and cyan glow, vibrant"),
    ("sunrise", "amanecer rosado", "soft pink sunrise, gentle golden light, fresh morning air"),
    ("overcast", "nublado suave", "soft overcast light, rich natural colors, even exposure"),
    ("rain", "lluvia ligera con reflejos", "light warm rain, shiny reflections on the ground, colorful umbrellas, bright mood"),
    ("morning", "manana con neblina", "misty bright morning, soft sunbeams, dewy fresh colors"),
    ("tropical", "tarde tropical", "tropical afternoon, turquoise water, saturated warm sunlight"),
    ("rainbow", "despues de la lluvia con arcoiris", "after the rain, a big rainbow in the sky, glittering wet streets, vivid colors"),
    ("dusk", "crepusculo violeta", "violet dusk sky, deep purple and orange gradient, glowing street lights coming on"),
    ("candy", "tonos caramelo", "soft candy colors, pastel pink and mint, dreamy bright light"),
    ("storm", "cielo tormentoso lejano", "dramatic cloudy sky with distant lightning, moody but bright colors, wind in trees"),
    ("aurora", "cielo de aurora pastel", "soft pastel aurora borealis-like sky in pink and teal over a calm scene"),
]
VEHICLES = [  # id, nombre, fragmento
    ("convertible", "convertible", "a bright convertible car"), ("scooter", "scooter", "a colorful scooter"),
    ("bike", "bicicleta", "a bicycle"), ("speedboat", "lancha", "a small speedboat"),
    ("balloon", "globo aerostatico", "a hot air balloon"), ("truck", "camion de comida", "a colorful food truck"),
    ("kart", "kart", "a go kart"), ("golfcart", "carrito de golf", "a golf cart"),
    ("skate", "patineta", "a skateboard"), ("none", "a pie", "no vehicle, on foot"),
    ("kayak", "kayak", "a bright kayak"), ("rowboat", "bote de remos", "a small wooden rowboat"),
    ("horse", "caballo", "a friendly horse"), ("jetski", "moto de agua", "a jet ski"),
    ("unicycle", "monociclo", "a unicycle"), ("helicopter", "helicoptero pequeno", "a small friendly helicopter"),
]
CAMERAS = [  # id, nombre, indicacion (ingles); siempre muestran cuerpo y manos
    ("hero", "angulo bajo heroico", "low-angle heroic full-body shot, hands and props visible"),
    ("drone", "vista de dron", "high aerial drone view, whole scene visible"),
    ("shoulder", "sobre el hombro", "over-the-shoulder medium shot, hands visible"),
    ("side", "travelling lateral", "side tracking medium shot, full body in motion"),
    ("wide", "gran angular", "wide-angle full-body shot with deep background"),
    ("dutch", "plano inclinado", "slightly tilted medium shot, hands and props in frame"),
    ("topdown", "plano cenital", "top-down view of the characters and the props"),
    ("chase", "camara que sigue al personaje", "tracking shot behind the character, full body, motion blur on background"),
    ("fpv", "vista en primera persona", "first-person POV shot, hands and props in the foreground, dynamic"),
    ("worms", "plano desde el suelo", "low ground-level shot looking up, dramatic angle, full bodies visible"),
    ("pov", "desde los ojos del personaje", "point-of-view shot from the character's eyes, hands reaching into frame"),
    ("mirror", "reflejo en espejo o agua", "reflection shot, character seen in water or mirror, full scene visible"),
]
MUSICS = [  # id, nombre (la musica se sintetiza en music.py)
    ("marimba", "marimba alegre"), ("chip", "chiptune de aventura"), ("pizz", "cuerdas pizzicato traviesas"),
    ("flute", "flauta suave"), ("funk", "bajo funky comico"), ("island", "isla tropical"),
    ("march", "marcha heroica"), ("lullaby", "caja de musica"), ("disco", "disco veloz"), ("western", "guitarra del oeste comica"),
    ("reggae", "reggae suave tropical"), ("tango", "tango comico"), ("jazz", "jazz jugueton"),
    ("lofi", "lofi relajado"), ("surf", "surf rock alegre"), ("bossa", "bossanova suave"),
]
GUESTS = ["banana", "coco", "limon", "uva", "cereza", "kiwi", "papaya", "naranja",
          "fresa", "pina", "sandia", "aguacate"]
KEYS = ("style", "world", "plot", "palette", "vehicle", "camera", "music")
CATS = {"style": STYLES, "world": WORLDS, "plot": PLOTS, "palette": PALETTES, "vehicle": VEHICLES, "camera": CAMERAS, "music": MUSICS}
BAN = {"plot": 12, "world": 6, "style": 4, "palette": 4, "vehicle": 3, "camera": 3, "music": 4}


def _load():
    return jload(HISTORY, {"used": []})


def total_combinations():
    n = 1
    for cat in CATS.values():
        n *= len(cat)
    return n


def pick(seed=None, hist=None):
    """Elige una combinacion nueva: no repite la tupla completa y evita repetir los ultimos valores de cada categoria."""
    rng = random.Random(seed if seed is not None else time.time_ns())
    hist = hist if hist is not None else _load()
    used = [u for u in hist.get("used", []) if u.get("series", "frutas") == "frutas"]
    full = {tuple(u.get(k) for k in KEYS) for u in used}
    bans = {k: {u.get(k) for u in used[-n:]} for k, n in BAN.items()}
    for attempt in range(300):
        c = {}
        for k, cat in CATS.items():
            pool = [x for x in cat if x[0] not in bans[k]] if attempt < 200 else list(cat)
            c[k] = rng.choice(pool or list(cat))[0]
        if tuple(c[k] for k in KEYS) not in full:
            break
    c["seed"] = rng.randrange(10 ** 9)
    c["guests"] = rng.sample(GUESTS, 2)
    return c


def details(c):
    g = lambda cat, i: next((x for x in cat if x[0] == i), cat[0])
    return {k: g(cat, c.get(k)) for k, cat in CATS.items()}


def record(c, title="", hook="", n=0, day=None):
    """Guarda el combo usado en data/history.json (el workflow lo commitea)."""
    h = _load()
    h.setdefault("plans", {}); h.setdefault("topics", {})
    h["used"].append({**{k: c.get(k) for k in KEYS + ("seed",)}, "series": "frutas", "day": day or __import__("datetime").date.today().isoformat(),
                      "title": title, "hook": hook, "n": n, "ts": int(time.time())})
    h["used"] = h["used"][-2000:]
    jsave(HISTORY, h)
