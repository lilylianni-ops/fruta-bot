"""Solo imagenes (sin video): 6 stills hiperrealistas tipo mundo abierto, aptos para toda la familia, con objeto en las manos.
Uso: python3 stills_v3.py [carpeta_salida]   (SD local en CPU, gratis; comprobacion CLIP del objeto con 1 reintento)"""
import sys, json, time
from pathlib import Path
import prompts, localimg, variety

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent.parent / "preview" / "stills_v3").resolve()
# (id, combo, escena EN, props, accion, setting extra, quien, leyenda ES)
S = [
    ("mapa-atardecer", dict(style="cine35", world="boardwalk", palette="sunset", camera="hero"),
     "Pina on a beach boardwalk", ["an old treasure map"], "jumping with joy", ["pina"], "Piña con un mapa del tesoro en el paseo marítimo, atardecer dorado"),
    ("trofeo-miami", dict(style="openworld", world="miami", palette="noon", camera="wide"),
     "Mango celebrates a race win next to a convertible", ["a golden trophy"], "raising the trophy high", ["mango"], "Mango levanta un trofeo tras una carrera en una avenida estilo Miami"),
    ("helado-neon", dict(style="anamorph", world="neon", palette="neon", camera="shoulder"),
     "Fresa walks through a festival street", ["an ice cream cone"], "walking happily", ["fresa"], "Fresa con un helado en una avenida de neones de noche"),
    ("volante-costera", dict(style="travel", world="highway", palette="tropical", camera="side"),
     "Dona Sandia on a road trip in a convertible", ["a steering wheel"], "driving with both hands on the wheel", ["sandia"], "Doña Sandía al volante de un convertible en la carretera costera"),
    ("linterna-pantano", dict(style="photo4k", world="swamp", palette="morning", camera="chase"),
     "Mango explores a wooden boardwalk", ["a flashlight"], "pointing the flashlight ahead", ["mango"], "Mango con una linterna en la pasarela del pantano, mañana con neblina"),
    ("balon-estadio", dict(style="sports", world="stadium", palette="noon", camera="hero"),
     "Pina plays soccer", ["a soccer ball"], "kicking the ball", ["pina"], "Piña pateando un balón en un estadio"),
]
if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {}
    t0 = time.time()
    for i, (name, cb, scene, props, act, who, cap) in enumerate(S):
        png = OUT / f"{i + 1}_{name}.png"
        if png.exists():
            continue
        combo = {**cb, "plot": "race", "vehicle": "none", "music": "marimba", "seed": 7000 + i}
        clip = {"prompt": scene, "props": props, "action": act, "who": who, "beat": "action"}
        short = prompts.build_short(clip, i, combo)
        how, sc = localimg.generate_checked(short, prompts.SHORT_NEG, png, seed=7000 + i * 13, props=props, action=act)
        meta[png.name] = {"caption": cap, "clip_score": sc, "prompt": short}
        (OUT / "stills.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
        print(f"{png.name} ({how}) clip={sc} t={time.time() - t0:.0f}s", flush=True)
        localimg.unload()
