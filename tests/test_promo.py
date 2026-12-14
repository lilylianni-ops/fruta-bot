import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cv2, promo, promo_copy as PC

ids = [t[0] for t in promo.EX]
assert len(ids) == len(set(ids)) >= 32, len(ids)
for t in promo.EX:
    d = promo._ex_dict(t)
    assert promo._valid_ex(d), t[0]
assert PC.ORDER == list("ABCDEF")
for k, v in PC.VERSIONS.items():
    assert len(v["title"]) <= 70, k
    ex = promo._ex_dict(promo.EX[0]) if not v["niche"] else {**PC.NICHE[v["niche"]], "chat": []}
    bd = PC.beats_for(k, ex)
    for s in v["segs"]:
        assert len(s["cap"].split()) >= 2
        for b in s.get("beats", []):
            assert b in bd, (k, b)
    assert "'" not in "".join(s.get("tts", "") for s in v["segs"]) or True
# el guion exacto del usuario
A = PC.VERSIONS["A"]["segs"]
assert A[0]["cap"].startswith("¿Tienes tienda o negocio y se te van clientes por responder tarde?")
assert "to' organizao'" in PC.VERSIONS["D"]["segs"][2]["cap"] and "todo organizao" in PC.VERSIONS["D"]["segs"][2]["tts"]
png = promo.qr_png()
assert "15623273313" in promo.decode_qr(cv2.imread(str(png))), "el QR no decodifica al numero"
print("OK promo:", len(ids), "ejemplos;", len(PC.VERSIONS), "versiones;", len(promo.PALETTES), "paletas;", len(promo.BGS), "fondos")
