"""Make a hand-free opening plate and a floating candle sprite.

Plate A had a gloved hand baked into it. For the static-first build we replace
the opening with plate B's table, patch out its painted candle, and animate a
cut-out brass candlestick from the middle of the cloth to its usual upper-left
place. No hand is drawn or composited.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(r"D:\AI相关\dsh\游戏尝试3\塔罗")
SRC = ROOT / "src" / "assets" / "scene" / "table-clean.jpg"
PLATE = ROOT / "src" / "assets" / "scene" / "opening-magic.jpg"
SPRITE = ROOT / "src" / "assets" / "scene" / "opening-candle.png"


def feather_mask(w, h, feather=28):
    mask = Image.new("L", (w, h), 255)
    d = ImageDraw.Draw(mask)
    for i in range(feather):
        a = int(255 * (i / feather) ** .7)
        d.rectangle((i, i, w - i - 1, h - i - 1), outline=255 - a, width=1)
    return mask.filter(ImageFilter.GaussianBlur(feather * .45))


def make_plate():
    im = Image.open(SRC).convert("RGB")
    # No rectangular clone: any patch of cloth that differs in tone reads as a
    # box once the candle leaves. Instead the upper-left corner falls into a
    # broad pool of shadow; the painted lamp is swallowed by it, and the sprite
    # simply emerges from / returns to that darkness as a small magic trick.
    w, h = im.size
    px = im.load()
    cx, cy = 330, 190
    for y in range(h):
        for x in range(w):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** .5
            a = 210 * max(0.0, 1.0 - d / 720.0) ** 1.7
            if a > 0.5:
                r, g, b = px[x, y]
                px[x, y] = (int(r * (1 - a / 255)), int(g * (1 - a / 255)), int(b * (1 - a / 255)))
    veil = Image.new("RGBA", im.size, (0, 0, 0, 0))
    vd = ImageDraw.Draw(veil)
    vd.ellipse((100, -40, 580, 460), fill=(4, 3, 4, 248))
    veil = veil.filter(ImageFilter.GaussianBlur(86))
    im = Image.alpha_composite(im.convert("RGBA"), veil).convert("RGB")
    im.save(PLATE, quality=92, subsampling=1)
    print("plate", PLATE)


def brass_gradient(w, h, top=(147, 104, 52), bottom=(49, 30, 19)):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        d.line((0, y, w, y), fill=c + (255,))
    return im


def make_painted_candle():
    """Use the actual painted lamp, cut out with a soft organic mask.

    A procedural candle read as a clean vector sticker against the oil-painted
    cloth. The plate's own upper-left lamp is the only asset that truly shares
    its brushwork, so it becomes the floating sprite; the cover in the plate
    hides the original while it travels back into place.
    """
    im = Image.open(SRC).convert("RGBA")
    crop = im.crop((190, 30, 500, 390))
    mask = Image.new("L", crop.size, 0)
    md = ImageDraw.Draw(mask)
    # traced silhouette: flame, cup, waist and foot; a loose ellipse kept a
    # visible rectangle of brighter cloth around the candle.
    pts = [
        (150, 8), (180, 40), (190, 95), (195, 120), (235, 135),
        (245, 165), (230, 195), (205, 205), (205, 230), (245, 240),
        (270, 265), (282, 300), (275, 330), (240, 350), (160, 358),
        (95, 350), (55, 330), (45, 300), (55, 270), (85, 245),
        (105, 225), (105, 205), (80, 190), (72, 165), (85, 135),
        (120, 120), (135, 95), (140, 50),
    ]
    md.polygon(pts, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(7))
    out = Image.new("RGBA", crop.size, (0, 0, 0, 0))
    out.paste(crop, (0, 0), mask)
    out.save(SPRITE)
    print("sprite", SPRITE, out.size)


def make_candle():
    S = 3
    W, H = 260, 380
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = W / 2

    def ell(box, fill, outline=None):
        d.ellipse(tuple(int(v * S) for v in box), fill=fill, outline=outline, width=2 * S)

    def rect(box, fill):
        d.rectangle(tuple(int(v * S) for v in box), fill=fill)

    # soft warm halo behind the flame and cup
    halo = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    for r, a in [(160, 22), (110, 30), (72, 38)]:
        hd.ellipse((int((cx - r) * S), int((150 - r * .6) * S), int((cx + r) * S), int((150 + r * .6) * S)),
                   fill=(240, 150, 58, a))
    halo = halo.filter(ImageFilter.GaussianBlur(28 * S))
    im = Image.alpha_composite(im, halo)
    d = ImageDraw.Draw(im)

    # base: three stacked brass ellipses + a rounded foot
    base_y = 336
    ell((cx - 92, base_y - 20, cx + 92, base_y + 20), (64, 39, 22), (185, 133, 73))
    ell((cx - 100, base_y - 11, cx + 100, base_y + 21), (105, 69, 36), (208, 157, 92))
    ell((cx - 75, base_y - 29, cx + 75, base_y + 3), (139, 96, 49), (230, 181, 110))
    ell((cx - 57, base_y - 37, cx + 57, base_y - 10), (166, 117, 61), (240, 196, 127))
    # stem — reaches up into the cup; previously it stopped short and the
    # candle body appeared to float above the base.
    rect((cx - 17, base_y - 164, cx + 17, base_y - 29), (104, 66, 32))
    rect((cx - 9, base_y - 160, cx + 9, base_y - 33), (156, 105, 53))
    # knop
    ell((cx - 35, base_y - 126, cx + 35, base_y - 92), (128, 84, 42), (215, 164, 96))
    ell((cx - 26, base_y - 129, cx + 26, base_y - 103), (177, 126, 69), (240, 194, 122))
    # cup
    ell((cx - 55, base_y - 185, cx + 55, base_y - 151), (92, 58, 30), (205, 152, 87))
    rect((cx - 51, base_y - 181, cx + 51, base_y - 154), (114, 72, 35))
    ell((cx - 55, base_y - 177, cx + 55, base_y - 151), (160, 110, 59), (238, 190, 121))
    ell((cx - 45, base_y - 179, cx + 45, base_y - 158), (59, 37, 20), (204, 149, 85))
    # candle body
    top_y = base_y - 286
    bottom_y = base_y - 170
    body = Image.new("RGBA", ((108) * S, (top_y and 0) + 140 * S), (0, 0, 0, 0))
    # cylinder with a light left face and a darker right face
    for y in range(bottom_y, top_y, -1):
        t = (y - top_y) / (bottom_y - top_y)
        c = (int(232 - 26 * t), int(210 - 25 * t), int(172 - 27 * t))
        d.line((int((cx - 39) * S), int(y * S), int((cx + 39) * S), int(y * S)), fill=c + (255,), width=S)
    # left highlight, right shadow
    d.rectangle((int((cx - 39) * S), int(top_y * S), int((cx - 22) * S), int(bottom_y * S)),
                fill=(249, 232, 198, 130))
    d.rectangle((int((cx + 12) * S), int(top_y * S), int((cx + 39) * S), int(bottom_y * S)),
                fill=(150, 118, 83, 72))
    ell((cx - 40, top_y - 8, cx + 40, top_y + 12), (211, 185, 145), (238, 218, 178))
    ell((cx - 39, top_y - 5, cx + 39, top_y + 9), (245, 226, 190), (255, 239, 205))
    # a little wax lip
    d.arc(tuple(int(v * S) for v in (cx - 39, top_y - 2, cx + 39, top_y + 14)), 0, 180, fill=(250, 233, 197), width=3 * S)
    # wick
    d.line((int(cx * S), int((top_y - 2) * S), int((cx + 2) * S), int((top_y - 22) * S)),
           fill=(35, 25, 18), width=3 * S)

    # flame: outer orange, inner gold, white core
    for pts, col in [
        ([(cx, top_y - 82), (cx + 25, top_y - 44), (cx + 17, top_y - 14), (cx, top_y - 2),
          (cx - 17, top_y - 14), (cx - 25, top_y - 44)], (242, 131, 42, 245)),
        ([(cx, top_y - 65), (cx + 15, top_y - 38), (cx + 10, top_y - 15), (cx, top_y - 5),
          (cx - 10, top_y - 15), (cx - 15, top_y - 38)], (255, 190, 78, 250)),
        ([(cx, top_y - 45), (cx + 7, top_y - 29), (cx + 4, top_y - 13), (cx, top_y - 7),
          (cx - 4, top_y - 13), (cx - 7, top_y - 29)], (255, 246, 200, 255)),
    ]:
        d.polygon([(int(x * S), int(y * S)) for x, y in pts], fill=col)

    im = im.resize((W, H), Image.LANCZOS)
    im.save(SPRITE)
    print("sprite", SPRITE, im.size)


if __name__ == "__main__":
    make_plate()
    make_painted_candle()