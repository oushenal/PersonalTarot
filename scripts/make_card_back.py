"""Draw a straight, plate-B-like card back.

The older back was a perspective crop of the painted deck. This redraw keeps the
same material language — dark blue-green leather, worn gold rules, diamond
medallion — but is authored flat, so every card back is straight.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(r"D:\AI相关\dsh\游戏尝试3\塔罗")
OUT = ROOT / "src" / "assets" / "cards" / "back.webp"
S = 3  # supersample scale
W, H = 600, 1000


def shade(hex_color: str, factor: float) -> tuple[int, int, int]:
    v = hex_color.lstrip("#")
    r, g, b = (int(v[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(max(0, min(255, int(c * factor))) for c in (r, g, b))


BASE = "#12201f"
MID = "#1a2a27"
LIGHT = "#263a34"
GOLD = "#c9a36a"
GOLD_HI = "#e6c58a"
GOLD_DARK = "#6d4e2a"
INK = "#070d0c"


def rounded(draw, box, radius, outline=None, width=1, fill=None):
    draw.rounded_rectangle(tuple(int(v * S) for v in box), radius=radius * S,
                           outline=outline, width=width * S, fill=fill)


def line(draw, pts, fill, width=1):
    draw.line([(int(x * S), int(y * S)) for x, y in pts], fill=fill, width=max(1, int(width * S)), joint="curve")


def polygon(draw, pts, fill, outline=None, width=1):
    draw.polygon([(int(x * S), int(y * S)) for x, y in pts], fill=fill)
    if outline:
        line(draw, pts + [pts[0]], outline, width)


def leather_texture(im):
    rnd = random.Random(1909)
    px = im.load()
    for y in range(0, H * S, 2):
        for x in range(0, W * S, 2):
            n = rnd.randint(-8, 8)
            r, g, b, a = px[x, y]
            px[x, y] = (max(0, r + n), max(0, g + n), max(0, b + n), a)
            if x + 1 < W * S:
                px[x + 1, y] = px[x, y]
            if y + 1 < H * S:
                px[x, y + 1] = px[x, y]
    # faint wide grain
    for _ in range(90):
        y = rnd.randrange(0, H * S)
        x = rnd.randrange(-100 * S, W * S)
        ln = rnd.randrange(40, 160) * S
        col = (rnd.randint(0, 12), rnd.randint(0, 14), rnd.randint(0, 12), rnd.randint(4, 12))
        ImageDraw.Draw(im).line((x, y, x + ln, y + rnd.randint(-3, 3)), fill=col, width=1)


def corner_scroll(draw, cx, cy, sx, sy):
    """A dense gold corner spray, mirrored into all four corners."""
    def X(v):
        return cx + sx * v

    def Y(v):
        return cy + sy * v
    for k, r in enumerate((34, 46, 58, 70)):
        xs = sorted((X(-r), X(r)))
        ys = sorted((Y(-r), Y(r)))
        box = (xs[0], ys[0], xs[1], ys[1])
        # each corner only draws the quadrant facing the card's interior
        if sx > 0 and sy > 0:
            start, end = 0, 90
        elif sx < 0 and sy > 0:
            start, end = 90, 180
        elif sx < 0 and sy < 0:
            start, end = 180, 270
        else:
            start, end = 270, 360
        draw.arc(tuple(int(v * S) for v in box), start, end,
                 fill=shade(GOLD, .82 - k * .09), width=max(1, 2 - k // 2) * S)
    # leaves along the diagonal
    for i, (u, v) in enumerate([(38, 58), (58, 38), (58, 78), (78, 58)]):
        pts = [(X(u - 7), Y(v)), (X(u), Y(v - 7)), (X(u + 7), Y(v)), (X(u), Y(v + 7))]
        polygon(draw, pts, fill=shade(GOLD, .30 + i * .05), outline=shade(GOLD, .72), width=1)
    # a little spiral bud
    xs = sorted((X(70), X(92)))
    ys = sorted((Y(70), Y(92)))
    draw.arc(tuple(int(v * S) for v in (xs[0], ys[0], xs[1], ys[1])),
             (0 if sx > 0 else 90), (90 if sy > 0 else 180),
             fill=GOLD_HI, width=2 * S)
    for r in (4, 10):
        xs = sorted((X(78 - r), X(78 + r)))
        ys = sorted((Y(78 - r), Y(78 + r)))
        draw.ellipse(tuple(int(v * S) for v in (xs[0], ys[0], xs[1], ys[1])),
                     outline=shade(GOLD, .64), width=1 * S)


def frame(draw):
    # outer leather edge
    rounded(draw, (12, 12, W - 12, H - 12), 26, fill=None, outline=shade(GOLD, .56), width=3)
    rounded(draw, (22, 22, W - 22, H - 22), 20, fill=None, outline=GOLD_DARK, width=2)
    # main double rule
    rounded(draw, (36, 36, W - 36, H - 36), 18, fill=None, outline=shade(GOLD, .92), width=3)
    rounded(draw, (48, 48, W - 48, H - 48), 14, fill=None, outline=shade(GOLD, .62), width=2)
    rounded(draw, (58, 58, W - 58, H - 58), 12, fill=None, outline=shade(GOLD, .40), width=1)
    # dot rule inside the frame
    for x in range(82, W - 78, 17):
        for y in (68, H - 68):
            draw.ellipse(tuple(int(v * S) for v in (x - 1.4, y - 1.4, x + 1.4, y + 1.4)), fill=shade(GOLD, .50))
    for y in range(82, H - 78, 17):
        for x in (68, W - 68):
            draw.ellipse(tuple(int(v * S) for v in (x - 1.4, y - 1.4, x + 1.4, y + 1.4)), fill=shade(GOLD, .50))

    for cx, cy, sx, sy in [(78, 78, 1, 1), (W - 78, 78, -1, 1),
                           (78, H - 78, 1, -1), (W - 78, H - 78, -1, -1)]:
        corner_scroll(draw, cx, cy, sx, sy)

    # top and bottom cartouche: diamond + small finials
    for cy in (112, H - 112):
        d = 44
        pts = [(W / 2, cy - d), (W / 2 + d, cy), (W / 2, cy + d), (W / 2 - d, cy)]
        polygon(draw, pts, fill=None, outline=shade(GOLD, .48), width=2)
        d2 = 29
        pts2 = [(W / 2, cy - d2), (W / 2 + d2, cy), (W / 2, cy + d2), (W / 2 - d2, cy)]
        polygon(draw, pts2, fill=None, outline=shade(GOLD, .82), width=2)
        draw.ellipse(tuple(int(v * S) for v in (W / 2 - 8, cy - 8, W / 2 + 8, cy + 8)),
                     outline=shade(GOLD_HI, .9), width=2 * S)
        draw.ellipse(tuple(int(v * S) for v in (W / 2 - 2, cy - 2, W / 2 + 2, cy + 2)),
                     fill=shade(GOLD_HI, .9))
        for sx in (-1, 1):
            line(draw, [(W / 2 + sx * 52, cy), (W / 2 + sx * 66, cy)], shade(GOLD, .55), 1)
            draw.ellipse(tuple(int(v * S) for v in (W / 2 + sx * 70 - 3, cy - 3, W / 2 + sx * 70 + 3, cy + 3)),
                         fill=shade(GOLD, .70))

    # side columns
    for cx in (88, W - 88):
        line(draw, [(cx, 300), (cx, H - 300)], shade(GOLD, .32), 1)
        for cy in (H * .37, H * .50, H * .63):
            d = 23
            polygon(draw, [(cx, cy - d), (cx + d, cy), (cx, cy + d), (cx - d, cy)],
                    fill=None, outline=shade(GOLD, .58), width=1)
            draw.ellipse(tuple(int(v * S) for v in (cx - 4, cy - 4, cx + 4, cy + 4)),
                         fill=shade(GOLD, .70))

    # central medallion: rosette, crescent, star
    cx, cy = W / 2, H / 2
    for d, w, a in [(126, 2, .36), (102, 2, .60), (80, 2, .82), (62, 1, .55)]:
        pts = []
        for i in range(16):
            ang = math.radians(i * 22.5 - 90)
            rad = d if i % 2 == 0 else d * .78
            pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
        polygon(draw, pts, fill=None, outline=shade(GOLD, a), width=w)
    # petals around the crescent
    for i in range(8):
        ang = math.radians(i * 45 - 90)
        px, py = cx + math.cos(ang) * 48, cy + math.sin(ang) * 48
        for rr, a in [(13, .70), (8, .40)]:
            draw.ellipse(tuple(int(v * S) for v in (px - rr, py - rr * .55, px + rr, py + rr * .55)),
                         outline=shade(GOLD, a), width=1 * S)
    # crescent
    draw.arc(tuple(int(v * S) for v in (cx - 34, cy - 34, cx + 34, cy + 34)),
             40, 320, fill=GOLD_HI, width=3 * S)
    draw.arc(tuple(int(v * S) for v in (cx - 22, cy - 39, cx + 46, cy + 28)),
             95, 265, fill=shade(GOLD, .62), width=1 * S)
    # star at the crescent's throat
    pts = []
    for i in range(8):
        ang = math.radians(i * 45)
        rr = 12 if i % 2 == 0 else 5
        pts.append((cx + 20 + math.cos(ang) * rr, cy - 8 + math.sin(ang) * rr))
    polygon(draw, pts, fill=shade(GOLD_HI, .95), outline=None)

    # wear: short scratches and dark flecks along the rules
    rnd = random.Random(77)
    for _ in range(120):
        side = rnd.choice([0, 1, 2, 3])
        if side == 0:
            x, y = rnd.randint(60, W - 60), 48
        elif side == 1:
            x, y = rnd.randint(60, W - 60), H - 48
        elif side == 2:
            x, y = 48, rnd.randint(60, H - 60)
        else:
            x, y = W - 48, rnd.randint(60, H - 60)
        line(draw, [(x, y), (x + rnd.randint(-7, 7), y + rnd.randint(-2, 2))],
             (rnd.randint(100, 170), rnd.randint(75, 130), rnd.randint(38, 80), rnd.randint(15, 45)), 1)


def main():
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # card body, with a soft top-light gradient
    rounded(d, (8, 8, W - 8, H - 8), 26, fill=BASE)
    grad = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(H * S):
        t = y / (H * S)
        col = tuple(int(shade(BASE, 1.18 - .28 * t)[i] * .35 + shade(MID, 1.1)[i] * .65) for i in range(3))
        gd.line((0, y, W * S, y), fill=col + (255,))
    mask = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((8 * S, 8 * S, (W - 8) * S, (H - 8) * S), radius=26 * S, fill=255)
    im = Image.composite(grad, im, mask)
    d = ImageDraw.Draw(im)

    leather_texture(im)
    # subtle central vignette
    vig = Image.new("L", (W * S, H * S), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse((-W * S * .15, -H * S * .1, W * S * 1.15, H * S * 1.1), fill=80)
    vig = vig.filter(ImageFilter.GaussianBlur(80 * S))
    dark = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 120))
    im = Image.composite(dark, im, vig.point(lambda v: int(v * .55)))
    d = ImageDraw.Draw(im)

    frame(d)

    # outer bevel / inner shadow
    bevel = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bevel)
    bd.rounded_rectangle((10 * S, 10 * S, (W - 10) * S, (H - 10) * S), radius=24 * S,
                         outline=(230, 210, 170, 55), width=2 * S)
    bevel = bevel.filter(ImageFilter.GaussianBlur(1.2 * S))
    im = Image.alpha_composite(im, bevel)

    im = im.resize((W, H), Image.LANCZOS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(OUT, "WEBP", quality=92, method=6)
    print(f"wrote {OUT} {im.size}")


if __name__ == "__main__":
    main()