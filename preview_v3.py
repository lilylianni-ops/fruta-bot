"""Short de muestra v3: lo que dice la narracion SE VE (objeto en las manos + accion), mundo abierto (combo), todo local y gratis.
Dos etapas en procesos separados para no agotar la memoria (SD ~7 GB):
  python3 preview_v3.py images [carpeta]   -> genera imagenes con comprobacion CLIP (reintento unico)
  python3 preview_v3.py render [carpeta]   -> anima, monta y guarda sample_short_v3.mp4"""
import sys, json, shutil, time
from pathlib import Path
import prompts, aiclips, video, variety
from store import cfg

STAGE = sys.argv[1] if len(sys.argv) > 1 else "images"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else Path(__file__).parent.parent / "preview").resolve()
COMBO = {"style": "pixar3d", "world": "pirate", "plot": "treasure", "palette": "tropic", "camera": "hero", "music": "island",
         "seed": 424242, "guests": ["coco", "banana"]}
# (narracion, beat, escena EN, props EN, accion EN, palabras clave ES, setting EN, quien, emoji)
SCENES = [
    ("¡Piña encontró el mapa del tesoro!", "tense", "Pina finds a treasure map on the beach and cheers",
     ["an old treasure map"], "jumping with joy", ["mapa"], "sunny pirate beach with palm trees", ["Piña"], "🗺️"),
    ("Mango corre con un cofre dorado.", "action", "Mango runs along the beach carrying a chest",
     ["a golden treasure chest"], "running fast", ["cofre", "corre"], "sunny pirate beach with a wooden ship in the bay", ["Mango"], "🏃"),
    ("Fresa se columpia de una cuerda gruesa.", "action", "Fresa swings across a jungle gap on a rope",
     ["a thick rope"], "swinging through the air", ["cuerda", "columpia"], "bright colorful tropical jungle with giant flowers", ["Fresa"], "🪢"),
    ("Doña Sandía levanta su espada de madera.", "action", "Dona Sandia raises a sword on the pirate ship deck",
     ["a big wooden sword"], "swinging the sword above her head", ["espada", "levanta"], "pirate ship deck with sails and turquoise sea", ["Doña Sandía"], "⚔️"),
    ("Mango levanta una antorcha en la cueva.", "tense", "Mango explores a colorful cave lit by a torch",
     ["a lit torch"], "raising the torch high", ["antorcha", "levanta"], "colorful crystal cave with warm light", ["Mango"], "🔥"),
    ("Piña lanza un coco gigante.", "action", "Pina throws a coconut at a wooden target",
     ["a giant coconut"], "throwing it with both arms", ["coco", "lanza"], "tropical beach with a wooden target and palm trees", ["Piña"], "🥥"),
    ("¡Abrieron el cofre con la llave dorada!", "impact", "Pina and Mango open the chest with a key, gold coins and confetti burst out",
     ["a golden key", "an open treasure chest"], "opening the chest together", ["llave", "cofre", "abrieron"], "sunny cave full of treasure", ["Piña", "Mango"], "💰"),
]
EPISODE = {"n": 997, "title": "Piña y el mapa del tesoro 🗺️", "hook": SCENES[0][0], "narration": [s[0] for s in SCENES],
           "beats": [s[1] for s in SCENES], "emojis": [s[8] for s in SCENES], "keywords": [s[5] for s in SCENES], "combo": COMBO,
           "question": "¿Qué habrá dentro del cofre?"}


def raw(i):
    s = SCENES[i]
    return {"prompt": s[2], "props": s[3], "action": s[4], "keywords": s[5], "setting": s[6], "who": s[7], "beat": s[1]}


def images(work):
    import localimg
    scores = work / "scores.json"
    sc = json.loads(scores.read_text()) if scores.exists() else {}
    t0 = time.time()
    for i in range(len(SCENES)):
        png = work / f"img{i}.png"
        if png.exists() and str(i) in sc:
            continue
        short = prompts.build_short(raw(i), i, COMBO)
        (work / f"prompt{i}.txt").write_text(short, encoding="utf-8")
        how, s = localimg.generate_checked(short, prompts.SHORT_NEG, png, seed=COMBO["seed"] + i * 11, props=SCENES[i][3], action=SCENES[i][4])
        sc[str(i)] = s
        scores.write_text(json.dumps(sc))
        print(f"imagen {i + 1}/{len(SCENES)} ({how}) clip-score={s} t={time.time() - t0:.0f}s", flush=True)
        localimg.unload() if i % 3 == 2 else None


def render(work, out):
    c = dict(cfg())
    clips = []
    t0 = time.time()
    for i, s in enumerate(SCENES):
        mp4 = work / "clips" / f"clip{i + 1}.mp4"
        secs = round(max(3.4, 0.9 + len(s[0].split()) / 2.6) + (3.6 if i == len(SCENES) - 1 else 0), 1)
        if not mp4.exists():
            aiclips._clip_from_image(work / f"img{i}.png", mp4, secs=secs, idx=i, beat=s[1], context=s[6] + " " + s[2])
        clips.append(mp4)
        print(f"clip {i + 1} animado ({s[1]}, {secs}s) t={time.time() - t0:.0f}s", flush=True)
    final, secs = video.render_episode(EPISODE, clips, work, c)
    shutil.copy2(final, out / "sample_short_v3.mp4")
    print(f"listo: {out / 'sample_short_v3.mp4'} ({secs:.1f} s) total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    work = OUT / "work_v3"
    (work / "clips").mkdir(parents=True, exist_ok=True)
    images(work) if STAGE == "images" else render(work, OUT)
