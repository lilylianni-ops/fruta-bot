"""Un still de muestra de una serie de datos (sin video). python3 still_series.py datos_raros salida.png"""
import sys
import series, prompts, localimg
sid = sys.argv[1] if len(sys.argv) > 1 else "datos_raros"
out = sys.argv[2] if len(sys.argv) > 2 else "still.png"
s = series.get(sid)
ctx = {"palette_en": s["palettes"][0][1], "world_en": s["worlds"][0][2]}
cast = [{"name": "Pip", "look_en": s["char_en"] + ", wearing a yellow hard hat"}]
clip = {"prompt": "Pip the engineer stands on a road ending at a gap between two road sections, canyon behind", "props": ["a red tape measure"],
        "action": "measuring the gap", "setting": ctx["world_en"], "camera": "medium full-body shot", "who": ["Pip"]}
long, short = prompts.build_series(clip, 0, s, ctx, cast)
print(short)
how = localimg.generate(short, prompts.SERIES_SHORT_NEG, out, seed=2026, steps=6, guidance=2.4)
print(how)
