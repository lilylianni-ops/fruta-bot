"""Genera un Short de muestra SIN internet de IA, sin claves ni YouTube:
usa arte dibujado con Pillow y la voz gratis de edge-tts.
Uso: python3 preview.py [carpeta_salida]   (por defecto ../preview)"""
import sys, shutil, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import aiclips, video
from store import cfg

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent.parent / "preview").resolve()
W, H = 1080, 1920
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

EPISODE = {
    "n": 999, "title": "Mango le mintió a Piña y Doña Sandía lo vio 😳",
    "hook": "¡Piña descubrió la mentira de Mango!",
    "narration": [
        "¡Piña descubrió la mentira de Mango!",
        "Mango juró que estaba en la nevera, pero lo vieron en el colmado.",
        "Fresa soltó el chisme sin querer, y el barrio entero lo escuchó.",
        "Doña Sandía golpeó el mostrador: aquí nadie miente sin pagar.",
        "Piña se quitó los tacones y fue directo hacia Mango.",
        "Mango tembló y soltó la verdad delante de todos.",
        "Pero Fresa guardaba un secreto aún peor.",
    ],
    "emojis": ["😱", "🤥", "🗣️", "😤", "👠", "😰", "🤫"],
    "question": "¿Quién tiene la razón, Mango o Piña?",
}
BGS = [((255, 214, 90), (255, 150, 60)), ((120, 200, 255), (60, 110, 230)), ((255, 140, 170), (190, 60, 130)),
       ((140, 230, 150), (30, 140, 90)), ((255, 190, 120), (200, 90, 40)), ((190, 150, 255), (90, 50, 190)),
       ((255, 120, 100), (150, 30, 50))]


def grad(c1, c2):
    img = Image.new("RGB", (W, H))
    px = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        px.line([(0, y), (W, y)], fill=tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)))
    return img


def fruit(d, kind, cx, cy, s, mood):
    col = {"mango": (255, 170, 30), "pina": (250, 215, 60), "fresa": (235, 50, 70), "sandia": (60, 170, 80)}[kind]
    d.ellipse([cx - 190 * s, cy - 250 * s, cx + 190 * s, cy + 250 * s], fill=col, outline=(40, 20, 10), width=int(8 * s))
    if kind == "pina":
        for k in (-1, 0, 1):
            d.polygon([(cx + k * 70 * s, cy - 240 * s), (cx + k * 120 * s - 40 * s, cy - 420 * s), (cx + k * 120 * s + 40 * s, cy - 420 * s)], fill=(40, 150, 60))
    if kind == "sandia":
        d.ellipse([cx - 130 * s, cy - 60 * s, cx + 130 * s, cy + 190 * s], fill=(255, 90, 110))
    ey = cy - 70 * s
    for sx in (-1, 1):
        d.ellipse([cx + sx * 70 * s - 32 * s, ey - 40 * s, cx + sx * 70 * s + 32 * s, ey + 40 * s], fill="white", outline="black", width=int(5 * s))
        d.ellipse([cx + sx * 70 * s - 12 * s, ey - 10 * s, cx + sx * 70 * s + 12 * s, ey + 25 * s], fill="black")
    if mood == "mad":
        d.line([cx - 120 * s, ey - 70 * s, cx - 30 * s, ey - 40 * s], fill="black", width=int(12 * s))
        d.line([cx + 120 * s, ey - 70 * s, cx + 30 * s, ey - 40 * s], fill="black", width=int(12 * s))
        d.arc([cx - 70 * s, cy + 50 * s, cx + 70 * s, cy + 140 * s], 180, 360, fill="black", width=int(10 * s))
    elif mood == "shock":
        d.ellipse([cx - 40 * s, cy + 60 * s, cx + 40 * s, cy + 150 * s], fill=(120, 20, 30), outline="black", width=int(6 * s))
    else:
        d.arc([cx - 80 * s, cy + 20 * s, cx + 80 * s, cy + 130 * s], 20, 160, fill="black", width=int(10 * s))


SCENES = [("pina", "mad", "mango", "shock"), ("mango", "shock", "sandia", "mad"), ("fresa", "shock", "pina", "mad"),
          ("sandia", "mad", "mango", "shock"), ("pina", "mad", "fresa", "shock"), ("mango", "shock", "pina", "mad"),
          ("fresa", "smile", "sandia", "shock")]


def make_art(i, path):
    img = grad(*BGS[i % len(BGS)])
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1500, W, H], fill=(120, 70, 40))
    a, am, b, bm = SCENES[i % len(SCENES)]
    fruit(d, a, 330, 1020, 1.25, am)
    fruit(d, b, 790, 1080, 1.0, bm)
    img.save(path)


def main():
    c = dict(cfg())
    OUT.mkdir(parents=True, exist_ok=True)
    work = OUT / "work"
    shutil.rmtree(work, ignore_errors=True)
    (work / "clips").mkdir(parents=True)
    clips = []
    for i in range(len(EPISODE["narration"])):
        png = work / f"art{i}.png"
        make_art(i, png)
        mp4 = work / "clips" / f"clip{i + 1}.mp4"
        aiclips._clip_from_image(png, mp4, idx=i)
        clips.append(mp4)
    c["music_volume"] = c.get("music_volume", 0.12)
    final, secs = video.render_episode(EPISODE, clips, work, c)
    shutil.copy2(final, OUT / "sample_short.mp4")
    video._run(["ffmpeg", "-y", "-ss", "3.0", "-i", str(final), "-frames:v", "1", "-q:v", "2", str(OUT / "sample_frame.jpg")], work)
    video._run(["ffmpeg", "-y", "-ss", "0.9", "-i", str(final), "-frames:v", "1", "-q:v", "2", str(OUT / "sample_hook_frame.jpg")], work)
    print(f"listo: {OUT/'sample_short.mp4'} ({secs:.1f} s)")


if __name__ == "__main__":
    main()
