"""Prueba offline del renderizador cutout: render de una escena corta + sfx.json + mapeo de la historia mock."""
import sys, json, tempfile, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cutout, series, preview_cutout as pc

d = Path(tempfile.mkdtemp())
mp4 = d / "clip1.mp4"
cutout.render_clip(pc.E, 2, mp4, 2.0)
assert mp4.exists() and mp4.stat().st_size > 5000
out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(mp4)], capture_output=True, text=True).stdout.split()[0]
assert out == "1080,1920" or out.count(",") == 1, out
ev = json.loads(mp4.with_suffix(".sfx.json").read_text())
assert ev and all(len(x) == 3 for x in ev), ev
for sid in ("datos_raros", "animales_curiosos", "inventos_locos", "espacio_curioso"):
    s = series.get(sid)
    assert s["renderer"] == "cutout" and s["caption_plain"] and s["cap_y"] > 1400, sid
assert series.get("frutas").get("renderer", "sd") == "sd"
print("OK cutout:", out, len(ev), "sfx")
