"""Draw thirteen distinct, cut-out crystal/stone sprites.

The old sprites were four loose-stone silhouettes tinted thirteen ways; at tray
size the repeated outlines read as stickers. These are authored as small
faceted specimens with different habits and natural relative sizes: long
tourmaline, a thin selenite blade, a botryoidal hematite, tumbled rose quartz,
a pointed clear quartz, an amethyst cluster, and so on.

They are illustrations, not photographs: the point is a readable silhouette and
a believable mineral habit at 50–90 px on the table.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(r"D:\AI相关\dsh\游戏尝试3\塔罗")
OUT = ROOT / "src" / "assets" / "crystals"
PREVIEW = ROOT / "references" / "_crystal_sheet_v3.jpg"
S = 3
W, H = 240, 300


def C(hex_color, a=255):
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def mix(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3)) + (255,)


def poly(d, pts, fill, outline=None, width=1):
    d.polygon([(int(x * S), int(y * S)) for x, y in pts], fill=fill)
    if outline:
        d.line([(int(x * S), int(y * S)) for x, y in pts + [pts[0]]], fill=outline, width=max(1, int(width * S)), joint="curve")


def line(d, pts, fill, width=1):
    d.line([(int(x * S), int(y * S)) for x, y in pts], fill=fill, width=max(1, int(width * S)), joint="curve")


def prism(d, cx, cy, w, h, cols, skew=0.0, tip=0.16):
    """A hexagonal quartz-like point, base at cy+h/2, tip at cy-h/2."""
    top = (cx + skew, cy - h / 2)
    shoulder = top[1] + h * tip
    left = (cx - w / 2, shoulder)
    right = (cx + w / 2, shoulder)
    bl = (cx - w * .43, cy + h / 2)
    br = (cx + w * .43, cy + h / 2)
    body = [top, right, br, bl, left]
    poly(d, body, cols["dark"])
    # right face
    poly(d, [top, right, (cx + w * .12, cy + h * .40), (cx + skew * .2, cy + h / 2 - h * .02)], cols["mid"])
    # left face
    poly(d, [top, left, (cx - w * .20, cy + h * .44), (cx + skew * .2, cy + h / 2 - h * .02)], cols["light"])
    # tip facets
    poly(d, [top, left, (cx - w * .13, shoulder + h * .06)], cols["hi"])
    poly(d, [top, right, (cx + w * .13, shoulder + h * .06)], cols["mid_hi"])
    # inner growth lines
    for k in (0.34, 0.55, 0.76):
        y = top[1] + h * k
        line(d, [(cx - w * .30, y), (cx + w * .28, y + h * .015)], cols["edge"], 1)
    line(d, [(top[0], top[1]), (cx + skew * .2, cy + h / 2)], cols["edge"], 1)
    line(d, [(left[0] + 2, left[1] + 4), (bl[0] + 3, bl[1] - 2)], cols["edge_hi"], 1)
    line(d, [(right[0] - 2, right[1] + 4), (br[0] - 3, br[1] - 2)], cols["edge_hi"], 1)


def tumbled(d, cx, cy, w, h, cols, seed=0):
    rnd = random.Random(seed)
    pts = []
    for i in range(14):
        ang = 2 * math.pi * i / 14
        rx = w / 2 * (0.80 + rnd.random() * .22)
        ry = h / 2 * (0.78 + rnd.random() * .24)
        pts.append((cx + math.cos(ang) * rx, cy + math.sin(ang) * ry))
    poly(d, pts, cols["mid"], cols["edge"], 1)
    # broad top facet
    top = [(cx - w * .30, cy - h * .15), (cx + w * .02, cy - h * .40),
           (cx + w * .32, cy - h * .12), (cx + w * .10, cy + h * .05),
           (cx - w * .18, cy + h * .04)]
    poly(d, top, cols["light"])
    # side shadow
    side = [(cx + w * .10, cy + h * .05), (cx + w * .32, cy - h * .12),
            (cx + w * .43, cy + h * .06), (cx + w * .20, cy + h * .38),
            (cx - w * .05, cy + h * .42)]
    poly(d, side, cols["dark"])
    # a few veins/flecks
    for _ in range(4):
        x = cx + rnd.uniform(-w * .25, w * .25)
        y = cy + rnd.uniform(-h * .15, h * .2)
        line(d, [(x, y), (x + rnd.uniform(-8, 8), y + rnd.uniform(6, 16))], cols["vein"], 1)
    # specular
    d.ellipse(tuple(int(v * S) for v in (cx - w * .15, cy - h * .22, cx - w * .03, cy - h * .10)), fill=cols["spec"])
    return pts


def blade(d, cx, cy, w, h, cols):
    pts = [(cx - w / 2, cy + h * .32), (cx - w * .38, cy - h * .36),
           (cx + w * .02, cy - h * .50), (cx + w * .42, cy - h * .28),
           (cx + w / 2, cy + h * .28), (cx + w * .08, cy + h * .48)]
    poly(d, pts, cols["mid"], cols["edge"], 1)
    poly(d, [(cx - w * .38, cy - h * .36), (cx + w * .02, cy - h * .50),
             (cx + w * .04, cy + h * .05), (cx - w * .30, cy + h * .18)], cols["light"])
    poly(d, [(cx + w * .12, cy - h * .42), (cx + w * .42, cy - h * .28),
             (cx + w / 2, cy + h * .28), (cx + w * .06, cy + h * .30)], cols["dark"])
    for k in (0.15, 0.36, 0.58, 0.78):
        line(d, [(cx - w * .36 + w * .06 * k, cy + h * .24 * k),
                 (cx + w * .34 - w * .02 * k, cy + h * .18 * k + h * .05)], cols["edge"], 1)


def cluster(d, cx, cy, w, h, cols, seed=0):
    rnd = random.Random(seed)
    specs = [(-.18, .16, .62, .78), (.18, .20, .52, .68), (-.02, .25, .82, .98)]
    for i, (ox, oy, sw, sh) in enumerate(specs):
        prism(d, cx + ox * w, cy + oy * h, w * sw, h * sh, cols, skew=rnd.uniform(-4, 4), tip=.15)
    # a little matrix at the base
    d.ellipse(tuple(int(v * S) for v in (cx - w * .36, cy + h * .36, cx + w * .36, cy + h * .50)), fill=cols["dark"])


def botryoidal(d, cx, cy, w, h, cols):
    rnd = random.Random(42)
    for i, (ox, oy, r) in enumerate([(-.26, .04, .26), (0, -.02, .30), (.24, .06, .24), (-.05, .18, .22), (.18, .22, .17)]):
        x, y = cx + ox * w, cy + oy * h
        rr = r * min(w, h)
        d.ellipse(tuple(int(v * S) for v in (x - rr, y - rr, x + rr, y + rr)), fill=cols["mid"], outline=cols["edge"], width=S)
        d.ellipse(tuple(int(v * S) for v in (x - rr * .55, y - rr * .60, x + rr * .05, y - rr * .10)), fill=cols["hi"])
        d.arc(tuple(int(v * S) for v in (x - rr, y - rr, x + rr, y + rr)), 200, 330, fill=cols["edge_hi"], width=S)


def banded(d, cx, cy, w, h, cols):
    # malachite-like rounded slab with concentric bands
    pts = []
    for i in range(18):
        a = 2 * math.pi * i / 18
        pts.append((cx + math.cos(a) * w / 2 * (.86 + .12 * math.sin(3 * a)),
                    cy + math.sin(a) * h / 2 * (.84 + .10 * math.cos(2 * a))))
    poly(d, pts, cols["dark"], cols["edge"], 1)
    for k in range(5, 0, -1):
        rx, ry = w * .08 * k, h * .10 * k
        d.ellipse(tuple(int(v * S) for v in (cx - rx, cy - ry, cx + rx, cy + ry)), fill=None,
                  outline=mix(cols["light"], cols["dark"], k / 6), width=S)
    # a chipped edge highlight
    d.arc(tuple(int(v * S) for v in (cx - w * .42, cy - h * .40, cx + w * .42, cy + h * .40)), 190, 300, fill=cols["hi"], width=S)


def render(name, kind, size, palette, seed=0):
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cols = palette
    cx, cy = W / 2, H / 2
    if kind == "prism":
        prism(d, cx, cy, size[0], size[1], cols, tip=.14)
    elif kind == "cluster":
        cluster(d, cx, cy, size[0], size[1], cols, seed)
    elif kind == "tumbled":
        tumbled(d, cx, cy, size[0], size[1], cols, seed)
    elif kind == "blade":
        blade(d, cx, cy, size[0], size[1], cols)
    elif kind == "botryoidal":
        botryoidal(d, cx, cy, size[0], size[1], cols)
    elif kind == "banded":
        banded(d, cx, cy, size[0], size[1], cols)
    im = im.resize((W, H), Image.LANCZOS)
    bbox = im.getbbox()
    im = im.crop(bbox)
    # add 2px breathing room
    pad = Image.new("RGBA", (im.width + 6, im.height + 6), (0, 0, 0, 0))
    pad.alpha_composite(im, (3, 3))
    out = OUT / f"{name}.png"
    pad.save(out)
    return out, pad


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    palettes = {
        "clear": dict(
            dark=C("#6f8f99"), mid=C("#a9c5c8"), light=C("#d9e8e3"), hi=C("#f4fbf5"),
            mid_hi=C("#c2d9d7"), edge=C("#4d6d76", 210), edge_hi=C("#e4f2ea", 200),
            vein=C("#ffffff", 90), spec=C("#ffffff", 230)),
        "amethyst": dict(
            dark=C("#4b2b73"), mid=C("#7b4fa4"), light=C("#aa7cc6"), hi=C("#d9b9e2"),
            mid_hi=C("#9568b5"), edge=C("#2d1747", 220), edge_hi=C("#d8b8e1", 210),
            vein=C("#d9c0e6", 100), spec=C("#f3e8fa", 210)),
        "citrine": dict(
            dark=C("#8a5a1f"), mid=C("#c58c36"), light=C("#e1b45e"), hi=C("#f7dda0"),
            mid_hi=C("#d8a245"), edge=C("#5e3a12", 220), edge_hi=C("#f6dda5", 210),
            vein=C("#f7e4b0", 110), spec=C("#fff4cf", 220)),
        "rose": dict(
            dark=C("#9c6470"), mid=C("#c88c95"), light=C("#e3b9bc"), hi=C("#f6dfdc"),
            mid_hi=C("#d9a3a8"), edge=C("#70434e", 220), edge_hi=C("#f6dfdd", 200),
            vein=C("#fff3f0", 100), spec=C("#fff8f5", 220)),
        "tourmaline": dict(
            dark=C("#111717"), mid=C("#252d2b"), light=C("#3c4a45"), hi=C("#6d7d72"),
            mid_hi=C("#2e3834"), edge=C("#050707", 240), edge_hi=C("#83958a", 180),
            vein=C("#91a59a", 85), spec=C("#b7c9bd", 180)),
        "selenite": dict(
            dark=C("#b8a38c"), mid=C("#d7c6b2"), light=C("#f0e5d5"), hi=C("#fffaf1"),
            mid_hi=C("#e5d7c5"), edge=C("#8b7865", 210), edge_hi=C("#fffdf7", 220),
            vein=C("#ffffff", 110), spec=C("#ffffff", 235)),
        "fluorite": dict(
            dark=C("#2f5a56"), mid=C("#4e8b82"), light=C("#7cb8ab"), hi=C("#bce6d8"),
            mid_hi=C("#63a397"), edge=C("#1c3d3c", 220), edge_hi=C("#c3ebdf", 200),
            vein=C("#d3b6e4", 90), spec=C("#e9fff7", 210)),
        "sodalite": dict(
            dark=C("#1f3e63"), mid=C("#2f5f8c"), light=C("#5586ae"), hi=C("#9fc5da"),
            mid_hi=C("#41749e"), edge=C("#142947", 220), edge_hi=C("#c6ddea", 200),
            vein=C("#e6edf1", 130), spec=C("#eaf6fb", 210)),
        "labradorite": dict(
            dark=C("#2a3438"), mid=C("#3e4d4f"), light=C("#627579"), hi=C("#a7b9b4"),
            mid_hi=C("#4e6264"), edge=C("#161e20", 230), edge_hi=C("#b8d4d0", 190),
            vein=C("#72b7c9", 120), spec=C("#d8f0ec", 210)),
        "aventurine": dict(
            dark=C("#335c46"), mid=C("#4d8261"), light=C("#76a881"), hi=C("#b4d4ae"),
            mid_hi=C("#62956f"), edge=C("#223d2e", 220), edge_hi=C("#c6e4bd", 200),
            vein=C("#e4f4de", 110), spec=C("#f1fbef", 220)),
        "malachite": dict(
            dark=C("#123f31"), mid=C("#1f6a4c"), light=C("#3c9368"), hi=C("#88caa3"),
            mid_hi=C("#2b7f5b"), edge=C("#0a2b21", 230), edge_hi=C("#a9ddb9", 190),
            vein=C("#d5eedb", 80), spec=C("#e4f7e9", 200)),
        "carnelian": dict(
            dark=C("#7b2f1d"), mid=C("#ad4f2f"), light=C("#d38357"), hi=C("#efbd8d"),
            mid_hi=C("#c46540"), edge=C("#511b10", 230), edge_hi=C("#f2c899", 200),
            vein=C("#f6d5b1", 100), spec=C("#ffe7cc", 220)),
        "hematite": dict(
            dark=C("#202226"), mid=C("#3c4147"), light=C("#686e75"), hi=C("#b8bcc0"),
            mid_hi=C("#4c5158"), edge=C("#0d0f12", 240), edge_hi=C("#c6cacd", 190),
            vein=C("#dfe3e4", 70), spec=C("#eef1f1", 210)),
    }

    specs = [
        ("clear", "prism", (112, 180), 1),
        ("amethyst", "cluster", (150, 155), 2),
        ("citrine", "prism", (124, 150), 3),
        ("rose", "tumbled", (138, 112), 4),
        ("tourmaline", "prism", (66, 200), 5),
        ("selenite", "blade", (176, 104), 6),
        ("fluorite", "tumbled", (128, 122), 7),
        ("sodalite", "tumbled", (120, 98), 8),
        ("labradorite", "tumbled", (164, 90), 9),
        ("aventurine", "tumbled", (124, 108), 10),
        ("malachite", "banded", (112, 104), 11),
        ("carnelian", "tumbled", (112, 88), 12),
        ("hematite", "botryoidal", (136, 84), 13),
    ]

    thumbs = []
    for name, kind, size, seed in specs:
        path, im = render(name, kind, size, palettes[name], seed)
        thumbs.append((name, im))
        print(f"wrote {path} {im.size}")

    # preview sheet on a dark ground, same scale as the table approximately
    sheet = Image.new("RGB", (1200, 420), (14, 13, 12))
    x = 30
    for name, im in thumbs:
        h = 170
        w = int(im.width * h / im.height)
        tile = im.resize((w, h), Image.LANCZOS)
        sheet.paste(tile, (x, 60 + (170 - h) // 2), tile)
        ImageDraw.Draw(sheet).text((x, 300), name, fill=(200, 180, 150))
        x += w + 28
    sheet.save(PREVIEW, quality=90)
    print("preview", PREVIEW)


if __name__ == "__main__":
    main()