# -*- coding: utf-8 -*-
"""Build the 1920x1080 no-plate table and remove the generator watermark."""
from pathlib import Path
from PIL import Image, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "references" / "source" / "table" / "桌面（无牌无盘）.png"
OUT = ROOT / "src" / "assets" / "scene" / "table-noplate.jpg"


def feathered_mask(size, feather=24):
    w, h = size
    mask = Image.new("L", size, 255)
    # fade the top and left edges so the patch blends into the cloth
    import numpy as np
    a = np.full((h, w), 255, np.uint8)
    for i in range(feather):
        v = int(255 * i / feather)
        a[i, :] = np.minimum(a[i, :], v)
        a[:, i] = np.minimum(a[:, i], v)
    return Image.fromarray(a, "L").filter(ImageFilter.GaussianBlur(6))


def main():
    im = Image.open(SRC).convert("RGB").resize((1920, 1080), Image.LANCZOS)
    # Cover the big bottom-right generator stamp with mirrored clean cloth.
    patch = im.crop((950, 780, 1460, 960)).transpose(Image.FLIP_LEFT_RIGHT).transpose(Image.FLIP_TOP_BOTTOM)
    patch = patch.resize((470, 150), Image.LANCZOS)
    mask = feathered_mask(patch.size, 30)
    im.paste(patch, (1450, 930), mask)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    im.save(OUT, quality=94, subsampling=1)
    print(OUT, im.size)


if __name__ == "__main__":
    main()