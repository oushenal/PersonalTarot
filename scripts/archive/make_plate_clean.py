# -*- coding: utf-8 -*-
"""Remove the ten baked stones from 盘子.png so split sprites can sit on top."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image

try:
    import cv2
except Exception:
    cv2 = None

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "盘子.png"
OUT = ROOT / "src" / "assets" / "scene" / "plate-clean.png"

# Approximate stone centres/radii in 盘子.png (825×732).
STONES = [
    (172, 245, 78, 82),   # clear cluster
    (248, 302, 48, 46),   # smoky quartz
    (334, 342, 50, 42),   # green fluorite
    (150, 408, 58, 62),   # amethyst
    (254, 458, 58, 55),   # silver obsidian
    (180, 545, 46, 42),   # peridot
    (246, 584, 40, 38),   # yellow fluorite
    (344, 570, 58, 62),   # obsidian
    (350, 648, 36, 36),   # garnet
    (421, 648, 44, 42),   # blue calcite
]

def main():
    im = Image.open(SRC).convert("RGBA")
    arr = np.array(im)
    rgb = arr[:, :, :3].copy()
    alpha = arr[:, :, 3]
    mask = np.zeros(rgb.shape[:2], np.uint8)
    for x, y, rx, ry in STONES:
        cv2.ellipse(mask, (x, y), (rx, ry), 0, 0, 360, 255, -1)
    mask = cv2.dilate(mask, np.ones((5, 5), np.uint8), iterations=1)
    fixed = cv2.inpaint(rgb, mask, 5, cv2.INPAINT_TELEA)
    out = np.dstack([fixed, alpha])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out, "RGBA").save(OUT)
    print(OUT, im.size)

if __name__ == "__main__":
    if cv2 is None:
        sys.exit("opencv required")
    main()