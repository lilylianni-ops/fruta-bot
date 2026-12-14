"""Short de muestra v2: imágenes IA LOCALES (SD en CPU, gratis y sin claves) + animación 2.5D + montaje dinámico.
No usa claves, ni YouTube, ni servicios de pago.  Uso: python3 preview_v2.py [carpeta_salida] [--images-only]"""
import sys, shutil, time
from pathlib import Path
import prompts, aiclips, video, localimg
from store import cfg

args = [a for a in sys.argv[1:] if not a.startswith("--")]
OUT = Path(args[0] if args else Path(__file__).parent.parent / "preview").resolve()
IMAGES_ONLY = "--images-only" in sys.argv

SCENES = [
    ("¡Piña descubrió que Mango robó el mapa!", "tense", "Pina, furious, holds a burning treasure map in her hand while Mango sneaks away behind her",
     "dutch angle medium shot", "rainy neon-lit Caribbean city street at night", ["Piña", "Mango"], "😡"),
    ("Mango corrió entre las cajas del mercado.", "action", "Mango sprints through a crowded night market, crates and fruit flying everywhere",
     "low-angle wide shot", "crowded night market during a heist, lanterns", ["Mango"], "🏃"),
    ("Piña saltó los techos rugiendo de furia.", "action", "Pina leaps across rooftops in a fury, her leaf crown whipping in the wind",
     "low-angle wide shot, motion blur", "rooftops of a colorful Caribbean town at dusk", ["Piña"], "💥"),
    ("¡Boom! El puente se partió sobre la lava.", "impact", "Fresa clings to a snapping rope bridge, planks exploding into the air",
     "extreme close-up at the moment of impact", "erupting volcano with flowing lava and embers", ["Fresa"], "😱"),
    ("Mango extendió la mano para salvarla.", "tense", "Mango reaches out his hand toward Fresa, determined and sweating",
     "over-the-shoulder shot", "erupting volcano with flowing lava and embers", ["Mango", "Fresa"], "🤝"),
    ("Doña Sandía llegó en moto, derrapando.", "action", "Dona Sandia skids to a stop on a motorbike, dust and rocks flying",
     "low-angle wide shot", "dense tropical jungle with shafts of light", ["Doña Sandía"], "🏍️"),
    ("Pero el mapa llevaba a una trampa mortal.", "impact", "Pina screams in terror as a giant boulder rolls toward her, motion blur",
     "low-angle wide shot", "cave with glowing blue crystals", ["Piña"], "😨"),
]
EPISODE = {
    "n": 998, "title": "Mango robó el mapa del volcán 🌋", "hook": SCENES[0][0],
    "narration": [s[0] for s in SCENES], "beats": [s[1] for s in SCENES], "emojis": [s[6] for s in SCENES],
    "question": "¿Quién merece el mapa, Mango o Piña?",
}


def main():
    c = dict(cfg())
    OUT.mkdir(parents=True, exist_ok=True)
    work = OUT / "work_v2"
    (work / "clips").mkdir(parents=True, exist_ok=True)
    clips = []
    t0 = time.time()
    for i, (line, beat, scene, cam, setting, who, _em) in enumerate(SCENES):
        raw = {"prompt": scene, "camera": cam, "setting": setting, "who": who, "beat": beat}
        png = work / f"img{i}.png"
        if not png.exists():
            how = aiclips._gen_local(prompts.build_short(raw, i), png, seed=900 + i)
            print(f"imagen {i + 1}/{len(SCENES)} ({how}) t={time.time() - t0:.0f}s", flush=True)
        if IMAGES_ONLY:
            continue
        mp4 = work / "clips" / f"clip{i + 1}.mp4"
        secs = round(max(3.4, 0.9 + len(line.split()) / 2.6) + (3.6 if i == len(SCENES) - 1 else 0), 1)
        aiclips._clip_from_image(png, mp4, secs=secs, idx=i, beat=beat, context=setting + " " + scene)
        clips.append(mp4)
        print(f"clip {i + 1} animado ({beat}, {secs}s) t={time.time() - t0:.0f}s", flush=True)
    if IMAGES_ONLY:
        return
    final, secs = video.render_episode(EPISODE, clips, work, c)
    shutil.copy2(final, OUT / "sample_short_v2.mp4")
    print(f"listo: {OUT / 'sample_short_v2.mp4'} ({secs:.1f} s) total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
