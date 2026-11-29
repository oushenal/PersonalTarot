"""Compose the user's generated opening/overhead plates into styleframes.

The two 1920x1080 plates live at 塔罗/风格帧A.png and 风格帧B.png.
Watermarks are removed for the internal proof only; production needs clean assets.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from make_visual_proof import (  # noqa: E402
    CORM,
    INK,
    SERIF,
    UNCIAL,
    add_glow,
    draw_subtitle,
    ease,
    font,
    grain,
    vignette,
)

OUT = ROOT / "references" / "final" / "styleframes"
OUT.mkdir(parents=True, exist_ok=True)
A = ROOT / "references" / "source" / "styleframes" / "风格帧A.png"
B = ROOT / "references" / "source" / "styleframes" / "风格帧B.png"
W, H = 1920, 1080


def clean_watermark(im: Image.Image, wide: bool = True) -> Image.Image:
    """Replace the watermark strip with mirrored clean cloth.

    B has the citrine at x≈1560–1680, so its patch starts at x=1680.
    A has no object there, so a wider patch hides the whole mark.
    """
    x0 = 1400 if wide else 1450
    strip = im.crop((x0, 830, 1920, 930))
    patch = strip.transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((1920 - x0, 150), Image.Resampling.LANCZOS)
    mask = Image.new("L", patch.size, 255)
    md = ImageDraw.Draw(mask)
    for y in range(16):
        md.line([(0, y), (patch.width, y)], fill=int(255 * y / 16))
    im = im.copy()
    im.paste(patch, (x0, 930), mask)
    return im

def grade(im: Image.Image, warm: float = 1.0) -> Image.Image:
    im = ImageEnhance.Contrast(im).enhance(1.03)
    im = ImageEnhance.Color(im).enhance(0.94)
    im = ImageEnhance.Brightness(im).enhance(0.98)
    if warm != 1.0:
        warm_layer = Image.new("RGB", im.size, (82, 38, 28))
        im = Image.blend(im, warm_layer, max(0.0, min(0.12, (warm - 1.0) * 0.1)))
    return im


def title_layer() -> Image.Image:
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.text((112, 80), "霁", font=font(SERIF, 126), fill=(*INK, 255))
    draw_subtitle(d, (120, 264), 34, (236, 210, 176, 245))
    d.text((120, 314), "所求何物？因何而来？", font=font(SERIF, 22), fill=(206, 186, 160, 240))
    return ov


def opening() -> Path:
    im = clean_watermark(Image.open(A).convert("RGB"), wide=True)
    im = grade(im, 1.03)
    im = add_glow(im, (960, 430), 560, (120, 58, 38), 0.10)
    im = Image.alpha_composite(im.convert("RGBA"), title_layer()).convert("RGB")
    im = grain(im, 1.8, 8)
    path = OUT / "styleframe-01-opening.jpg"
    im.save(path, quality=94)
    print("opening", path)
    return path


def overhead() -> Path:
    im = clean_watermark(Image.open(B).convert("RGB"), wide=False)
    im = grade(im, 1.02)
    im = grain(im, 1.5, 9)
    path = OUT / "styleframe-02-overhead.jpg"
    im.save(path, quality=94)
    print("overhead", path)
    return path


def animatic() -> Path:
    base = clean_watermark(Image.open(A).convert("RGB"), wide=True)
    base = grade(base, 1.03)
    frames = []
    count = 24
    for i in range(count):
        t = i / (count - 1)
        im = base.copy()
        fade = ease((t - 0.04) / 0.30)
        if t < 0.34:
            im = Image.blend(Image.new("RGB", (W, H), (2, 2, 2)), im, fade)
        # candle breathe, very restrained
        pulse = 0.06 + 0.06 * (0.5 + 0.5 * __import__("math").sin(i * 2.2))
        im = add_glow(im, (960, 430), 330, (196, 108, 46), pulse)
        # slow push-in
        z = 1.0 + 0.040 * ease(t)
        cw, chh = int(W / z), int(H / z)
        left = int((W - cw) / 2 - 7 * ease(t))
        top = int((H - chh) / 2 - 12 * ease(t))
        im = im.crop((left, top, left + cw, top + chh)).resize((W, H), Image.Resampling.LANCZOS)
        # title near the end
        tt = ease((t - 0.64) / 0.20)
        if tt > 0:
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            d.text((112, 80), "霁", font=font(SERIF, 126), fill=(*INK, int(255 * tt)))
            draw_subtitle(d, (120, 264), 34, (236, 210, 176, int(245 * tt)))
            d.text((120, 314), "所求何物？因何而来？", font=font(SERIF, 22), fill=(206, 186, 160, int(240 * tt)))
            im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
        im = grain(im, 2.2, 100 + i)
        frames.append(im.convert("RGB").resize((960, 540), Image.Resampling.LANCZOS))
    path = OUT / "opening-2s.gif"
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=83, loop=0, optimize=True, disposal=2)
    # 6-frame check sheet
    picks = [0, 5, 9, 13, 17, 23]
    sheet = Image.new("RGB", (3 * 480, 2 * 270), (7, 6, 5))
    for k, idx in enumerate(picks):
        thumb = frames[idx].resize((480, 270), Image.Resampling.LANCZOS)
        sheet.paste(thumb, ((k % 3) * 480, (k // 3) * 270))
    sheet.save(OUT / "animatic-contact-sheet.jpg", quality=92)
    print("animatic", path)
    return path


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("opening", "all"):
        opening()
    if which in ("overhead", "all"):
        overhead()
    if which in ("animatic", "all"):
        animatic()