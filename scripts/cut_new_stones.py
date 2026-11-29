# -*- coding: utf-8 -*-
"""Cut the ten new reference stones from 水晶图层.png.

The sheet has no alpha. Each stone is tightly cropped and an elliptical
soft alpha is applied; because the sprites are placed back onto the same
brass plate, the residual plate color blends into the background.
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

try:
    import cv2
except Exception:  # pragma: no cover - fallback below
    cv2 = None

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "references" / "source" / "table" / "水晶图层.png"
BASE = ROOT / "references" / "source" / "table" / "桌面（无牌无水晶）.png"
OUT = ROOT / "src" / "assets" / "crystals"
PREVIEW = ROOT / "references" / "debug" / "new-stones-preview.jpg"

# id, left, top, right, bottom
STONES = [
    ("clear",           1835, 400, 2000, 585),
    ("smoky-quartz",    1960, 540, 2050, 625),
    ("green-fluorite",  2055, 590, 2115, 665),
    ("amethyst",        1820, 645, 1955, 795),
    ("silver-obsidian", 1940, 685, 2055, 820),
    ("blue-calcite",    2100, 885, 2180, 960),
    ("yellow-fluorite", 1980, 850, 2045, 920),
    ("obsidian",        2050, 795, 2150, 920),
    ("garnet",          2010, 890, 2070, 960),
    ("peridot",         1870, 755, 1960, 850),
]

def cut(im, base, box, name):
    crop = im.crop(box).convert("RGBA")
    w, h = crop.size
    # The reference stones sit on a brass plate whose local colour changes from
    # stone to stone, so a difference mask leaks plate patches. A tight soft
    # ellipse reads as the stone's own shadow once it is dragged onto the cloth.
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    d.ellipse((w * 0.06, h * 0.06, w * 0.94, h * 0.94), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(7.0))
    crop.putalpha(mask)
    bbox = crop.getbbox()
    if bbox:
        crop = crop.crop(bbox)
    crop.thumbnail((180, 180), Image.LANCZOS)
    crop.save(OUT / f"{name}.png")
    return crop

def main():
    if not SRC.exists():
        sys.exit(f"missing {SRC}")
    im = Image.open(SRC).convert("RGB")
    base = Image.open(BASE).convert("RGB")
    OUT.mkdir(parents=True, exist_ok=True)
    thumbs = []
    for name, l, t, r, b in STONES:
        s = cut(im, base, (l, t, r, b), name)
        thumbs.append((name, s))
        print(name, s.size)
    W, H = 1600, 320
    bg = Image.new("RGB", (W, H), (52, 30, 24))
    x = 24
    for name, s in thumbs:
        s = s.copy()
        s.thumbnail((130, 130), Image.LANCZOS)
        bg.paste(s, (x, 80), s)
        x += 150
    bg.save(PREVIEW, quality=92)
    print(PREVIEW)

if __name__ == "__main__":
    main()