"""Un fotograma/hoja de muestra del estilo cutout (sin video). python3 still_cutout.py salida.png"""
import sys, cv2, numpy as np
import cutout, series
s = series.get("datos_raros")
ep = {"series": "datos_raros", "seed": 7, "combo": {"palette": "sand", "world": "canyon", "seed": 7}, "topic": "", "accessory": "a yellow hard hat",
      "cast": [{"name": "Pip", "look_en": "a cute simple cartoon character, a yellow hard hat"}, {"name": "Jefa", "look_en": "a cute simple cartoon character, round glasses, white lab coat"}],
      "narration": ["a"] * 6, "beats": ["tense", "action", "calm", "impact", "tense", "calm"],
      "scenes": [
        {"prompt": "Pip measures the gap on the road", "props": ["a tape measure"], "action": "pointing at the gap", "who": ["Pip"], "beat": "tense", "callout": "15 CM", "keywords": ["cinta"]},
        {"prompt": "Pip runs with a trophy", "props": ["a golden trophy"], "action": "running fast", "who": ["Pip"], "beat": "action", "callout": ""},
        {"prompt": "Boss shows a calendar", "props": ["a calendar"], "action": "holding", "who": ["Jefa"], "beat": "tense", "callout": "JULIO", "keywords": ["julio"]},
        {"prompt": "Crash! the car arrives at night", "props": ["a car"], "action": "pointing", "who": ["Pip", "Jefa"], "beat": "impact", "callout": "", "setting": "night road"},
        {"prompt": "Thermometer", "props": ["a thermometer"], "action": "holding", "who": ["Jefa"], "beat": "tense", "callout": "45°"},
        {"prompt": "Celebrate", "props": ["a star"], "action": "jumping with joy", "who": ["Pip", "Jefa"], "beat": "calm", "callout": ""}]}
out = sys.argv[1] if len(sys.argv) > 1 else "cutout_sheet.png"
tiles = []
for i, t in enumerate([1.1, 1.0, 1.2, 0.5, 1.2, 1.0]):
    sc = cutout.Scene(cutout.spec_from_episode(ep, i), cutout.ctx_from_episode(ep), i, 6, 3.0)
    tiles.append(cv2.resize(sc.frame(t), (360, 640)))
cv2.imwrite(out, np.vstack([np.hstack(tiles[:3]), np.hstack(tiles[3:])]))
print("ok")
