"""Muestra del renderizador cutout (serie datos_raros), 100 % local: python3 preview_cutout.py [carpeta_salida]
Historia ORIGINAL + dato real (el agua al congelarse ocupa mas espacio, por eso el hielo flota)."""
import sys, shutil, time
from pathlib import Path
import cutout, video, series
from store import cfg

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent.parent / "preview").resolve()
S = series.get("datos_raros")
L = [
 ("Pip llenó su estanque nueve centímetros por debajo del borde, a propósito.", "tense", "a tape measure", "pointing at the water line", "9 CM", ["Pip"], "proud", "pond"),
 ("La jefa lo vio y gritó: ¡llénalo hasta arriba!", "tense", "a sign", "shouting", "", ["Jefa"], "angry", "pond"),
 ("Pip no quiso. Puso un termómetro junto al agua.", "calm", "a thermometer", "holding it", "0°", ["Pip", "Jefa"], "happy", "pond"),
 ("Llegó el invierno. Cada día hacía más frío.", "calm", "a calendar", "holding it", "ENERO", ["Pip"], "worried", "pond"),
 ("Y el agua se volvió hielo… ¡y creció!", "impact", "a star", "jumping", "", ["Pip", "Jefa"], "surprised", "pond"),
 ("El estanque de la jefa se desbordó. ¡Splash!", "action", "an umbrella", "running", "", ["Jefa"], "open", "pond"),
 ("El agua, al congelarse, ocupa más espacio. Por eso el hielo flota.", "impact", "a trophy", "raising it high", "FLOTA", ["Pip"], "proud", "pond"),
 ("Por eso Pip llenó su estanque nueve centímetros por debajo, a propósito.", "calm", "a tape measure", "pointing at the water line", "", ["Pip", "Jefa"], "happy", "pond"),
]
CAST = [{"name": "Pip", "look_en": S["char_en"] + ", a yellow hard hat"}, {"name": "Jefa", "look_en": "a cute simple cartoon character, round glasses, a white lab coat"}]
E = {"n": 996, "series": "datos_raros", "title": "Pip llenó su estanque 9 CM más abajo… a propósito 🧊", "hook": "¡9 CM MÁS BAJO, A PROPÓSITO!",
     "narration": [x[0] for x in L], "beats": [x[1] for x in L], "emojis": ["📏", "😠", "🌡️", "📅", "🧊", "💦", "🏆", "📏"],
     "props": [[x[2]] for x in L], "actions": [x[3] for x in L], "callouts": [x[4] for x in L], "keywords": [[] for _ in L],
     "scenes": [{"prompt": x[0], "props": [x[2]], "action": x[3], "who": x[5], "expression": x[6], "setting": x[7], "callout": x[4], "sign": "¡LLENA!" if i == 1 else ""} for i, x in enumerate(L)],
     "cast": CAST, "accessory": "a yellow hard hat", "seed": 11, "combo": {"series": "datos_raros", "palette": "mint", "world": "pond", "music": "pizz", "seed": 11},
     "fact": "El agua, al congelarse, aumenta su volumen cerca de un 9 %, por eso el hielo flota.", "question": "", "renderer": "cutout", "cap_y": S["cap_y"],
     "caption_plain": True, "voice": S["voice"], "voice_rate": S["voice_rate"], "cta_text": ""}

if __name__ == "__main__":
    work = OUT / "work_cutout"; (work / "clips").mkdir(parents=True, exist_ok=True)
    t0 = time.time(); clips = []
    for i, l in enumerate(L):
        mp4 = work / "clips" / f"clip{i + 1}.mp4"
        secs = round(max(2.8, 0.9 + len(l[0].split()) / 2.6) + (0.8 if i == len(L) - 1 else 0), 1)
        cutout.render_clip(E, i, mp4, secs); clips.append(mp4)
        print(f"escena {i + 1}/{len(L)} ({secs}s) t={time.time() - t0:.0f}s", flush=True)
    final, secs = video.render_episode(E, clips, work, dict(cfg()))
    shutil.copy2(final, OUT / "sample_datos_raros_cutout.mp4")
    print(f"listo: {secs:.1f}s total={time.time() - t0:.0f}s")
