"""Generate the visual direction board v0.2 for 霁 (Ji)."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "references" / "images"
OUT = ROOT / "references" / "视觉方向板.png"

W, H = 1800, 3140
BG = (10, 9, 8)
INK = (233, 217, 195)
BODY = (190, 171, 149)
MUTED = (169, 151, 127)
FAINT = (142, 127, 107)
CAPTION = (150, 134, 114)
GOLD = (201, 159, 99)
WAX = (232, 192, 138)
OXBLOOD = (43, 20, 23)
DEEPRED = (67, 31, 34)
COOL = (129, 142, 148)

SERIF = r"C:\Windows\Fonts\NotoSerifSC-VF.ttf"
SANS = r"C:\Windows\Fonts\NotoSansSC-VF.ttf"
UNCIAL = str(ROOT / "src" / "assets" / "fonts" / "UncialAntiqua-Regular.ttf")
CORMORANT = str(ROOT / "src" / "assets" / "fonts" / "CormorantUnicase-Regular.ttf")


def f_serif(size):
    return ImageFont.truetype(SERIF, size=size)


def f_sans(size):
    return ImageFont.truetype(SANS, size=size)


def f_uncial(size):
    return ImageFont.truetype(UNCIAL, size=size)


def f_cormorant(size):
    return ImageFont.truetype(CORMORANT, size=size)


def subtitle(draw, xy, size=50, fill=(224, 201, 168)):
    """Legible uncial-adjacent line: Cormorant for the sentence, Uncial for 'seek for?'."""
    x, y = xy
    f1 = f_cormorant(int(size * 1.06))
    f2 = f_uncial(int(size * 0.98))
    a, b = "What do you ", "seek for?"
    draw.text((x, y), a, font=f1, fill=fill)
    x += draw.textlength(a, font=f1)
    draw.text((x, y - 3), b, font=f2, fill=fill)


def tracked(draw, xy, text, font, fill, tracking=0.0):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + tracking
    return x


def wrap(draw, text, font, max_width):
    lines = []
    for paragraph in text.split("\n"):
        cur = ""
        for ch in paragraph:
            test = cur + ch
            if draw.textlength(test, font=font) <= max_width:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                cur = ch
        if cur:
            lines.append(cur)
    return lines


def body(draw, xy, text, font, fill, max_width, line_height):
    x, y = xy
    for line in wrap(draw, text, font, max_width):
        draw.text((x, y), line, font=font, fill=fill)
        y += line_height
    return y


def fit(path, size, centering=(0.5, 0.5)):
    im = Image.open(path).convert("RGB")
    return ImageOps.fit(im, size, method=Image.LANCZOS, centering=centering)


def overlay_gradient(im, stops):
    w, h = im.size
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    for i in range(h):
        t = i / max(h - 1, 1)
        for j in range(len(stops) - 1):
            p0, c0 = stops[j]
            p1, c1 = stops[j + 1]
            if p0 <= t <= p1:
                k = (t - p0) / max(p1 - p0, 1e-6)
                c = tuple(int(c0[n] + (c1[n] - c0[n]) * k) for n in range(4))
                break
        else:
            c = stops[-1][1]
        arr[i, :, :] = c
    return Image.alpha_composite(im.convert("RGBA"), Image.fromarray(arr, "RGBA")).convert("RGB")


def side_gradient(im, stops):
    w, h = im.size
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    for i in range(w):
        t = i / max(w - 1, 1)
        for j in range(len(stops) - 1):
            p0, c0 = stops[j]
            p1, c1 = stops[j + 1]
            if p0 <= t <= p1:
                k = (t - p0) / max(p1 - p0, 1e-6)
                c = tuple(int(c0[n] + (c1[n] - c0[n]) * k) for n in range(4))
                break
        else:
            c = stops[-1][1]
        arr[:, i, :] = c
    return Image.alpha_composite(im.convert("RGBA"), Image.fromarray(arr, "RGBA")).convert("RGB")


def grain(im, amount=3.0):
    arr = np.asarray(im).astype(np.float32)
    noise = np.random.default_rng(11).normal(0, amount, (im.height, im.width, 1))
    return Image.fromarray(np.clip(arr + noise, 0, 255).astype(np.uint8), "RGB")


def glow_layer(size, center, radius, color=(255, 171, 92), strength=120):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    dist = np.sqrt((xx - center[0]) ** 2 + (yy - center[1]) ** 2)
    falloff = np.clip(1.0 - dist / radius, 0, 1) ** 2.1
    a = (falloff * strength).astype(np.uint8)
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    arr[:, :, 0], arr[:, :, 1], arr[:, :, 2] = color
    arr[:, :, 3] = a
    return Image.fromarray(arr, "RGBA")


def paste_rounded(base, im, xy, size, radius=0, opacity=255):
    im = ImageOps.fit(im.convert("RGBA"), size, method=Image.LANCZOS)
    if opacity < 255:
        alpha = im.getchannel("A").point(lambda v: v * opacity // 255)
        im.putalpha(alpha)
    if radius:
        mask = Image.new("L", size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, size[0], size[1]], radius=radius, fill=255)
        im.putalpha(Image.composite(im.getchannel("A"), Image.new("L", size, 0), mask))
    base.paste(im, xy, im)


def candle(draw, im, x, y, scale=1.0):
    body_w = int(24 * scale)
    body_h = int(92 * scale)
    draw.ellipse([x - 40 * scale, y - 11 * scale, x + 40 * scale, y + 11 * scale], fill=(47, 32, 24), outline=(91, 64, 42))
    draw.rectangle([x - 32 * scale, y - 26 * scale, x + 32 * scale, y], fill=(42, 29, 22))
    draw.rounded_rectangle([x - body_w / 2, y - body_h, x + body_w / 2, y - 9 * scale], radius=5, fill=(207, 171, 128))
    draw.rectangle([x - body_w / 2, y - body_h, x - body_w / 2 + 7, y - 9 * scale], fill=(235, 199, 154))
    draw.line([x, y - body_h, x, y - body_h - 8 * scale], fill=(29, 22, 17), width=max(1, int(1.2 * scale)))
    fh, fw = 42 * scale, 15 * scale
    draw.polygon([(x, y - body_h - fh), (x + fw, y - body_h - fh * 0.3), (x, y - body_h + 4), (x - fw, y - body_h - fh * 0.3)], fill=(255, 198, 116))
    draw.polygon([(x, y - body_h - fh * 0.68), (x + fw * 0.52, y - body_h - fh * 0.2), (x, y - body_h + 2), (x - fw * 0.52, y - body_h - fh * 0.2)], fill=(255, 240, 190))
    draw.ellipse([x - fw * 0.34, y - body_h - fh * 0.52, x + fw * 0.34, y - body_h - fh * 0.12], fill=(255, 252, 225))
    im.paste(glow_layer(im.size, (x, y - body_h - fh * 0.4), 270 * scale, strength=125), (0, 0), glow_layer(im.size, (x, y - body_h - fh * 0.4), 270 * scale, strength=125))


def deck(draw, x, y, scale=1.0):
    w, h = 92 * scale, 148 * scale
    for i in range(7):
        off = i * 2.2
        draw.rounded_rectangle([x - w / 2 + off, y - h + off, x + w / 2 + off, y + off], radius=5,
                               fill=(48 + i * 2, 27 + i, 25 + i), outline=(92, 62, 41), width=1)
    draw.rounded_rectangle([x - w / 2, y - h, x + w / 2, y], radius=5, fill=(67, 34, 32), outline=(158, 114, 69), width=2)
    draw.rectangle([x - w * 0.30, y - h * 0.76, x + w * 0.30, y - h * 0.22], outline=(181, 137, 82), width=1)
    draw.ellipse([x - 5, y - h * 0.52, x + 5, y - h * 0.45], fill=GOLD)
    draw.arc([x - 17, y - h * 0.40, x + 17, y - h * 0.28], 200, 340, fill=(145, 103, 66), width=1)


def crystal(draw, im, x, y, scale=1.0, color=(188, 180, 168), label=None, shape="point"):
    """Small crystal silhouettes: point, cluster, tumbled, column, blade, slab, octahedron, botryoidal."""
    s = scale
    light = tuple(min(255, c + 18) for c in color)
    dark = tuple(max(0, c - 22) for c in color)
    edge = (221, 210, 194)

    if shape == "cluster":
        for ox, oy, ss in ((-18, 4, 0.56), (0, -10, 0.78), (17, 7, 0.50)):
            crystal(draw, im, x + ox * s, y + oy * s, s * ss, color, None, "point")
    elif shape == "tumbled":
        draw.ellipse([x - 26 * s, y - 22 * s, x + 22 * s, y + 2 * s], fill=color, outline=edge)
        draw.arc([x - 20 * s, y - 18 * s, x + 10 * s, y - 2 * s], 200, 300, fill=light, width=max(1, int(1.2 * s)))
    elif shape == "column":
        draw.polygon([(x - 12 * s, y), (x - 8 * s, y - 64 * s), (x + 8 * s, y - 64 * s), (x + 12 * s, y)],
                     fill=color, outline=edge)
        for off in (-4, 0, 4):
            draw.line([(x + off * s, y - 60 * s), (x + off * 0.7 * s, y - 4 * s)], fill=dark, width=max(1, int(0.9 * s)))
        draw.polygon([(x - 8 * s, y - 64 * s), (x + 8 * s, y - 64 * s), (x + 5 * s, y - 72 * s), (x - 5 * s, y - 72 * s)],
                     fill=light, outline=edge)
    elif shape == "blade":
        draw.polygon([(x - 20 * s, y), (x - 7 * s, y - 80 * s), (x + 9 * s, y - 72 * s), (x + 17 * s, y)],
                     fill=color, outline=edge)
        draw.line([(x - 3 * s, y - 74 * s), (x + 1 * s, y - 4 * s)], fill=light, width=max(1, int(1.2 * s)))
    elif shape == "slab":
        draw.polygon([(x - 28 * s, y - 8 * s), (x - 12 * s, y - 34 * s), (x + 25 * s, y - 25 * s), (x + 30 * s, y)],
                     fill=color, outline=edge)
        draw.line([(x - 12 * s, y - 30 * s), (x + 24 * s, y - 22 * s)], fill=light, width=max(1, int(1.1 * s)))
        draw.line([(x + 2 * s, y - 34 * s), (x + 9 * s, y - 3 * s)], fill=dark, width=max(1, int(0.9 * s)))
    elif shape == "octahedron":
        draw.polygon([(x, y - 62 * s), (x + 22 * s, y - 28 * s), (x, y), (x - 22 * s, y - 28 * s)],
                     fill=color, outline=edge)
        draw.polygon([(x, y - 62 * s), (x + 22 * s, y - 28 * s), (x, y - 28 * s)], fill=light)
        draw.polygon([(x, y - 62 * s), (x - 22 * s, y - 28 * s), (x, y - 28 * s)], fill=dark)
        draw.line([(x, y - 62 * s), (x, y)], fill=edge, width=1)
    elif shape == "botryoidal":
        for ox, oy, rr in ((-14, -6, 15), (6, -14, 17), (16, 2, 12), (-2, 0, 13)):
            draw.ellipse([x + ox * s - rr * s, y + oy * s - rr * s, x + ox * s + rr * s, y + oy * s + rr * s],
                         fill=color, outline=dark)
        draw.ellipse([x - 8 * s, y - 20 * s, x + 2 * s, y - 10 * s], fill=light)
    else:
        pts = [(x, y - 68 * s), (x + 20 * s, y - 40 * s), (x + 15 * s, y), (x - 16 * s, y), (x - 22 * s, y - 40 * s)]
        draw.polygon(pts, fill=color, outline=edge)
        draw.polygon([(x, y - 68 * s), (x + 20 * s, y - 40 * s), (x + 3 * s, y - 7 * s)], fill=light)
        draw.polygon([(x, y - 68 * s), (x - 22 * s, y - 40 * s), (x - 4 * s, y - 7 * s)], fill=dark)
        draw.line([(x, y - 66 * s), (x + 2 * s, y - 6 * s)], fill=(238, 228, 211), width=1)

    if label:
        draw.text((x - 34, y + 10), label, font=f_sans(12), fill=CAPTION)


def incense(draw, im, x, y, scale=1.0):
    draw.rounded_rectangle([x - 16 * scale, y - 20 * scale, x + 16 * scale, y], radius=6, fill=(59, 46, 34), outline=(112, 80, 50))
    draw.ellipse([x - 20 * scale, y - 26 * scale, x + 20 * scale, y - 13 * scale], fill=(46, 35, 27), outline=(103, 72, 46))
    draw.line([(x, y - 22 * scale), (x, y - 92 * scale)], fill=(123, 88, 55), width=max(1, int(1.2 * scale)))
    pts = []
    for t in np.linspace(0, 1, 40):
        px = x + math.sin(t * 5.1) * 28 * t - t * 26
        py = y - 94 * scale - t * 200 * scale
        pts.append((px, py))
    for width, alpha in ((7, 26), (3, 42), (1, 90)):
        layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.line(pts, fill=(205, 198, 186, alpha), width=width, joint="curve")
        im.paste(layer, (0, 0), layer)


def feather(im, x, y, scale=1.0, angle=-18):
    layer = Image.new("RGBA", (int(280 * scale), int(150 * scale)), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ox, oy = 28 * scale, 108 * scale
    ld.line([(ox, oy), (232 * scale, 38 * scale)], fill=(154, 123, 84), width=max(1, int(2 * scale)))
    for i in range(14):
        t = 0.16 + i * 0.055
        bx, by = ox + (232 * scale - ox) * t, oy + (38 * scale - oy) * t
        spread = 30 * scale * math.sin(t * math.pi)
        ld.line([(bx, by), (bx + spread * 0.55, by - spread)], fill=(100, 78, 56, 180), width=max(1, int(1.2 * scale)))
        ld.line([(bx, by), (bx + spread * 0.4, by + spread * 0.55)], fill=(92, 71, 51, 150), width=max(1, int(1.2 * scale)))
    layer = layer.rotate(angle, expand=True, resample=Image.BICUBIC)
    im.paste(layer, (int(x), int(y)), layer)


def table_map(board):
    """A 16:9 top-down composition map, drawn rather than photographed."""
    x0, y0, x1, y1 = 96, 1180, 1704, 1970
    tw, th = x1 - x0, y1 - y0
    table = Image.new("RGB", (tw, th), (38, 19, 22))
    arr = np.asarray(table).astype(np.float32)
    yy, xx = np.mgrid[0:th, 0:tw]
    # warm pool around the candle, falling to near-black at the cloth edge
    dist = np.sqrt((xx - 280) ** 2 + (yy - 210) ** 2)
    warm = np.clip(1.0 - dist / 760, 0, 1) ** 1.7
    yy2, xx2 = np.mgrid[0:th, 0:tw]
    edge = np.clip(np.minimum.reduce([xx2 / 100, (tw - xx2) / 100, yy2 / 90, (th - yy2) / 90]), 0, 1)
    base = 0.46 + 0.54 * edge
    r = arr[:, :, 0] * base + warm * 54
    g = arr[:, :, 1] * base + warm * 28
    b = arr[:, :, 2] * base + warm * 18
    table = Image.fromarray(np.clip(np.dstack([r, g, b]), 0, 255).astype(np.uint8), "RGB")
    board.paste(table, (x0, y0))
    d = ImageDraw.Draw(board, "RGBA")
    d.rounded_rectangle([x0, y0, x1, y1], radius=8, outline=(92, 60, 44, 210), width=2)
    d.rounded_rectangle([x0 + 14, y0 + 14, x1 - 14, y1 - 14], radius=4, outline=(120, 84, 58, 80), width=1)

    # cloth folds
    for i in range(7):
        yy0 = y0 + 100 + i * 92
        pts = [(x0 + 20, yy0 + 12 * math.sin(i)), (x0 + tw * 0.38, yy0 - 8), (x0 + tw * 0.7, yy0 + 10), (x1 - 20, yy0 - 4)]
        d.line(pts, fill=(96, 52, 42, 34), width=2)

    # corner stones
    crystal(d, board, x0 + 94, y0 + 92, 0.86, (206, 202, 190), shape="point")
    d.text((x0 + 58, y0 + 150), "白水晶 · 左上", font=f_sans(12), fill=CAPTION)
    crystal(d, board, x1 - 94, y0 + 92, 0.82, (143, 111, 175), shape="cluster")
    d.text((x1 - 130, y0 + 150), "紫水晶 · 右上", font=f_sans(12), fill=CAPTION)
    crystal(d, board, x0 + 96, y1 - 86, 0.8, (63, 62, 64), shape="column")
    d.text((x0 + 54, y1 - 128), "黑碧玺 · 左下", font=f_sans(12), fill=CAPTION)
    crystal(d, board, x1 - 96, y1 - 86, 0.8, (203, 168, 87), shape="point")
    d.text((x1 - 138, y1 - 128), "黄水晶 · 右下", font=f_sans(12), fill=CAPTION)

    # crystal tray (the 13 stones, nine visible in the tray)
    tx, ty = x1 - 388, y0 + 350
    d.ellipse([tx, ty, tx + 210, ty + 112], fill=(50, 36, 27), outline=(128, 92, 60), width=2)
    d.ellipse([tx + 12, ty + 12, tx + 198, ty + 100], outline=(164, 120, 76, 90), width=1)
    tray_stones = [
        (-70, 58, (206, 202, 190), "point"), (-36, 48, (143, 111, 175), "cluster"),
        (0, 58, (203, 168, 87), "point"), (34, 46, (178, 89, 61), "tumbled"),
        (68, 57, (221, 164, 177), "tumbled"), (-52, 82, (63, 62, 64), "column"),
        (-16, 79, (199, 193, 178), "blade"), (22, 81, (94, 137, 94), "tumbled"),
        (58, 82, (62, 121, 100), "botryoidal"),
    ]
    for ox, oy, col, shp in tray_stones:
        crystal(d, board, tx + 105 + ox, ty + oy, 0.23, col, shape=shp)
    d.text((tx + 6, ty + 120), "可选水晶 · 13 颗（示意 9 颗）", font=f_sans(11), fill=CAPTION)

    # candle upper left
    candle(d, board, x0 + 310, y0 + 238, 1.0)
    d.text((x0 + 272, y0 + 262), "烛台 · 左上", font=f_sans(12), fill=CAPTION)
    # arrow from top edge
    d.line([(x0 + 310, y0 + 34), (x0 + 310, y0 + 158)], fill=(211, 174, 123, 105), width=1)
    d.polygon([(x0 + 310, y0 + 158), (x0 + 305, y0 + 148), (x0 + 315, y0 + 148)], fill=(211, 174, 123, 145))
    d.text((x0 + 326, y0 + 66), "手从画面上缘进入", font=f_sans(12), fill=(196, 164, 120))

    # deck center
    deck(d, x0 + tw // 2, y0 + th // 2 + 20, 1.2)
    d.text((x0 + tw // 2 - 40, y0 + th // 2 + 44), "牌堆 · 中央", font=f_sans(12), fill=CAPTION)

    # incense upper right + smoke
    incense(d, board, x1 - 250, y0 + 196, 0.9)
    d.text((x1 - 312, y0 + 220), "鼠尾草 · 右上", font=f_sans(12), fill=CAPTION)

    # feather right
    feather(board, x1 - 244, y0 + 548, 0.92, -18)
    d.text((x1 - 238, y0 + 692), "羽毛笔 · 右侧", font=f_sans(12), fill=CAPTION)

    # dried flowers lower right
    for i, ang in enumerate((-24, -8, 12, 30)):
        sx, sy = x1 - 150, y1 - 150
        ex, ey = sx + math.sin(math.radians(ang)) * 52, sy - 118
        d.line([(sx, sy), (ex, ey)], fill=(88, 63, 44, 220), width=2)
        d.ellipse([ex - 8, ey - 8, ex + 8, ey + 8], fill=(105, 71, 48, 230), outline=(149, 104, 64, 230))
    d.text((x1 - 220, y1 - 128), "干花 · 右下", font=f_sans(12), fill=CAPTION)

    # small UI hint bottom left
    d.text((x0 + 54, y1 - 92), "轻抽一张", font=f_serif(24), fill=(225, 205, 178))
    d.text((x0 + 54, y1 - 56), "展开牌阵", font=f_serif(24), fill=(186, 166, 143))
    d.line([(x0 + 54, y1 - 64), (x0 + 54 + 116, y1 - 64)], fill=(160, 121, 73, 180), width=1)

    # composition note
    d.text((x0 + 24, y0 - 34), "16:9 · 桌面安全框 / 1920 × 1080", font=f_sans(12), fill=GOLD)


def main():
    board = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(board)

    # ---- header
    tracked(d, (96, 58), "霁", f_serif(21), GOLD, 4)
    d.text((96, 92), "TAROT  /  VISUAL DIRECTION 02", font=f_sans(12), fill=FAINT)
    d.text((W - 430, 60), "2026.11 · 方向稿 v0.2 · 16:9 桌面优先", font=f_sans(13), fill=MUTED)
    d.line([96, 128, W - 96, 128], fill=(54, 46, 38), width=1)

    # ---- title
    tracked(d, (96, 150), "霁", f_serif(210), INK, 0)
    d.text((96, 390), "所求何物？因何而来？", font=f_serif(38), fill=BODY)
    subtitle(d, (100, 448), 50, (224, 201, 168))
    d.text((102, 520), "A quiet table, one candle, and a deck that waits.", font=f_sans(16), fill=CAPTION)

    # ---- hero
    hero = fit(IMG / "paintings" / "la_tour_magdalene.jpg", (1608, 560), (0.46, 0.28))
    hero = side_gradient(hero, [(0.0, (10, 9, 8, 235)), (0.34, (10, 9, 8, 70)), (1.0, (10, 9, 8, 120))])
    hero = overlay_gradient(hero, [(0.0, (10, 9, 8, 0)), (0.58, (10, 9, 8, 10)), (1.0, (10, 9, 8, 236))])
    board.paste(hero, (96, 566))
    d.rectangle([96, 566, 96 + 1608, 566 + 560], outline=(56, 46, 37), width=1)
    d.text((132, 1044), "光只解释它碰到的部分。其余交给暗处。", font=f_serif(27), fill=(224, 203, 175))
    d.text((132, 1086), "参考：Georges de La Tour, The Penitent Magdalene · public domain", font=f_sans(12), fill=(130, 116, 100))

    # ---- section 1: table
    y = 1136
    tracked(d, (96, y), "0 1", f_sans(13), GOLD, 3)
    d.text((160, y - 6), "桌面构图", font=f_serif(34), fill=INK)
    d.text((W - 680, y + 2), "所有道具先在场；手只做一件事：把烛台放到左上。", font=f_sans(14), fill=MUTED)
    table_map(board)

    # ---- section 2: crystals + type
    y = 2040
    tracked(d, (96, y), "0 2", f_sans(13), GOLD, 3)
    d.text((160, y - 6), "四角水晶与字", font=f_serif(34), fill=INK)
    d.text((W - 720, y + 2), "水晶是读法的语气，不是属性加成。", font=f_sans(14), fill=MUTED)

    # selected four
    sel = [
        ("白水晶", "放大能量", (206, 202, 190), "point"),
        ("紫水晶", "平静心神", (143, 111, 175), "cluster"),
        ("黑碧玺", "抵御负能", (63, 62, 64), "column"),
        ("黄水晶", "招财聚气", (203, 168, 87), "point"),
    ]
    for i, (name, fn, col, shp) in enumerate(sel):
        x = 96 + i * 270
        crystal(d, board, x + 70, y + 170, 0.82, col, shape=shp)
        d.text((x + 8, y + 194), name, font=f_serif(18), fill=INK)
        d.text((x + 8, y + 220), fn, font=f_sans(12), fill=CAPTION)

    # all 13 tiny stones
    names = ["白水晶", "紫水晶", "黄水晶", "红玉髓", "粉晶", "黑碧玺", "透石膏",
             "绿东陵", "孔雀石", "拉长石", "苏打石", "赤铁矿", "萤石"]
    cols = [(206, 202, 190), (143, 111, 175), (203, 168, 87), (178, 89, 61), (221, 164, 177),
            (63, 62, 64), (199, 193, 178), (94, 137, 94), (62, 121, 100), (103, 113, 139),
            (151, 145, 160), (91, 77, 71), (91, 161, 149)]
    shapes = ["point", "cluster", "point", "tumbled", "tumbled", "column", "blade",
              "tumbled", "botryoidal", "slab", "cluster", "botryoidal", "octahedron"]
    for i, (name, col, shp) in enumerate(zip(names, cols, shapes)):
        x = 96 + i * 122
        crystal(d, board, x + 34, y + 338, 0.34, col, shape=shp)
        d.text((x - 4, y + 356), name, font=f_sans(11), fill=CAPTION)

    # type block
    tx = 1210
    d.text((tx, y + 40), "字", font=f_serif(112), fill=(208, 185, 155))
    body(d, (tx + 146, y + 54),
         "宋体为骨，留白为气。\n"
         "标题与牌阵标签用宋体；正文用无衬线。\n"
         "英文副题只用 Uncial Antiqua，且只出现一次。\n"
         "标签透明度 78%，加极淡暗影，保证可读。",
         f_sans(15), MUTED, 480, 26)
    subtitle(d, (tx + 146, y + 180), 30, (222, 197, 162))
    d.text((tx + 146, y + 226), "Cormorant Unicase + Uncial Antiqua · OFL", font=f_sans(11), fill=FAINT)

    # palette
    palette = [
        ("#0A0908", "墨黑", (10, 9, 8)),
        ("#2B1417", "酒红", (43, 20, 23)),
        ("#6B3B2E", "旧木", (107, 59, 46)),
        ("#C99F63", "烛金", (201, 159, 99)),
        ("#E9D9C3", "纸白", (233, 217, 195)),
        ("#A9977F", "灰烬", (169, 151, 127)),
    ]
    for i, (hexv, name, col) in enumerate(palette):
        x = 96 + i * 136
        d.rectangle([x, y + 424, x + 116, y + 486], fill=col, outline=(58, 49, 40), width=1)
        d.text((x, y + 496), name, font=f_serif(15), fill=INK)
        d.text((x, y + 518), hexv, font=f_sans(11), fill=CAPTION)

    # ---- section 3: cards + labels
    y = 2640
    tracked(d, (96, y), "0 3", f_sans(13), GOLD, 3)
    d.text((160, y - 6), "牌与漂浮的字", font=f_serif(34), fill=INK)
    body(d, (96, y + 58),
         "牌先背面朝上。摆好之后，牌阵的名字才慢慢浮出来。\n"
         "标签不是 UI 贴纸，是桌面上的一层薄雾：竖排、细字、78% 透明度、极淡暗影。",
         f_sans(15), MUTED, 820, 27)

    card_w, card_h = 168, 278
    start_x = 1070
    labels = [("过", "去"), ("现", "在"), ("未", "来")]
    for i in range(3):
        x = start_x + i * (card_w + 22)
        layer = Image.new("RGBA", (card_w, 158), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        for j, ch in enumerate(labels[i]):
            ld.text((card_w // 2 - 13, 2 + j * 38), ch, font=f_serif(28), fill=(236, 205, 164, 200))
        layer = layer.filter(ImageFilter.GaussianBlur(0.45))
        # shadow
        sh = layer.filter(ImageFilter.GaussianBlur(2.0))
        board.paste(sh, (x, y + 22), sh)
        board.paste(layer, (x, y + 20), layer)
        src = fit(IMG / "cards" / ["rws_moon.jpg", "rws_star.jpg", "rws_high_priestess.jpg"][i], (card_w, card_h),
                  (0.5, 0.45) if i < 2 else (0.5, 0.35))
        src = Image.blend(src, Image.new("RGB", src.size, (42, 27, 24)), 0.08)
        src = overlay_gradient(src, [(0.0, (255, 190, 110, 12)), (1.0, (0, 0, 0, 65))])
        board.paste(src, (x, y + 96))
        d.rectangle([x, y + 96, x + card_w, y + 96 + card_h], outline=(95, 72, 52), width=1)
        d.text((x, y + 398), "RWS 1909 · public domain", font=f_sans(10), fill=FAINT)

    # ---- closing / sources
    d.line([96, 3074, W - 96, 3074], fill=(54, 46, 38), width=1)
    d.text((96, 3092), "参考图仅作方向讨论；最终场景、道具、牌背需重新绘制。来源与许可见 references/manifest.json。", font=f_sans(11), fill=(120, 107, 91))
    d.text((W - 150, 3092), "V0.2", font=f_sans(11), fill=GOLD)

    board = grain(board, 2.8)
    board.save(OUT, quality=94)
    print(f"wrote {OUT} {board.size}")


if __name__ == "__main__":
    main()