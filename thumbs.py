"""Miniaturas con gancho en texto grande sobre el fotograma del video.

Una portada con el texto del gancho consigue muchos mas clics que un
fotograma pelado. Usa las fuentes Poppins incluidas en facts_engine/fonts
(free, OFL) con respaldo a DejaVu/Arial si faltan.
"""
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

ROOT = Path(__file__).parent
FONTS = [
    ROOT / "facts_engine" / "fonts" / "Poppins-Black.ttf",
    ROOT / "facts_engine" / "fonts" / "Poppins-ExtraBold.ttf",
    ROOT / "facts_engine" / "fonts" / "Poppins-Bold.ttf",
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    Path("C:/Windows/Fonts/arialbd.ttf"),
]


def _font(size):
    for f in FONTS:
        if f.exists():
            return ImageFont.truetype(str(f), size)
    return ImageFont.load_default()


def _wrap(text, font, draw, max_w):
    """Parte el texto en lineas que quepan en max_w pixeles."""
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines[:4]  # max 4 lineas


def make(frame_path, out_jpg, hook="", title="", brand=""):
    """frame_path: imagen del video; out_jpg: portada final 9:16 con texto."""
    img = Image.open(frame_path).convert("RGB")
    W, H = img.size
    draw = ImageDraw.Draw(img)

    # oscurece la mitad inferior para que el texto lea bien
    grad = Image.new("L", (1, H), 0)
    px = grad.load()
    for y in range(H):
        px[0, y] = int(max(0, min(220, (y - H * 0.35) / (H * 0.65) * 220)))
    black = Image.new("RGB", (W, H), (0, 0, 0))
    img = Image.composite(black, img, grad.resize((W, H)))
    draw = ImageDraw.Draw(img)

    # tamano de fuente: el texto debe leerse en miniatura de movil
    size = int(W * 0.085)
    font = _font(size)
    max_w = int(W * 0.86)
    text = (hook or title or "").strip()
    if not text:
        img.save(out_jpg, quality=92)
        return

    lines = _wrap(text, font, draw, max_w)
    line_h = int(size * 1.18)
    total_h = line_h * len(lines)
    y = H - total_h - int(H * 0.10)          # pegado abajo, sobre el degradado
    stroke = max(2, int(size * 0.07))
    for ln in lines:
        # centra cada linea
        tw = draw.textlength(ln, font=font)
        x = (W - tw) / 2
        draw.text((x, y), ln, font=font, fill=(255, 255, 255),
                  stroke_width=stroke, stroke_fill=(0, 0, 0))
        y += line_h

    # marca del canal pequena arriba
    if brand:
        bf = _font(int(W * 0.032))
        tw = draw.textlength(brand, font=bf)
        draw.text(((W - tw) / 2, int(H * 0.05)), brand, font=bf,
                  fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))

    img.save(out_jpg, quality=92)
