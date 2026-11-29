"""Visual proof for 霁: three 1920x1080 style frames + a 2s stepped animatic.

Everything is drawn locally with Pillow/numpy. The point is art direction and
composition, not final production assets: cloth, flame, smoke and the glove are
procedural stand-ins for painted layers.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "references" / "images"
OUT = ROOT / "references" / "styleframes"
OUT.mkdir(parents=True, exist_ok=True)

SERIF = "C:/Windows/Fonts/NotoSerifSC-VF.ttf"
SANS = "C:/Windows/Fonts/NotoSansSC-VF.ttf"
CORM = str(ROOT / "src" / "assets" / "fonts" / "CormorantUnicase-Regular.ttf")
UNCIAL = str(ROOT / "src" / "assets" / "fonts" / "UncialAntiqua-Regular.ttf")

INK = (246, 232, 213)
BODY = (190, 171, 149)
MUTED = (169, 151, 127)
FAINT = (142, 127, 107)
GOLD = (201, 159, 99)
GOLD_LIGHT = (232, 192, 138)
OXBLOOD = (58, 24, 26)
NEAR_BLACK = (8, 7, 6)

W, H = 1920, 1080


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def draw_subtitle(d, xy, size=34, fill=(222, 195, 160)):
    """Cormorant carries the sentence; Uncial carries 'seek for?'."""
    x, y = xy
    f1 = font(CORM, int(size * 1.05))
    f2 = font(UNCIAL, int(size * 0.95))
    a, b = "What do you ", "seek for?"
    d.text((x, y), a, font=f1, fill=fill)
    x += d.textlength(a, font=f1)
    d.text((x, y - 2), b, font=f2, fill=fill)


def rounded_line(draw: ImageDraw.ImageDraw, pts, width, fill):
    draw.line(pts, fill=fill, width=width, joint="curve")
    for x, y in (pts[0], pts[-1]):
        r = width / 2
        draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def radial_layer(w: int, h: int, center, radius: float, color, strength: float = 1.0) -> Image.Image:
    """A black image with a coloured radial falloff, for screen blending."""
    cx, cy = center
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / max(radius, 1)
    fall = np.clip(1 - d, 0, 1) ** 2.0
    arr = np.zeros((h, w, 3), dtype=np.float32)
    for i in range(3):
        arr[..., i] = fall * color[i] * strength
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def add_glow(im: Image.Image, center, radius, color, strength=1.0) -> Image.Image:
    return ImageChops.screen(im, radial_layer(im.width, im.height, center, radius, color, strength))


def vignette(im: Image.Image, amount=0.55, power=2.2) -> Image.Image:
    w, h = im.size
    yy, xx = np.mgrid[0:h, 0:w]
    nx = (xx - w / 2) / (w / 2)
    ny = (yy - h / 2) / (h / 2)
    d = np.sqrt(nx * nx + ny * ny)
    mask = np.clip(1 - amount * (d ** power), 0, 1)
    arr = np.asarray(im).astype(np.float32) * mask[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def grain(im: Image.Image, amount=4.2, seed=4) -> Image.Image:
    rng = np.random.default_rng(seed)
    arr = np.asarray(im).astype(np.float32)
    arr += rng.normal(0, amount, (im.height, im.width, 1))
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def cloth_texture(w: int, h: int, seed: int = 4, base=(29, 12, 14), light=(96, 38, 35)) -> Image.Image:
    """Oxblood velvet with broad folds and a fine weave."""
    rng = np.random.default_rng(seed)
    # low-frequency noise, upscaled smoothly
    small = rng.normal(0, 1, (max(8, h // 24), max(8, w // 24)))
    noise = np.asarray(Image.fromarray(((small - small.min()) / (np.ptp(small) + 1e-6) * 255).astype(np.uint8))
                       .resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    fold = (0.50 + 0.26 * np.sin(xx / 118 + 0.85 * np.sin(yy / 210))
            + 0.14 * np.sin(yy / 77 + xx / 340)
            + 0.08 * np.sin((xx + yy) / 41))
    weave = 0.022 * np.sin(xx * 2.2) + 0.018 * np.sin(yy * 2.6)
    v = np.clip(0.12 + 0.62 * fold + 0.20 * noise + weave, 0, 1)
    arr = np.zeros((h, w, 3), dtype=np.float32)
    for i in range(3):
        arr[..., i] = base[i] + (light[i] - base[i]) * v
    # broad warm pool upper-left
    d = np.sqrt((xx - w * 0.22) ** 2 + (yy - h * 0.18) ** 2) / (w * 0.85)
    warm = np.clip(1 - d, 0, 1) ** 2
    arr[..., 0] += warm * 34
    arr[..., 1] += warm * 13
    arr[..., 2] += warm * 4
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    return im.filter(ImageFilter.GaussianBlur(1.2))


def shadow(im: Image.Image, center, size, opacity=150, blur=16) -> Image.Image:
    layer = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(layer)
    cx, cy = center
    sw, sh = size
    d.ellipse((cx - sw / 2, cy - sh / 2, cx + sw / 2, cy + sh / 2), fill=opacity)
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    black = Image.new("RGB", im.size, (0, 0, 0))
    return Image.composite(black, im, layer.point(lambda v: int(v * 0.9)))


def load_card(path: Path, size, warm=0.14) -> Image.Image:
    im = Image.open(path).convert("RGB")
    im = ImageOps.fit(im, size, method=Image.Resampling.LANCZOS)
    sep = ImageOps.colorize(ImageOps.grayscale(im), (24, 13, 10), (236, 210, 176))
    im = Image.blend(im, sep, warm)
    im = ImageEnhance.Color(im).enhance(0.86)
    im = ImageEnhance.Contrast(im).enhance(1.04)
    return im


def card_with_shadow(im: Image.Image, card: Image.Image, center, angle=0.0, shadow_alpha=180) -> Image.Image:
    cw, ch = card.size
    sh = Image.new("RGBA", (cw + 70, ch + 70), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.rounded_rectangle((35, 38, 35 + cw, 38 + ch), radius=8, fill=(0, 0, 0, shadow_alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    rotated = card.convert("RGBA").rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    sh = sh.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    cx, cy = center
    im.paste(sh, (int(cx - sh.width / 2), int(cy - sh.height / 2 + 6)), sh)
    im.paste(rotated, (int(cx - rotated.width / 2), int(cy - rotated.height / 2)), rotated)
    return im


def deck_back() -> Image.Image:
    src = Image.open(REF / "cards" / "rws_back.jpg").convert("RGB")
    src = ImageOps.fit(src, (240, 410), method=Image.Resampling.LANCZOS)
    gray = ImageOps.grayscale(src)
    tinted = ImageOps.colorize(gray, (20, 8, 8), (230, 193, 148))
    tinted = ImageEnhance.Color(tinted).enhance(0.75)
    # oxblood ink instead of the original blue
    arr = np.asarray(tinted).astype(np.float32)
    arr[..., 1] *= 0.80
    arr[..., 2] *= 0.72
    tinted = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    return tinted


def draw_deck(im: Image.Image, center, w=240, angle=0.0, cards=14) -> Image.Image:
    cw, ch = w, int(w * 410 / 240)
    cx, cy = center
    shadow(im, (cx, cy + ch * 0.42), (cw * 1.45, ch * 0.33), 150, 20)
    # side block
    block = Image.new("RGBA", (cw + 40, ch + 40), (0, 0, 0, 0))
    bd = ImageDraw.Draw(block)
    for i in range(cards, 0, -1):
        ox = int(i * 0.55)
        oy = int(i * 1.65)
        bd.rounded_rectangle((20 + ox, 20 + oy, 20 + ox + cw, 20 + oy + ch), radius=5,
                             fill=(18, 10, 9, 255), outline=(109, 76, 46, 255), width=1)
    block = block.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    im.paste(block, (int(cx - block.width / 2), int(cy - block.height / 2)), block)
    top = deck_back().convert("RGBA").rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    im.paste(top, (int(cx - top.width / 2), int(cy - top.height / 2 - cards * 1.65)), top)
    # thin warm rim on top card
    return im


def crystal(im: Image.Image, cx, cy, s, color, kind="point"):
    rng = np.random.default_rng(abs(hash((round(cx), round(cy), kind))) % (2 ** 32))
    shadow(im, (cx, cy + s * 0.55), (s * 1.25, s * 0.34), 120, 10)
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if kind == "point":
        pts = [(cx, cy - s * 0.95), (cx + s * 0.42, cy - s * 0.30), (cx + s * 0.50, cy + s * 0.46),
               (cx + s * 0.12, cy + s * 0.68), (cx - s * 0.34, cy + s * 0.52), (cx - s * 0.48, cy - s * 0.22)]
    elif kind == "cluster":
        pts = [(cx - s * 0.52, cy + s * 0.56), (cx - s * 0.38, cy - s * 0.35), (cx - s * 0.08, cy - s * 0.82),
               (cx + s * 0.10, cy - s * 0.20), (cx + s * 0.30, cy - s * 0.72), (cx + s * 0.48, cy + s * 0.12),
               (cx + s * 0.44, cy + s * 0.58)]
    elif kind == "tower":
        pts = [(cx - s * 0.34, cy + s * 0.60), (cx - s * 0.24, cy - s * 0.60), (cx + s * 0.06, cy - s * 0.92),
               (cx + s * 0.30, cy - s * 0.55), (cx + s * 0.38, cy + s * 0.58)]
    else:  # tumble
        pts = [(cx - s * 0.62, cy + s * 0.25), (cx - s * 0.40, cy - s * 0.34), (cx - s * 0.02, cy - s * 0.56),
               (cx + s * 0.47, cy - s * 0.22), (cx + s * 0.58, cy + s * 0.28), (cx + s * 0.16, cy + s * 0.58),
               (cx - s * 0.28, cy + s * 0.54)]
    base = tuple(int(c * 0.52) for c in color)
    d.polygon(pts, fill=(*base, 235), outline=(*[min(255, int(c * 1.1)) for c in color], 230))
    # facets from an inner core
    core = (cx + rng.normal(0, s * 0.05), cy + rng.normal(0, s * 0.05))
    for i in range(len(pts)):
        a = pts[i]
        b = pts[(i + 1) % len(pts)]
        v = i / max(1, len(pts))
        fc = tuple(int(c * (0.42 + 0.34 * v)) for c in color)
        d.polygon([a, b, core], fill=(*fc, 135))
    # bright edge + inner light
    edge = [(pts[0]), (pts[1]), core]
    d.polygon(edge, fill=(*[min(255, int(c * 1.45)) for c in color], 100))
    d.line([pts[0], pts[1], pts[2]], fill=(*[min(255, int(c * 1.7)) for c in color], 180), width=max(1, int(s * 0.025)))
    layer = layer.filter(ImageFilter.GaussianBlur(0.6))
    im.paste(layer, (0, 0), layer)
    im = add_glow(im, (cx, cy), s * 2.2, color, 0.22)
    return im


def smoke(im: Image.Image, start, length=360, rise=240, drift=-1, seed=2, opacity=42):
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x0, y0 = start
    for k in range(5):
        pts = []
        for i in range(70):
            t = i / 69
            x = x0 + drift * length * t + (10 + 6 * k) * math.sin(t * 6.2 + k * 1.7) * t
            y = y0 - rise * (0.35 * t + 0.65 * t * t) + 6 * math.sin(t * 9 + k) * t
            pts.append((x, y))
        d.line(pts, fill=(232, 228, 216, int(opacity * (1 - k * 0.12))), width=2 + (k % 3))
    layer = layer.filter(ImageFilter.GaussianBlur(6.5))
    im.paste(layer, (0, 0), layer)
    im = add_glow(im, (x0, y0 - rise * 0.7), 130, (180, 170, 150), 0.08)
    return im


def incense(im: Image.Image, cx, cy, s=1.0):
    shadow(im, (cx, cy + 12 * s), (116 * s, 26 * s), 120, 9)
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # small brass bowl
    d.ellipse((cx - 54 * s, cy - 12 * s, cx + 54 * s, cy + 22 * s), fill=(44, 29, 18, 255), outline=(148, 104, 60, 255), width=2)
    d.arc((cx - 50 * s, cy - 20 * s, cx + 50 * s, cy + 16 * s), 185, 350, fill=(214, 165, 100), width=3)
    d.ellipse((cx - 32 * s, cy - 6 * s, cx + 32 * s, cy + 8 * s), fill=(79, 51, 29, 255))
    # stick
    d.line([(cx + 2 * s, cy - 4 * s), (cx + 14 * s, cy - 160 * s)], fill=(92, 60, 36, 255), width=max(2, int(3 * s)))
    # ember
    d.ellipse((cx + 9 * s, cy - 170 * s, cx + 21 * s, cy - 156 * s), fill=(245, 156, 77, 255))
    layer = layer.filter(ImageFilter.GaussianBlur(0.4))
    im.paste(layer, (0, 0), layer)
    im = add_glow(im, (cx + 15 * s, cy - 164 * s), 64 * s, (235, 122, 52), 0.58)
    return smoke(im, (cx + 15 * s, cy - 166 * s), 330 * s, 210 * s, -1, 4, 44)


def feather(im: Image.Image, cx, cy, s=1.0, angle=-26):
    """A single quill: filled vane with fine barbs, not a comb."""
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    L = 260 * s
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    base = np.array([cx, cy], dtype=np.float32)

    def pt(t, side, w):
        return tuple(base + np.array([ux, uy]) * L * t + np.array([nx, ny]) * side * w)

    left, right = [], []
    for i in range(41):
        t = i / 40
        w = 46 * s * (math.sin(math.pi * min(1, t * 1.02)) ** 0.72) * (1 - 0.22 * t)
        w *= 0.92 + 0.08 * math.sin(t * 95)
        left.append(pt(t, -1, w))
        right.append(pt(t, 1, w))
    d.polygon(left + list(reversed(right)), fill=(101, 74, 49, 255))
    # lighter inner vane on one side
    inner = [pt(t, -0.45, 35 * s * math.sin(math.pi * min(1, t * 1.02)) ** 0.8) for t in np.linspace(0.05, 0.95, 30)]
    d.polygon(inner + [pt(0.95, 0.45, 4), pt(0.05, 0.45, 2)], fill=(137, 103, 68, 160))
    # barbs
    for i in range(36):
        t = 0.06 + i / 38 * 0.9
        w = 44 * s * (math.sin(math.pi * t) ** 0.72) * (1 - 0.22 * t)
        for side in (-1, 1):
            p0 = pt(t, side * 0.1, 0)
            p1 = pt(t + 0.02, side, w * 0.94)
            d.line([p0, p1], fill=(*((128, 95, 63) if side < 0 else (111, 81, 54)), 170), width=max(1, int(1.4 * s)))
    # shaft
    d.line([pt(0.02, 0, 0), pt(1.0, 0, 0)], fill=(188, 156, 111, 255), width=max(2, int(3.2 * s)))
    d.line([pt(0.0, 0, 0), pt(0.22, 0, 0)], fill=(206, 174, 125, 255), width=max(1, int(2 * s)))
    layer = layer.rotate(0, resample=Image.Resampling.BICUBIC)
    im.paste(layer, (0, 0), layer)
    return im


def dried_flowers(im: Image.Image, cx, cy, s=1.0):
    """Dried protea / ranunculus: a few curved stems, clustered papery heads."""
    rng = np.random.default_rng(9)
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for k in range(6):
        a = -1.45 + k * 0.38
        L = (110 + int(rng.integers(0, 55))) * s
        ex, ey = cx + math.cos(a) * L, cy + math.sin(a) * L
        midx = cx + math.cos(a) * L * 0.5 - 12 * s
        midy = cy + math.sin(a) * L * 0.5
        d.line([(cx, cy), (midx, midy), (ex, ey)], fill=(83, 66, 46, 235), width=max(2, int(2.2 * s)), joint="curve")
        # small leaf
        lx, ly = cx + math.cos(a + 0.8) * L * 0.45, cy + math.sin(a + 0.8) * L * 0.45
        d.ellipse((lx - 13 * s, ly - 6 * s, lx + 13 * s, ly + 6 * s), fill=(86, 77, 50, 200))
        # flower head: 6 papery petals + dark centre
        for j in range(6):
            ang = j * math.pi / 3 + 0.25
            px = ex + math.cos(ang) * 11 * s
            py = ey + math.sin(ang) * 9 * s
            d.ellipse((px - 11 * s, py - 8 * s, px + 11 * s, py + 8 * s),
                      fill=([(153, 98, 83), (176, 124, 97), (128, 92, 67)][j % 3] + (225,)))
        d.ellipse((ex - 6 * s, ey - 6 * s, ex + 6 * s, ey + 6 * s), fill=(82, 54, 39, 235))
    layer = layer.filter(ImageFilter.GaussianBlur(0.6))
    im.paste(layer, (0, 0), layer)
    return im


def draw_candle_body(im: Image.Image, cx, by, h=390, w=86, brass=True):
    """Candle + holder, without the flame. by is the table contact point."""
    shadow(im, (cx, by + 2), (w * 2.7, w * 0.55), 165, 14)
    d = ImageDraw.Draw(im, "RGBA")
    # brass dish + stem
    if brass:
        d.ellipse((cx - w * 1.20, by - 13, cx + w * 1.20, by + 23), fill=(53, 34, 18, 255))
        d.ellipse((cx - w * 1.08, by - 20, cx + w * 1.08, by + 10), fill=(133, 91, 48, 255))
        d.arc((cx - w * 1.06, by - 20, cx + w * 1.06, by + 8), 185, 355, fill=(214, 164, 99), width=3)
        d.rectangle((cx - w * 0.16, by - 34, cx + w * 0.16, by - 6), fill=(104, 70, 37, 255))
        d.ellipse((cx - w * 0.16, by - 36, cx + w * 0.16, by - 26), fill=(183, 131, 75, 255))
    # wax body
    top = by - h
    body = Image.new("RGBA", (int(w * 1.5), int(h + 30)), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    bw = w
    bd.rounded_rectangle((15, 10, 15 + bw, h), radius=int(w * 0.28), fill=(196, 157, 108, 255))
    # vertical wax shading
    for i in range(bw):
        t = i / max(1, bw - 1)
        shade = 0.55 + 0.45 * math.sin(math.pi * t)
        col = (int(196 * shade + 20), int(157 * shade + 14), int(108 * shade + 8), 255)
        bd.line((15 + i, 12, 15 + i, h - 2), fill=col)
    # top ellipse + wax pool
    bd.ellipse((15, 2, 15 + bw, 24), fill=(226, 191, 146, 255), outline=(146, 105, 64, 255), width=2)
    bd.ellipse((15 + bw * 0.25, 6, 15 + bw * 0.75, 18), fill=(160, 112, 66, 255))
    # drips
    for dx, dl, dw in [(-0.36, 34, 8), (0.28, 58, 7), (0.06, 24, 5), (0.44, 18, 5)]:
        x = 15 + bw * (0.5 + dx)
        bd.rounded_rectangle((x, 10, x + dw, 10 + dl), radius=dw // 2, fill=(198, 158, 108, 255))
    body = body.rotate(0, resample=Image.Resampling.BICUBIC)
    im.paste(body, (int(cx - body.width / 2), int(top - 8)), body)
    # wick
    d.line([(cx, top + 2), (cx + 4, top - 18)], fill=(44, 30, 20, 255), width=4)
    return im


def draw_flame(im: Image.Image, cx, base_y, s=1.0, intensity=1.0):
    """Layered teardrop flame + bloom. base_y is the wick top."""
    fh = 118 * s
    fw = 42 * s
    outer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(outer)
    pts = []
    for i in range(40):
        t = i / 39
        pts.append((cx + math.sin(math.pi * t) * fw * (1 - 0.55 * t), base_y - fh * t))
    for i in range(39, -1, -1):
        t = i / 39
        pts.append((cx - math.sin(math.pi * t) * fw * (1 - 0.55 * t), base_y - fh * t))
    d.polygon(pts, fill=(236, 116, 44, 190))
    outer = outer.filter(ImageFilter.GaussianBlur(10 * s))
    im.paste(outer, (0, 0), outer)
    # middle
    mid = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(mid)
    for scale, col in [(0.66, (248, 174, 82, 235)), (0.38, (255, 226, 172, 255)), (0.18, (255, 248, 228, 255))]:
        pts = []
        for i in range(30):
            t = i / 29
            pts.append((cx + math.sin(math.pi * t) * fw * scale * (1 - 0.6 * t), base_y - fh * 0.92 * t))
        for i in range(29, -1, -1):
            t = i / 29
            pts.append((cx - math.sin(math.pi * t) * fw * scale * (1 - 0.6 * t), base_y - fh * 0.92 * t))
        d.polygon(pts, fill=col)
    mid = mid.filter(ImageFilter.GaussianBlur(1.2 * s))
    im.paste(mid, (0, 0), mid)
    im = add_glow(im, (cx, base_y - fh * 0.35), 390 * s, (255, 156, 66), 0.72 * intensity)
    im = add_glow(im, (cx, base_y - fh * 0.2), 120 * s, (255, 214, 156), 0.8 * intensity)
    return im


def draw_hand(im: Image.Image, cx, by, s=1.0, drop=0.0):
    """Stylised gloved hand entering from the top, gripping the candle base.

    drop: 0 = fully entered; 1 = hidden above the frame.
    """
    yoff = -520 * s * drop
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # soft shadow of the hand on the cloth/table
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.ellipse((cx - 190 * s, by - 120 * s + yoff * 0.2, cx + 190 * s, by + 40 * s + yoff * 0.2), fill=(0, 0, 0, 120))
    sh = sh.filter(ImageFilter.GaussianBlur(24 * s))
    im.paste(sh, (0, 0), sh)

    dark = (18, 13, 11, 255)
    mid = (43, 31, 24, 255)
    warm = (104, 69, 43, 255)
    rim = (188, 127, 76, 255)
    # cuff
    cuff = [(cx - 142 * s, by - 640 * s + yoff), (cx + 120 * s, by - 640 * s + yoff),
            (cx + 92 * s, by - 292 * s + yoff), (cx - 108 * s, by - 292 * s + yoff)]
    d.polygon(cuff, fill=dark)
    d.polygon([(cx - 142 * s, by - 640 * s + yoff), (cx - 110 * s, by - 640 * s + yoff),
               (cx - 82 * s, by - 292 * s + yoff), (cx - 108 * s, by - 292 * s + yoff)], fill=mid)
    # palm
    palm = [(cx - 108 * s, by - 336 * s + yoff), (cx - 118 * s, by - 250 * s + yoff),
            (cx - 86 * s, by - 154 * s + yoff), (cx + 78 * s, by - 146 * s + yoff),
            (cx + 112 * s, by - 240 * s + yoff), (cx + 104 * s, by - 336 * s + yoff)]
    d.polygon(palm, fill=mid)
    # palm shading
    d.polygon([(cx - 108 * s, by - 336 * s + yoff), (cx - 70 * s, by - 330 * s + yoff),
               (cx - 46 * s, by - 160 * s + yoff), (cx - 86 * s, by - 154 * s + yoff)], fill=dark)
    d.polygon([(cx + 36 * s, by - 330 * s + yoff), (cx + 104 * s, by - 336 * s + yoff),
               (cx + 112 * s, by - 240 * s + yoff), (cx + 72 * s, by - 200 * s + yoff)], fill=(54, 38, 28, 255))
    # four fingers curling around the candle, from behind the palm to the base
    for i, (ox, wdt, tipy) in enumerate([(-78, 30, -8), (-30, 31, 12), (18, 30, 8), (62, 27, -6)]):
        x = cx + ox * s
        top = by - 210 * s + yoff
        end = by + tipy * s + yoff * 0.25
        pts = [(x, top), (x - 5 * s, (top + end) / 2), (x + 3 * s, end)]
        rounded_line(d, pts, int(wdt * s), mid)
        # knuckle + tip
        d.ellipse((x - wdt * 0.62 * s, top - 9 * s, x + wdt * 0.62 * s, top + 12 * s), fill=(57, 41, 30, 255))
        d.ellipse((x - wdt * 0.55 * s + 3 * s, end - 12 * s, x + wdt * 0.55 * s + 3 * s, end + 8 * s), fill=(36, 26, 20, 255))
        # seam and rim light
        d.line([(x - 2 * s, top + 6 * s), (x + 1 * s, end - 8 * s)], fill=(12, 9, 8, 200), width=max(1, int(2 * s)))
        d.arc((x - wdt * 0.55 * s, end - 15 * s, x + wdt * 0.55 * s, end + 5 * s), 195, 330,
              fill=rim, width=max(1, int(3 * s)))
    # thumb, left side, pressing the holder
    thumb = [(cx - 104 * s, by - 250 * s + yoff), (cx - 136 * s, by - 168 * s + yoff),
             (cx - 120 * s, by - 58 * s + yoff), (cx - 82 * s, by - 36 * s + yoff)]
    rounded_line(d, thumb, int(38 * s), mid)
    d.ellipse((cx - 142 * s, by - 190 * s + yoff, cx - 92 * s, by - 140 * s + yoff), fill=(50, 35, 26, 255))
    d.arc((cx - 142 * s, by - 190 * s + yoff, cx - 92 * s, by - 140 * s + yoff), 185, 330, fill=rim, width=max(1, int(3 * s)))
    # cuff stitching
    for k in range(7):
        yy = by - 610 * s + k * 22 * s + yoff
        d.line([(cx - 104 * s, yy), (cx - 88 * s, yy)], fill=(128, 88, 54, 210), width=max(1, int(2 * s)))
        d.line([(cx + 76 * s, yy), (cx + 92 * s, yy)], fill=(128, 88, 54, 210), width=max(1, int(2 * s)))
    d.line([(cx - 108 * s, by - 292 * s + yoff), (cx + 92 * s, by - 292 * s + yoff)], fill=(8, 6, 5, 230), width=max(2, int(5 * s)))
    # broad warm rim from the candle
    rim_layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    rd = ImageDraw.Draw(rim_layer)
    rd.line([(cx - 92 * s, by - 620 * s + yoff), (cx - 82 * s, by - 300 * s + yoff),
             (cx - 60 * s, by - 170 * s + yoff), (cx - 40 * s, by - 80 * s + yoff)], fill=(206, 140, 84, 95), width=max(2, int(5 * s)))
    rd.line([(cx + 84 * s, by - 620 * s + yoff), (cx + 82 * s, by - 300 * s + yoff)], fill=(176, 110, 65, 70), width=max(2, int(4 * s)))
    rim_layer = rim_layer.filter(ImageFilter.GaussianBlur(3.5 * s))
    layer = Image.alpha_composite(layer, rim_layer)
    im.paste(layer, (0, 0), layer)
    return im


def _hand_points(cx, by, s, yoff):
    y0 = by - 700 * s + yoff
    return [
        (cx - 96 * s, y0), (cx + 100 * s, y0),
        (cx + 110 * s, by - 470 * s + yoff), (cx + 128 * s, by - 344 * s + yoff),
        (cx + 122 * s, by - 210 * s + yoff), (cx + 104 * s, by - 128 * s + yoff),
        # four curled finger lobes along the bottom
        (cx + 96 * s, by - 62 * s + yoff * 0.3), (cx + 82 * s, by - 26 * s + yoff * 0.1),
        (cx + 68 * s, by - 55 * s + yoff * 0.2), (cx + 58 * s, by - 16 * s + yoff * 0.1),
        (cx + 42 * s, by - 44 * s + yoff * 0.2), (cx + 29 * s, by - 10 * s + yoff * 0.1),
        (cx + 14 * s, by - 40 * s + yoff * 0.2), (cx + 1 * s, by - 8 * s + yoff * 0.1),
        (cx - 16 * s, by - 40 * s + yoff * 0.2), (cx - 31 * s, by - 14 * s + yoff * 0.1),
        (cx - 48 * s, by - 46 * s + yoff * 0.2), (cx - 63 * s, by - 25 * s + yoff * 0.1),
        (cx - 86 * s, by - 62 * s + yoff * 0.2), (cx - 116 * s, by - 90 * s + yoff),
        (cx - 148 * s, by - 146 * s + yoff), (cx - 151 * s, by - 220 * s + yoff),
        (cx - 132 * s, by - 286 * s + yoff), (cx - 110 * s, by - 348 * s + yoff),
    ]


def draw_hand_back(im: Image.Image, cx, by, s=1.0, drop=0.0):
    """Gloved arm/palm behind the candle, so the wax and flame stay visible."""
    yoff = -720 * s * drop
    pts = _hand_points(cx, by, s, yoff)
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # cuff
    cuff = [(cx - 150 * s, by - 760 * s + yoff), (cx + 138 * s, by - 760 * s + yoff),
            (cx + 112 * s, by - 430 * s + yoff), (cx - 116 * s, by - 430 * s + yoff)]
    d.polygon(cuff, fill=(16, 12, 10, 255))
    d.polygon([(cx - 150 * s, by - 760 * s + yoff), (cx - 120 * s, by - 760 * s + yoff),
               (cx - 92 * s, by - 430 * s + yoff), (cx - 116 * s, by - 430 * s + yoff)], fill=(37, 27, 21, 255))
    # palm silhouette
    d.polygon(pts, fill=(25, 19, 15, 255))
    # broad left-side warm light from the candle
    left = [(cx - 96 * s, by - 700 * s + yoff), (cx - 132 * s, by - 300 * s + yoff),
            (cx - 112 * s, by - 150 * s + yoff), (cx - 86 * s, by - 70 * s + yoff),
            (cx - 116 * s, by - 90 * s + yoff), (cx - 151 * s, by - 220 * s + yoff),
            (cx - 132 * s, by - 286 * s + yoff), (cx - 110 * s, by - 348 * s + yoff)]
    d.polygon(left, fill=(69, 47, 32, 160))
    # knuckle bumps
    for ox, oy, r in [(-44, -320, 34), (-8, -335, 36), (30, -330, 34), (66, -312, 28)]:
        d.ellipse((cx + (ox - r) * s, by + (oy - r * 0.7) * s + yoff,
                   cx + (ox + r) * s, by + (oy + r * 0.7) * s + yoff), fill=(45, 31, 23, 110))
    # thumb mass on the left
    d.polygon([(cx - 108 * s, by - 350 * s + yoff), (cx - 152 * s, by - 270 * s + yoff),
               (cx - 166 * s, by - 172 * s + yoff), (cx - 132 * s, by - 116 * s + yoff),
               (cx - 112 * s, by - 180 * s + yoff), (cx - 118 * s, by - 290 * s + yoff)],
              fill=(36, 26, 20, 255))
    # cuff seams + stitching
    d.line([(cx - 120 * s, by - 430 * s + yoff), (cx + 108 * s, by - 430 * s + yoff)], fill=(7, 5, 5, 245), width=max(2, int(5 * s)))
    for k in range(9):
        yy = by - 720 * s + k * 30 * s + yoff
        d.line([(cx - 131 * s, yy), (cx - 112 * s, yy)], fill=(117, 79, 47, 180), width=max(1, int(2 * s)))
        d.line([(cx + 100 * s, yy), (cx + 119 * s, yy)], fill=(110, 73, 44, 170), width=max(1, int(2 * s)))
    layer = layer.filter(ImageFilter.GaussianBlur(1.1))
    im.paste(layer, (0, 0), layer)
    return im


def draw_hand_front(im: Image.Image, cx, by, s=1.0, drop=0.0):
    """Only the fingers and thumb tip that wrap in front of the candle."""
    yoff = -720 * s * drop
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    dark = (17, 12, 10, 255)
    mid = (45, 32, 24, 255)
    light = (92, 60, 39, 255)
    rim = (190, 128, 78)
    for i, (ox, wdt, tipy, ang) in enumerate([(-58, 27, -22, -5), (-18, 29, -12, -2), (22, 28, -16, 3), (58, 25, -28, 6)]):
        x = cx + ox * s
        top = by - 140 * s + yoff
        end = by + tipy * s + yoff * 0.15
        pts = [(x, top), (x + ang * s, (top + end) / 2), (x + ang * 1.8 * s, end)]
        rounded_line(d, pts, int(wdt * s), mid)
        # shadow side
        d.line([(x + wdt * 0.28 * s, top + 4 * s), (x + wdt * 0.32 * s + ang * 1.8 * s, end - 2 * s)],
               fill=(12, 9, 8, 170), width=max(2, int(5 * s)))
        # knuckle + rounded tip
        d.ellipse((x - wdt * 0.64 * s, top - 9 * s, x + wdt * 0.64 * s, top + 10 * s), fill=(54, 38, 27, 255))
        d.ellipse((x - wdt * 0.52 * s + ang * 1.8 * s, end - 10 * s,
                   x + wdt * 0.52 * s + ang * 1.8 * s, end + 6 * s), fill=(31, 22, 17, 255))
        # warm inner edge + stitch
        d.line([(x - wdt * 0.5 * s, top + 8 * s), (x - wdt * 0.4 * s + ang * 1.8 * s, end - 5 * s)],
               fill=(*rim, 110), width=max(1, int(2 * s)))
        d.line([(x + wdt * 0.16 * s, top + 10 * s), (x + wdt * 0.12 * s + ang * 1.8 * s, end - 7 * s)],
               fill=(9, 7, 6, 190), width=max(1, int(1.4 * s)))
        d.arc((x - wdt * 0.5 * s, end - 13 * s, x + wdt * 0.5 * s, end + 4 * s), 200, 338, fill=rim, width=max(1, int(2 * s)))
    # thumb tip, left
    tx = cx - 112 * s
    d.ellipse((tx - 27 * s, by - 126 * s + yoff, tx + 18 * s, by - 52 * s + yoff), fill=mid)
    d.arc((tx - 25 * s, by - 125 * s + yoff, tx + 16 * s, by - 52 * s + yoff), 150, 300, fill=rim, width=max(2, int(3 * s)))
    d.line([(tx - 8 * s, by - 120 * s + yoff), (tx - 4 * s, by - 64 * s + yoff)], fill=(10, 8, 7, 180), width=max(1, int(1.5 * s)))
    layer = layer.filter(ImageFilter.GaussianBlur(0.7))
    im.paste(layer, (0, 0), layer)
    return im


def draw_glove_hand(im: Image.Image, cx, by, s=1.0, drop=0.0):
    """A single gloved hand in 3/4 view, entering from the upper-left.

    One continuous silhouette with finger creases instead of separate tubes;
    the leather grain comes from the black_glove reference.
    """
    yoff = -760 * s * drop
    def P(x, y):
        return (cx + x * s, by + y * s + yoff)
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # cuff: flares off the top-left edge
    cuff = [P(-360, -820), P(-118, -820), P(-38, -500), P(-118, -470), P(-248, -500)]
    d.polygon(cuff, fill=(17, 12, 10, 255))
    # main silhouette: wrist -> palm -> four lobes -> thumb
    pts = [
        P(-286, -760), P(-210, -552), P(-236, -400), P(-228, -320),
        P(-238, -252), P(-196, -184), P(-150, -150), P(-112, -162),
        P(-92, -122), P(-84, -62), P(-66, -18), P(-50, -46), P(-34, -6),
        P(-16, -38), P(2, -2), P(20, -40), P(38, -6), P(56, -46), P(70, -82),
        P(72, -150), P(62, -232), P(38, -330), P(-6, -438), P(-46, -520),
        P(-78, -600),
    ]
    d.polygon(pts, fill=(34, 25, 19, 255))
    # thumb mass and crease
    thumb = [P(-228, -300), P(-246, -232), P(-210, -160), P(-166, -132),
             P(-128, -156), P(-146, -206), P(-188, -268)]
    d.polygon(thumb, fill=(42, 31, 23, 255))
    d.line([P(-210, -236), P(-166, -176)], fill=(12, 9, 8, 220), width=max(1, int(3 * s)))
    # finger separations: short creases, not gaps
    for x0, y0, x1, y1 in [(-66, -54, -62, -146), (-30, -42, -30, -150), (8, -40, 8, -148), (44, -48, 44, -140)]:
        d.line([P(x0, y0), P(x1, y1)], fill=(11, 8, 7, 235), width=max(2, int(4 * s)))
    # knuckle light
    for x0, y0 in [(-60, -160), (-24, -170), (14, -166), (48, -154)]:
        d.ellipse((P(x0 - 26, y0 - 10)[0], P(x0 - 26, y0 - 10)[1],
                   P(x0 + 26, y0 + 18)[0], P(x0 + 26, y0 + 18)[1]), fill=(63, 43, 29, 120))
    # broad warm rim from the candle on the inner/right edge
    rim = Image.new("RGBA", im.size, (0, 0, 0, 0))
    rd = ImageDraw.Draw(rim)
    rd.line([P(-92, -122), P(-84, -62), P(-66, -18), P(-50, -46), P(-34, -6), P(-16, -38), P(2, -2), P(20, -40), P(38, -6), P(56, -46), P(70, -82)],
            fill=(208, 143, 85, 120), width=max(3, int(6 * s)))
    rd.line([P(-112, -162), P(-92, -122)], fill=(208, 143, 85, 90), width=max(2, int(4 * s)))
    rim = rim.filter(ImageFilter.GaussianBlur(4 * s))
    layer = Image.alpha_composite(layer, rim)
    # cuff seam + stitches
    d.line([P(-248, -500), P(-38, -500)], fill=(8, 6, 5, 245), width=max(3, int(6 * s)))
    for k in range(7):
        yy = -740 + k * 34
        d.line([P(-320, yy), P(-286, yy)], fill=(120, 80, 48, 180), width=max(1, int(2 * s)))
        d.line([P(-164, yy), P(-130, yy)], fill=(112, 74, 45, 170), width=max(1, int(2 * s)))
    # leather grain multiply
    tex = Image.open(REF / "scene" / "black_glove.jpg").convert("L")
    tex = ImageOps.fit(tex, im.size, method=Image.Resampling.LANCZOS)
    tex = ImageOps.colorize(tex, (10, 7, 6), (102, 69, 45))
    rgb = ImageChops.multiply(layer.convert("RGB"), tex)
    layer = Image.merge("RGBA", (*rgb.split(), layer.split()[3]))
    # re-add a few highlights on top of the grain
    hl = Image.new("RGBA", im.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl)
    hd.line([P(-286, -760), P(-210, -552), P(-236, -400), P(-228, -320)],
            fill=(143, 99, 64, 95), width=max(2, int(5 * s)))
    hd.line([P(-60, -150), P(-52, -70)], fill=(150, 104, 66, 80), width=max(1, int(3 * s)))
    hd.line([P(-24, -160), P(-20, -80)], fill=(150, 104, 66, 70), width=max(1, int(3 * s)))
    hl = hl.filter(ImageFilter.GaussianBlur(2.2 * s))
    layer = Image.alpha_composite(layer, hl)
    layer = layer.filter(ImageFilter.GaussianBlur(0.4))
    im.paste(layer, (0, 0), layer)
    return im


def draw_hand_stage(im: Image.Image, cx, by, s=1.0, drop=0.0, angle=24, front=False):
    """Draw the glove on its own layer and rotate it around the candle base.

    The arm comes in from the upper-left, so the hand reads beside the candle
    instead of as a slab behind it.
    """
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    if front:
        draw_hand_front(layer, cx, by, s, drop)
    else:
        draw_hand_back(layer, cx, by, s, drop)
    layer = layer.rotate(angle, center=(cx, by), resample=Image.Resampling.BICUBIC)
    im.paste(layer, (0, 0), layer)
    return im


def draw_grip_top_back(im: Image.Image, cx, by, s=1.0, drop=0.0):
    """Gloved arm entering from the far edge, wrist behind the candle.

    Only the back of the hand and thumb are visible; the fingers are drawn
    separately in front of the wax so the candle stays readable.
    """
    yoff = -760 * s * drop
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    dark = (14, 10, 9, 255)
    mid = (39, 28, 21, 255)
    warm = (86, 57, 37, 255)
    rim = (188, 126, 76)

    # sleeve, angled in from the top-left; it is mostly off-canvas
    sleeve = [
        (cx - 282 * s, -40 * s + yoff), (cx - 84 * s, -40 * s + yoff),
        (cx - 54 * s, by - 420 * s + yoff), (cx - 120 * s, by - 350 * s + yoff),
        (cx - 210 * s, by - 360 * s + yoff),
    ]
    d.polygon(sleeve, fill=dark)
    d.polygon([(cx - 282 * s, -40 * s + yoff), (cx - 238 * s, -40 * s + yoff),
               (cx - 176 * s, by - 362 * s + yoff), (cx - 210 * s, by - 360 * s + yoff)],
              fill=mid)
    # cuff seam
    d.line([(cx - 208 * s, by - 362 * s + yoff), (cx - 58 * s, by - 424 * s + yoff)],
           fill=(7, 5, 4, 245), width=max(2, int(5 * s)))
    for k in range(6):
        t = k / 6.0
        xx = cx - 196 * s + 138 * s * t
        yy = by - 360 * s - 60 * s * t + yoff
        d.line([(xx, yy), (xx + 9 * s, yy - 4 * s)], fill=(118, 79, 47, 190), width=max(1, int(2 * s)))

    # back of hand, left of and behind the candle
    hand = [
        (cx - 126 * s, by - 356 * s + yoff), (cx - 58 * s, by - 340 * s + yoff),
        (cx - 30 * s, by - 268 * s + yoff), (cx - 34 * s, by - 204 * s + yoff),
        (cx - 62 * s, by - 166 * s + yoff), (cx - 106 * s, by - 186 * s + yoff),
        (cx - 132 * s, by - 258 * s + yoff),
    ]
    d.polygon(hand, fill=mid)
    # knuckle light
    for ox, oy, rx, ry in [(-86, -300, 24, 15), (-58, -312, 26, 16), (-34, -296, 22, 14)]:
        d.ellipse((cx + (ox - rx) * s, by + (oy - ry) * s + yoff,
                   cx + (ox + rx) * s, by + (oy + ry) * s + yoff), fill=(61, 42, 29, 150))
    # thumb mass, on the near-left side of the base
    d.polygon([
        (cx - 116 * s, by - 292 * s + yoff), (cx - 154 * s, by - 246 * s + yoff),
        (cx - 158 * s, by - 170 * s + yoff), (cx - 132 * s, by - 132 * s + yoff),
        (cx - 112 * s, by - 172 * s + yoff), (cx - 104 * s, by - 238 * s + yoff),
    ], fill=(44, 31, 23, 255))
    # leather grain
    tex = Image.open(REF / "scene" / "black_glove.jpg").convert("L")
    tex = ImageOps.fit(tex, im.size, method=Image.Resampling.LANCZOS)
    tex = ImageOps.colorize(tex, (9, 7, 6), (94, 63, 41))
    rgb = ImageChops.multiply(layer.convert("RGB"), tex)
    layer = Image.merge("RGBA", (*rgb.split(), layer.split()[3]))
    # rim along the candle-facing edge
    hl = Image.new("RGBA", im.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl)
    hd.line([(cx - 126 * s, by - 356 * s + yoff), (cx - 58 * s, by - 340 * s + yoff),
             (cx - 30 * s, by - 268 * s + yoff), (cx - 34 * s, by - 204 * s + yoff)],
            fill=(*rim, 95), width=max(2, int(4 * s)))
    hd.line([(cx - 104 * s, by - 238 * s + yoff), (cx - 112 * s, by - 172 * s + yoff)],
            fill=(*rim, 80), width=max(1, int(3 * s)))
    hl = hl.filter(ImageFilter.GaussianBlur(2.6 * s))
    layer = Image.alpha_composite(layer, hl)
    layer = layer.filter(ImageFilter.GaussianBlur(0.45))
    im.paste(layer, (0, 0), layer)
    return im


def draw_grip_top_front(im: Image.Image, cx, by, s=1.0):
    """Four fingers and a thumb tip curling in front of the candle base."""
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    dark = (18, 13, 10, 255)
    mid = (45, 32, 24, 255)
    light = (76, 51, 34, 255)
    rim = (202, 139, 87)
    # three fingers crossing the front of the wax, slightly staggered
    for i, (yy, h, x0, x1) in enumerate([
        (by - 142, 24, cx - 62, cx + 44),
        (by - 112, 26, cx - 58, cx + 52),
        (by - 82, 25, cx - 50, cx + 46),
    ]):
        d.rounded_rectangle((x0 * s, (yy - h / 2) * s, x1 * s, (yy + h / 2) * s),
                            radius=int(h * 0.48 * s), fill=mid)
        # nail / tip at the right
        d.ellipse((x1 * s - 24 * s, (yy - h / 2) * s, x1 * s + 6 * s, (yy + h / 2) * s), fill=light)
        d.arc((x1 * s - 22 * s, (yy - h / 2) * s, x1 * s + 4 * s, (yy + h / 2) * s),
              270, 90, fill=rim, width=max(1, int(2 * s)))
        # knuckle crease at the left
        d.line([(x0 * s + 14 * s, (yy - h * 0.32) * s), (x0 * s + 14 * s, (yy + h * 0.32) * s)],
               fill=dark, width=max(1, int(2 * s)))
        # warm top edge
        d.line([(x0 * s + 8 * s, (yy - h * 0.46) * s), (x1 * s - 12 * s, (yy - h * 0.46) * s)],
               fill=(*rim, 120), width=max(1, int(2 * s)))
    # thumb tip pressing the base from the left
    d.rounded_rectangle(((cx - 132) * s, (by - 170) * s, (cx - 104) * s, (by - 58) * s),
                        radius=int(15 * s), fill=mid)
    d.ellipse(((cx - 134) * s, (by - 122) * s, (cx - 102) * s, (by - 58) * s), fill=light)
    d.arc(((cx - 132) * s, (by - 120) * s, (cx - 100) * s, (by - 60) * s),
          150, 300, fill=rim, width=max(1, int(3 * s)))
    # soft contact shadow at the base
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.ellipse(((cx - 95) * s, (by - 8) * s, (cx + 82) * s, (by + 30) * s), fill=(0, 0, 0, 95))
    sh = sh.filter(ImageFilter.GaussianBlur(12 * s))
    im.paste(sh, (0, 0), sh)
    layer = layer.filter(ImageFilter.GaussianBlur(0.55))
    im.paste(layer, (0, 0), layer)
    return im


def draw_side_grip_back(im: Image.Image, cx, by, s=1.0, drop=0.0):
    """Gloved hand entering from the upper-left, palm beside the candle.

    The palm and cuff sit to the left of the wax; only the fingers cross in
    front, so the candle and flame stay fully readable.
    """
    yoff = -780 * s * drop
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    dark = (12, 9, 8, 255)
    mid = (36, 26, 20, 255)
    rim = (196, 132, 80)

    def P(x, y):
        return (cx + x * s, by + y * s + yoff)

    # cuff, flaring off the top edge
    cuff = [P(-360, -860), P(-228, -860), P(-196, -560), P(-266, -520)]
    d.polygon(cuff, fill=dark)
    d.polygon([P(-360, -860), P(-324, -860), P(-256, -548), P(-266, -520)], fill=mid)
    # palm: a soft wedge, not a mitten
    palm = [
        P(-292, -540), P(-238, -512), P(-204, -440), P(-198, -350),
        P(-214, -258), P(-258, -206), P(-308, -218), P(-340, -300),
        P(-348, -410), P(-330, -500),
    ]
    d.polygon(palm, fill=mid)
    # heel of palm / wrist shadow
    d.polygon([P(-340, -300), P(-308, -218), P(-258, -206), P(-250, -300),
               P(-300, -360)], fill=(27, 19, 15, 220))
    # knuckle ridge nearest the candle
    for i, (x, y, r) in enumerate([(-232, -430, 30), (-226, -370, 32), (-228, -310, 30), (-236, -252, 26)]):
        d.ellipse((P(x - r, y - r * 0.62)[0], P(x - r, y - r * 0.62)[1],
                   P(x + r, y + r * 0.62)[0], P(x + r, y + r * 0.62)[1]), fill=(54, 38, 27, 120))
    # thumb base, low on the palm
    d.polygon([P(-288, -270), P(-238, -236), P(-226, -170), P(-258, -146),
               P(-292, -186), P(-306, -238)], fill=(43, 30, 23, 255))
    # cuff seam and stitching
    d.line([P(-266, -522), P(-196, -560)], fill=(7, 5, 4, 245), width=max(2, int(5 * s)))
    for k in range(6):
        t = k / 6.0
        d.line([P(-258 + 54 * t, -540 - 8 * t), P(-250 + 54 * t, -532 - 8 * t)],
               fill=(116, 78, 47, 180), width=max(1, int(2 * s)))
    # leather grain
    tex = Image.open(REF / "scene" / "black_glove.jpg").convert("L")
    tex = ImageOps.fit(tex, im.size, method=Image.Resampling.LANCZOS)
    tex = ImageOps.colorize(tex, (8, 6, 5), (92, 62, 40))
    rgb = ImageChops.multiply(layer.convert("RGB"), tex)
    layer = Image.merge("RGBA", (*rgb.split(), layer.split()[3]))
    # warm rim on the candle-facing edge of the palm
    hl = Image.new("RGBA", im.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl)
    hd.line([P(-204, -440), P(-198, -350), P(-214, -258), P(-258, -206)],
            fill=(*rim, 95), width=max(2, int(4 * s)))
    hd.line([P(-238, -236), P(-226, -170)], fill=(*rim, 80), width=max(1, int(3 * s)))
    hl = hl.filter(ImageFilter.GaussianBlur(2.4 * s))
    layer = Image.alpha_composite(layer, hl)
    layer = layer.filter(ImageFilter.GaussianBlur(0.4))
    im.paste(layer, (0, 0), layer)
    return im


def draw_side_grip_front(im: Image.Image, cx, by, s=1.0):
    """Four fingers curling across the candle, plus the thumb tip."""
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    dark = (15, 11, 9, 255)
    mid = (43, 30, 23, 255)
    light = (78, 52, 35, 255)
    rim = (205, 141, 88)

    def P(x, y):
        return (cx + x * s, by + y * s)

    # four fingers, each a short curved band from palm to the far side of the wax
    fingers = [
        (-226, -440, -40, -452, 27),
        (-224, -380, -20, -398, 29),
        (-226, -320, -16, -338, 28),
        (-232, -260, -30, -286, 25),
    ]
    for i, (x0, y0, x1, y1, wdt) in enumerate(fingers):
        pts = [P(x0, y0), P((x0 + x1) / 2 + 10, (y0 + y1) / 2 + 8), P(x1, y1)]
        rounded_line(d, pts, max(6, int(wdt * s)), mid)
        # tip catching the candle light
        d.ellipse((P(x1 - 15, y1 - 13)[0], P(x1 - 15, y1 - 13)[1],
                   P(x1 + 14, y1 + 13)[0], P(x1 + 14, y1 + 13)[1]), fill=light)
        d.arc((P(x1 - 15, y1 - 13)[0], P(x1 - 15, y1 - 13)[1],
               P(x1 + 13, y1 + 12)[0], P(x1 + 13, y1 + 12)[1]),
              110, 300, fill=rim, width=max(1, int(2 * s)))
        # crease between fingers
        if i < 3:
            d.line([P(x0 + 8, y0 + 15), P(x1 - 6, y1 + 18)], fill=dark, width=max(1, int(2 * s)))
        # top rim
        d.line([P(x0 + 6, y0 - 10), P(x1 - 8, y1 - 10)], fill=(*rim, 105), width=max(1, int(2 * s)))
    # thumb tip, pressing low on the candle
    d.rounded_rectangle((P(-250, -246)[0], P(-250, -246)[1], P(-196, -160)[0], P(-196, -160)[1]),
                        radius=int(20 * s), fill=mid)
    d.ellipse((P(-246, -206)[0], P(-246, -206)[1], P(-196, -154)[0], P(-196, -154)[1]), fill=light)
    d.arc((P(-244, -202)[0], P(-244, -202)[1], P(-196, -154)[0], P(-196, -154)[1]),
          130, 300, fill=rim, width=max(1, int(3 * s)))
    # soft contact shadow where the hand meets the cloth
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.ellipse((P(-330, -210)[0], P(-330, -210)[1], P(-130, -120)[0], P(-130, -120)[1]),
               fill=(0, 0, 0, 90))
    sh = sh.filter(ImageFilter.GaussianBlur(18 * s))
    im.paste(sh, (0, 0), sh)
    layer = layer.filter(ImageFilter.GaussianBlur(0.5))
    im.paste(layer, (0, 0), layer)
    return im


def draw_shadow_hand(im: Image.Image, cx, by, s=1.0):
    """A deliberate paper-cutout glove: five separated fingers, gold rim.

    This is a graphic silhouette, not an anatomy study.  It reads as a hand
    because the fingers are separate tapered shapes with air between them.
    """
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ink = (14, 10, 9, 255)
    ink2 = (26, 18, 14, 255)
    rim = (206, 142, 88)

    def P(x, y):
        return (cx + x * s, by + y * s)

    # cuff: a flared sleeve from the top edge, left of the candle
    d.polygon([P(-330, -900), P(-206, -900), P(-196, -520), P(-300, -500)], fill=ink)
    d.polygon([P(-330, -900), P(-292, -900), P(-272, -512), P(-300, -500)], fill=ink2)
    d.line([P(-300, -500), P(-196, -520)], fill=(6, 4, 4, 255), width=max(2, int(5 * s)))
    for k in range(5):
        yy = -860 + k * 64
        d.line([P(-318, yy), P(-304, yy + 4)], fill=(116, 78, 47, 190), width=max(1, int(2 * s)))

    # palm: wedge, wrist at top, heel low
    palm = [
        P(-300, -520), P(-214, -530), P(-158, -458), P(-146, -360),
        P(-164, -268), P(-230, -210), P(-286, -226), P(-316, -310),
        P(-322, -420),
    ]
    d.polygon(palm, fill=ink2)
    # palm planes
    d.polygon([P(-300, -520), P(-252, -520), P(-210, -350), P(-250, -270),
               P(-300, -300), P(-322, -420)], fill=(34, 24, 18, 255))
    d.polygon([P(-230, -210), P(-286, -226), P(-300, -300), P(-250, -270)], fill=(9, 7, 6, 255))

    # thumb, low and thick
    d.polygon([P(-286, -232), P(-196, -196), P(-166, -146), P(-206, -108),
               P(-268, -138), P(-300, -190)], fill=ink2)
    d.polygon([P(-286, -232), P(-246, -214), P(-212, -168), P(-226, -136),
               P(-268, -156), P(-300, -190)], fill=(36, 25, 19, 255))

    # four separate fingers, drawn later in front of the candle
    fingers = [
        [P(-174, -468), P(-42, -456), P(-30, -420), P(-168, -430)],
        [P(-170, -402), P(-20, -388), P(-14, -352), P(-166, -364)],
        [P(-170, -336), P(-34, -316), P(-40, -280), P(-170, -298)],
        [P(-176, -270), P(-58, -244), P(-66, -210), P(-180, -232)],
    ]
    for i, pts in enumerate(fingers):
        d.polygon(pts, fill=ink2)
        # top-edge rim, tapered
        d.line([pts[0], pts[1]], fill=(*rim, 120), width=max(1, int(2 * s)))
        d.line([pts[1], pts[2]], fill=(*rim, 60), width=max(1, int(1.6 * s)))
        # a single knuckle crease
        x0, y0 = pts[0]
        d.line([(x0 + 18 * s, y0 - 2 * s), (x0 + 20 * s, y0 + 30 * s)],
               fill=(8, 6, 5, 210), width=max(1, int(2 * s)))

    # leather grain inside the silhouette only
    tex = Image.open(REF / "scene" / "black_glove.jpg").convert("L")
    tex = ImageOps.fit(tex, im.size, method=Image.Resampling.LANCZOS)
    tex = ImageOps.colorize(tex, (12, 8, 7), (86, 58, 38))
    rgb = ImageChops.multiply(layer.convert("RGB"), tex)
    layer = Image.merge("RGBA", (*rgb.split(), layer.split()[3]))
    # rim re-added over grain
    hl = Image.new("RGBA", im.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl)
    for pts in fingers:
        hd.line([pts[0], pts[1]], fill=(*rim, 95), width=max(1, int(2 * s)))
    hd.line([P(-214, -530), P(-158, -458), P(-146, -360)], fill=(*rim, 85), width=max(1, int(3 * s)))
    hl = hl.filter(ImageFilter.GaussianBlur(1.6 * s))
    layer = Image.alpha_composite(layer, hl)
    layer = layer.filter(ImageFilter.GaussianBlur(0.4))
    im.paste(layer, (0, 0), layer)
    return im


_ROMNEY_CACHE = None


def romney_hand_layer():
    """A public-domain painted hand (George Romney), masked and recolored.

    Used only in the internal styleframe; the production site needs its own
    drawn/commissioned hand asset.
    """
    global _ROMNEY_CACHE
    if _ROMNEY_CACHE is not None:
        return _ROMNEY_CACHE
    src = Image.open(REF / "scene" / "romney_candle.jpg").convert("RGB")
    crop = src.crop((200, 770, 720, 1200)).resize((1040, 860), Image.Resampling.LANCZOS)
    arr = np.asarray(crop).astype(np.float32)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    mx = arr.max(2)
    mn = arr.min(2)
    sat = (mx - mn) / np.maximum(mx, 1)
    mask = (mx > 52) & (sat > 0.28) & (r > g * 0.95) & (r > b * 1.05)
    mask[:130, :] = False
    m = Image.fromarray((mask * 255).astype(np.uint8), "L")
    m = m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(4))
    crop = crop.rotate(180)
    m = m.rotate(180)
    gray = ImageOps.grayscale(crop)
    leather = ImageOps.colorize(gray, (8, 6, 4), (176, 112, 66))
    leather = ImageEnhance.Contrast(leather).enhance(1.22)
    leather = ImageEnhance.Brightness(leather).enhance(0.78)
    leather = ImageEnhance.Color(leather).enhance(0.70)
    out = leather.convert("RGBA")
    out.putalpha(m)
    _ROMNEY_CACHE = out
    return out


def draw_romney_hand(im: Image.Image, cx, by, s=1.0, drop=0.0):
    hand = romney_hand_layer()
    hw, hh = int(hand.width * s), int(hand.height * s)
    hand = hand.resize((hw, hh), Image.Resampling.LANCZOS)
    # wrist above the frame, fingers around the candle
    px = int(cx - hw * 0.44)
    py = int(by - hh * 0.84 - 680 * s * drop)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.ellipse((cx - hw * 0.34, by - hh * 0.30, cx + hw * 0.34, by + hh * 0.10),
               fill=(0, 0, 0, 130))
    sh = sh.filter(ImageFilter.GaussianBlur(24 * s))
    im.paste(sh, (0, 0), sh)
    im.paste(hand, (px, py), hand)
    return im


def draw_sleeve(im: Image.Image, cx, by, s=1.0, drop=0.0):
    """A dark sleeve entering diagonally from the top-left.

    The hand itself stays behind the candle; this keeps the silhouette
    believable without pretending to paint anatomy.
    """
    yoff = -620 * s * drop
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ink = (14, 10, 9, 255)
    mid = (33, 23, 18, 255)
    rim = (198, 134, 82)

    def P(x, y):
        return (cx + x * s, by + y * s + yoff)

    # sleeve, diagonal from the top edge to the candle
    d.polygon([P(-330, -860), P(-120, -860), P(-36, -420), P(-104, -330),
               P(-212, -352), P(-300, -520)], fill=ink)
    # lit fold
    d.polygon([P(-300, -860), P(-252, -860), P(-156, -420), P(-190, -360),
               P(-226, -392)], fill=mid)
    # cuff band
    d.polygon([P(-120, -500), P(-54, -470), P(-42, -400), P(-104, -330),
               P(-150, -360), P(-160, -440)], fill=(24, 17, 13, 255))
    d.line([P(-120, -500), P(-54, -470)], fill=(*rim, 110), width=max(2, int(3 * s)))
    d.line([P(-160, -440), P(-104, -330)], fill=(6, 4, 4, 240), width=max(2, int(4 * s)))
    # cuff stitching
    for k in range(5):
        t = k / 5.0
        d.line([P(-112 + 34 * t, -478 + 18 * t), P(-120 + 34 * t, -456 + 18 * t)],
               fill=(124, 84, 50, 190), width=max(1, int(2 * s)))
    # subtle warm rim from the candle on the cuff
    hl = Image.new("RGBA", im.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl)
    hd.line([P(-54, -470), P(-42, -400), P(-104, -330)], fill=(*rim, 95), width=max(2, int(4 * s)))
    hl = hl.filter(ImageFilter.GaussianBlur(2.4 * s))
    layer = Image.alpha_composite(layer, hl)
    layer = layer.filter(ImageFilter.GaussianBlur(0.4))
    im.paste(layer, (0, 0), layer)
    return im


def table_plane(im: Image.Image, top_y=380, top_w=840, bottom_w=2280) -> Image.Image:
    tex = cloth_texture(im.width, im.height, 7, (44, 18, 20), (116, 49, 43))
    mask = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(mask)
    cx = im.width // 2
    d.polygon([(cx - top_w // 2, top_y), (cx + top_w // 2, top_y),
               (cx + bottom_w // 2, im.height), (cx - bottom_w // 2, im.height)], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(2))
    # darken the far edge
    arr = np.asarray(tex).astype(np.float32)
    yy = np.mgrid[0:im.height, 0:im.width][0]
    grad = np.clip((yy - top_y) / 500, 0, 1) * 0.22 + 0.6
    arr *= grad[..., None]
    tex = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    return Image.composite(tex, im, mask)


def background_angled():
    im = Image.new("RGB", (W, H), NEAR_BLACK)
    # barely-there wall/room
    im = add_glow(im, (960, 660), 900, (48, 24, 20), 0.38)
    im = table_plane(im, 392, 760, 2260)
    # back edge shadow
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rectangle((0, 0, W, 392), fill=(3, 3, 3, 255))
    d.rectangle((0, 385, W, 405), fill=(4, 3, 3, 165))
    im.paste(layer, (0, 0), layer)
    return im


def text(d: ImageDraw.ImageDraw, xy, s, f, fill, tracking=0):
    x, y = xy
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill)
        x += d.textlength(ch, font=f) + tracking


def small_caps(d, xy, s, f, fill, tracking=4):
    text(d, xy, s, f, fill, tracking)


def opening_plate():
    im = background_angled()
    cx, by = 960, 790
    # ambient pool on cloth
    im = add_glow(im, (cx, by - 50), 560, (104, 48, 36), 0.55)
    # deck, slightly right, low in shadow
    im = draw_deck(im, (1190, 730), 190, -7, 12)
    # corner crystals
    im = crystal(im, 310, 760, 70, (148, 128, 168), "cluster")
    im = crystal(im, 1640, 700, 62, (72, 68, 66), "tower")
    # candle first, then the public-domain painted hand wrapped around it
    im = draw_candle_body(im, cx, by, 440, 92)
    im = draw_romney_hand(im, cx, by, 0.82)
    im = draw_flame(im, cx + 2, by - 458, 1.0, 1.0)
    return im


def frame_opening(path: Path):
    im = opening_plate()
    # foreground darkening + grain first, so the title is not vignetted
    im = vignette(im, 0.72, 1.9)
    im = grain(im, 4.0, 22)
    # title, quiet and small in the dark
    d = ImageDraw.Draw(im)
    d.text((112, 86), "霁", font=font(SERIF, 126), fill=(246, 232, 213))
    draw_subtitle(d, (120, 232), 34, (236, 210, 176))
    d.text((120, 282), "所求何物？因何而来？", font=font(SERIF, 22), fill=(206, 186, 160))
    im.save(path, quality=94)
    return im


def frame_overhead(path: Path):
    im = cloth_texture(W, H, 3, (50, 21, 23), (126, 51, 43))
    # table edge / cloth border
    im = vignette(im, 0.58, 1.75)
    im = add_glow(im, (390, 260), 720, (118, 55, 38), 0.46)
    d = ImageDraw.Draw(im, "RGBA")
    # stitched border, very restrained
    d.rounded_rectangle((68, 68, W - 68, H - 68), radius=4, outline=(151, 108, 62, 52), width=2)
    d.rounded_rectangle((82, 82, W - 82, H - 82), radius=2, outline=(151, 108, 62, 24), width=1)
    # cloth folds: a few soft, dark arcs so the table is not a flat fill
    folds = Image.new("RGBA", im.size, (0, 0, 0, 0))
    fd = ImageDraw.Draw(folds)
    for x0, y0, x1, y1, w in [(700, 120, 860, 900, 36), (1120, 80, 1180, 980, 28),
                              (250, 700, 1500, 930, 22), (1450, 160, 1520, 720, 24)]:
        fd.line([(x0, y0), ((x0 + x1) // 2 + 50, (y0 + y1) // 2), (x1, y1)],
                fill=(0, 0, 0, 26), width=w)
    folds = folds.filter(ImageFilter.GaussianBlur(28))
    im = Image.alpha_composite(im.convert("RGBA"), folds).convert("RGB")
    # grounding shadows
    for c, s in [((430, 590), (390, 150)), ((930, 585), (360, 190)),
                 ((280, 330), (180, 70)), ((1630, 330), (180, 70)),
                 ((270, 890), (180, 70)), ((1640, 890), (180, 70))]:
        im = shadow(im, c, s, 120, 30)
    # objects
    im = crystal(im, 280, 270, 112, (196, 198, 188), "point")
    im = crystal(im, 1630, 270, 106, (126, 92, 158), "cluster")
    im = crystal(im, 270, 830, 100, (58, 56, 58), "tower")
    im = crystal(im, 1640, 830, 102, (198, 157, 84), "tumble")
    im = draw_deck(im, (930, 535), 250, 7, 16)
    im = draw_candle_body(im, 430, 560, 300, 76)
    im = draw_flame(im, 431, 560 - 318, 0.90, 0.95)
    im = incense(im, 1470, 235, 1.0)
    im = smoke(im, (1478, 238), 520, 280, -1, 4, 34)
    im = smoke(im, (1472, 244), 470, 240, 1, 9, 26)
    im = feather(im, 1510, 690, 1.0, -24)
    im = dried_flowers(im, 1470, 835, 1.0)
    # small loose stones near lower-left, optional texture
    for i, (x, y, c) in enumerate([(690, 850, (124, 108, 94)), (735, 868, (82, 72, 64)), (650, 880, (152, 132, 104))]):
        im = crystal(im, x, y, 18 + i * 2, c, "tumble")
    # crop the empty margins, then grade
    im = im.crop((200, 140, 1720, 980)).resize((W, H), Image.Resampling.LANCZOS)
    im = vignette(im, 0.44, 2.1)
    im = grain(im, 4.2, 8)
    im.save(path, quality=94)
    return im


def frame_reading(path: Path):
    im = cloth_texture(W, H, 12, (38, 16, 18), (98, 41, 36))
    im = vignette(im, 0.62, 1.8)
    im = add_glow(im, (240, 150), 900, (122, 56, 36), 0.46)
    # no candle body here: the warm pool is enough, and the title needs the corner
    im = im.filter(ImageFilter.GaussianBlur(0.25))
    # panel
    panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(panel)
    pd.rectangle((1352, 118, 1832, 962), fill=(10, 9, 8, 198))
    pd.line([(1352, 118), (1832, 118)], fill=(161, 121, 70, 120), width=1)
    pd.line([(1352, 962), (1832, 962)], fill=(161, 121, 70, 60), width=1)
    im.paste(panel, (0, 0), panel)
    d = ImageDraw.Draw(im)
    # card faces
    cards = [("rws_moon.jpg", "月亮", "正位"), ("rws_star.jpg", "星星", "正位"), ("rws_high_priestess.jpg", "女祭司", "正位")]
    centers = [(556, 566), (836, 560), (1116, 570)]
    angles = [-7, 2, 8]
    for (fn, name, pos), c, a in zip(cards, centers, angles):
        card = load_card(REF / "cards" / fn, (238, 406), 0.16)
        im = card_with_shadow(im, card, c, a, 170)
        # ghost label above card
        lf = font(SERIF, 21)
        label = {"月亮": "过去", "星星": "现在", "女祭司": "未来"}[name]
        tw = d.textlength(label, font=lf)
        d.text((c[0] - tw / 2, c[1] - 268), label, font=lf, fill=(*GOLD_LIGHT, 150))
    # panel content
    px = 1392
    d.text((px, 156), "TAROT  /  01", font=font(SANS, 14), fill=(168, 142, 106))
    d.line([(px, 186), (px + 58, 186)], fill=(161, 121, 70, 150), width=1)
    d.text((px, 214), "月亮", font=font(SERIF, 52), fill=INK)
    d.text((px + 118, 238), "正位", font=font(SANS, 19), fill=(180, 154, 118))
    d.text((px, 294), "THE MOON", font=font(CORM, 31), fill=(214, 184, 145))
    d.text((px, 350), "关键词  /  不安 · 想象 · 潜意识", font=font(SANS, 16), fill=(192, 166, 136))
    body_lines = [
        "月光照见水面，也照见你",
        "不愿承认的波动。它没有",
        "给出答案，只是把暗处照",
        "亮了一点。先别急着解释，",
        "把梦和直觉记下来。",
    ]
    for i, line in enumerate(body_lines):
        d.text((px, 408 + i * 40), line, font=font(SERIF, 24), fill=(218, 200, 176))
    d.line([(px, 626), (px + 360, 626)], fill=(161, 121, 70, 42), width=1)
    d.text((px, 656), "牌阵  /  过去 · 现在 · 未来", font=font(SANS, 15), fill=(158, 136, 108))
    d.text((px, 698), "霁", font=font(SERIF, 20), fill=(188, 156, 112))
    d.text((px, 728), "把牌摆成你看见的形状。", font=font(SERIF, 19), fill=(152, 134, 112))
    # bottom hint
    d.text((120, 986), "轻抽一张  /  展开牌阵", font=font(SANS, 15), fill=(172, 150, 124))
    d.line([(112, 1014), (312, 1014)], fill=(128, 96, 60, 80), width=1)
    im = vignette(im, 0.30, 2.0)
    # title last, so the vignette does not mute it
    td = ImageDraw.Draw(im)
    td.text((120, 78), "霁", font=font(SERIF, 118), fill=(246, 232, 213))
    draw_subtitle(td, (128, 248), 32, (238, 212, 178))
    td.text((128, 298), "所求何物？因何而来？", font=font(SERIF, 22), fill=(208, 188, 160))
    im = grain(im, 3.5, 30)
    im.save(path, quality=94)
    return im


def animatic(path: Path):
    """Two seconds at 12fps, stepped. 960x540.

    The sleeve enters from the top-left; the hand stays behind the candle.
    This is deliberately a blockout: light, framing, timing, not anatomy.
    """
    aw, ah = W, H
    base = opening_plate()
    frames = []
    count = 24  # 2.0s @ 12fps
    for i in range(count):
        t = i / (count - 1)
        im = base.copy()
        # dark start: fade from black
        fade = ease((t - 0.04) / 0.30)
        if t < 0.34:
            im = Image.blend(Image.new("RGB", (aw, ah), (2, 2, 2)), im, fade)
        # flame breathes: a warm pulse over the existing flame
        pulse = 0.10 + 0.10 * (0.5 + 0.5 * np.sin(i * 2.2))
        im = add_glow(im, (962, 332), 260, (196, 108, 46), pulse)
        # slow push-in, like a held breath
        z = 1.0 + 0.045 * ease(t)
        cw, chh = int(aw / z), int(ah / z)
        left = int((aw - cw) / 2 - 8 * ease(t))
        top = int((ah - chh) / 2 - 16 * ease(t))
        im = im.crop((left, top, left + cw, top + chh)).resize((aw, ah), Image.Resampling.LANCZOS)
        im = vignette(im, 0.72, 1.9)
        # title fades in near the end
        title_t = ease((t - 0.66) / 0.22)
        if title_t > 0:
            ov = Image.new("RGBA", (aw, ah), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            od.text((112, 86), "霁", font=font(SERIF, 126), fill=(*INK, int(255 * title_t)))
            draw_subtitle(od, (120, 232), 34, (222, 195, 160, int(235 * title_t)))
            od.text((120, 282), "所求何物？因何而来？", font=font(SERIF, 22), fill=(174, 154, 128, int(230 * title_t)))
            im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
        im = grain(im, 4.0, 100 + i).resize((960, 540), Image.Resampling.LANCZOS)
        frames.append(im.convert("RGB"))
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=83, loop=0, optimize=True, disposal=2)
    # contact sheet of 6 moments
    picks = [0, 5, 9, 13, 17, 23]
    sheet = Image.new("RGB", (3 * 480, 2 * 270 + 0), (7, 6, 5))
    for k, idx in enumerate(picks):
        thumb = frames[idx].resize((480, 270), Image.Resampling.LANCZOS)
        sheet.paste(thumb, ((k % 3) * 480, (k // 3) * 270))
    sheet.save(OUT / "animatic-contact-sheet.jpg", quality=92)
    return frames


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("overhead", "all"):
        frame_overhead(OUT / "styleframe-02-overhead.jpg")
        print("overhead ok")
    if which in ("opening", "all"):
        frame_opening(OUT / "styleframe-01-opening.jpg")
        print("opening ok")
    if which in ("reading", "all"):
        frame_reading(OUT / "styleframe-03-reading.jpg")
        print("reading ok")
    if which in ("animatic", "all"):
        animatic(OUT / "opening-2s.gif")
        print("animatic ok")


if __name__ == "__main__":
    main()