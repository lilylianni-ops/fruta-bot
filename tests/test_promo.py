import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cv2, promo

ids = [t[0] for t in promo.EX]
assert len(ids) == len(set(ids)) >= 32, len(ids)
for t in promo.EX:
    d = promo._ex_dict(t)
    assert promo._valid_ex(d), t[0]
    assert all(len(x.split()) <= 14 for x in (d["sit"], d["does"], d["benefit"])), t[0]
assert promo.HOOK.startswith("Imagínate tener un empleado trabajando las 24 horas por ti. Hoy tienes la solución.")
png = promo.qr_png()
assert "15623273313" in promo.decode_qr(cv2.imread(str(png))), "el QR no decodifica al numero"
print("OK promo:", len(ids), "ejemplos;", len(promo.PALETTES), "paletas;", len(promo.BGS), "fondos;", len(promo.VOICES), "voces")
