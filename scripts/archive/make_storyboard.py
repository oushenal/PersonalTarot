"""Generate the 6-frame intro storyboard v0.2 for 霁.

This is a composition / light / timing sketch, not final art.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "storyboard" / "开场分镜.png"

FW, FH = 640, 360
GAP = 28
MARGIN = 54
HEADER = 132
CAP = 92
COLS, ROWS = 3, 2
W = MARGIN * 2 + COLS * FW + (COLS - 1) * GAP
H = HEADER + ROWS * (FH + CAP) + (ROWS - 1) * GAP + 54

BG = (10, 9, 8)
INK = (232, 216, 194)
MUTED = (169, 151, 127)
FAINT = (142, 127, 107)
GOLD = (201, 159, 99)
WAX = (232, 192, 138)
SERIF = r"C:\Windows\Fonts\NotoSerifSC-VF.ttf"
SANS = r"C:\Windows\Fonts\NotoSansSC-VF.ttf"
UNCIAL = str(ROOT / "src" / "assets" / "fonts" / "UncialAntiqua-Regular.ttf")
CORMORANT = str(ROOT / "src" / "assets" / "fonts" / "CormorantUnicase-Regular.ttf")


def fs(size):
    return ImageFont.truetype(SERIF, size=size)


def fn(size):
    return ImageFont.truetype(SANS, size=size)


def fu(size):
    return ImageFont.truetype(UNCIAL, size=size)


def fc(size):
    return ImageFont.truetype(CORMORANT, size=size)


def subtitle(draw, xy, size, fill):
    x, y = xy
    f1, f2 = fc(int(size * 1.06)), fu(int(size * 0.98))
    a, b = "What do you ", "seek for?"
    draw.text((x, y), a, font=f1, fill=fill)
    x += draw.textlength(a, font=f1)
    draw.text((x, y - 1), b, font=f2, fill=fill)


def radial_glow(size, center, radius, color=(255, 168, 86), strength=130):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    dist = np.sqrt((xx - center[0]) ** 2 + (yy - center[1]) ** 2)
    falloff = np.clip(1.0 - dist / radius, 0, 1) ** 2.2
    a = (falloff * strength).astype(np.uint8)
    layer = np.zeros((h, w, 4), dtype=np.uint8)
    layer[:, :, 0] = color[0]
    layer[:, :, 1] = color[1]
    layer[:, :, 2] = color[2]
    layer[:, :, 3] = a
    return Image.fromarray(layer, "RGBA")


def vignette(im, strength=150):
    w, h = im.size
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = w * 0.5, h * 0.56
    dist = np.sqrt(((xx - cx) / w) ** 2 + ((yy - cy) / h) ** 2)
    a = np.clip((dist - 0.33) * strength, 0, 210).astype(np.uint8)
    layer = np.zeros((h, w, 4), dtype=np.uint8)
    layer[:, :, 0] = 8
    layer[:, :, 1] = 7
    layer[:, :, 2] = 6
    layer[:, :, 3] = a
    return Image.alpha_composite(im.convert("RGBA"), Image.fromarray(layer, "RGBA")).convert("RGB")


def flame(im, x, y, scale=1.0):
    """Flame layer, always painted after the hand so it stays in front."""
    d = ImageDraw.Draw(im, "RGBA")
    body_h = int(60 * scale)
    fh = 27 * scale
    fw = 10 * scale
    d.polygon([(x, y - body_h - fh), (x + fw, y - body_h - fh * 0.34), (x, y - body_h + 4), (x - fw, y - body_h - fh * 0.34)], fill=(255, 208, 138))
    d.polygon([(x, y - body_h - fh * 0.7), (x + fw * 0.5, y - body_h - fh * 0.24), (x, y - body_h + 2), (x - fw * 0.5, y - body_h - fh * 0.24)], fill=(255, 241, 198))
    d.ellipse([x - fw * 0.34, y - body_h - fh * 0.52, x + fw * 0.34, y - body_h - fh * 0.14], fill=(255, 252, 228))
    im.paste(radial_glow(im.size, (x, y - body_h - fh * 0.4), 160 * scale, strength=155), (0, 0), radial_glow(im.size, (x, y - body_h - fh * 0.4), 160 * scale, strength=155))


def candle(im, x, y, scale=1.0, with_flame=True):
    """Candle at (x,y) = base centre."""
    d = ImageDraw.Draw(im, "RGBA")
    body_w = int(15 * scale)
    body_h = int(60 * scale)
    d.ellipse([x - 23 * scale, y - 7 * scale, x + 23 * scale, y + 7 * scale], fill=(57, 38, 27), outline=(92, 64, 40))
    d.rectangle([x - 19 * scale, y - 14 * scale, x + 19 * scale, y], fill=(48, 32, 23))
    d.rounded_rectangle([x - body_w / 2, y - body_h, x + body_w / 2, y - 4 * scale], radius=4, fill=(206, 170, 126))
    d.rectangle([x - body_w / 2, y - body_h, x - body_w / 2 + 5, y - 4], fill=(232, 196, 150))
    d.line([x, y - body_h, x, y - body_h - 5 * scale], fill=(30, 23, 18), width=max(1, int(scale)))
    if with_flame:
        flame(im, x, y, scale)


def hand_top(im, x, y, scale=1.0, alpha=255):
    """Gloved hand entering from the top edge; (x,y) = candle base centre."""
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    glove = (19, 15, 14, alpha)
    edge = (74, 53, 40, alpha)
    # cuff / sleeve above the frame
    d.rounded_rectangle([x - 33 * scale, y - 150 * scale, x + 33 * scale, y - 64 * scale], radius=13, fill=(22, 17, 16, alpha), outline=edge, width=max(1, int(scale)))
    # palm, viewed from above, fingers pointing down around the base
    d.ellipse([x - 38 * scale, y - 72 * scale, x + 38 * scale, y - 20 * scale], fill=glove, outline=edge, width=max(1, int(1.1 * scale)))
    for i, dx in enumerate((-26, -9, 9, 26)):
        fx = x + dx * scale
        d.rounded_rectangle([fx - 8 * scale, y - 38 * scale, fx + 8 * scale, y + 2 * scale], radius=7, fill=glove, outline=edge, width=max(1, int(scale)))
    # thumb on the inside
    d.rounded_rectangle([x + 25 * scale, y - 52 * scale, x + 48 * scale, y - 14 * scale], radius=8, fill=glove, outline=edge, width=max(1, int(scale)))
    # soft rim light on the knuckles
    d.arc([x - 38 * scale, y - 72 * scale, x + 38 * scale, y - 20 * scale], 200, 340, fill=(126, 84, 53, alpha), width=max(1, int(1.3 * scale)))
    im.paste(layer, (0, 0), layer)


def hand_grip_front(im, x, y, scale=1.0, alpha=255):
    """Fingertips in front of the candle base, so the grip reads without hiding the flame."""
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    glove = (22, 17, 15, alpha)
    edge = (83, 59, 43, alpha)
    for dx in (-25, -8, 9, 25):
        fx = x + dx * scale
        d.ellipse([fx - 9 * scale, y - 13 * scale, fx + 9 * scale, y + 2 * scale], fill=glove, outline=edge,
                  width=max(1, int(0.8 * scale)))
        d.arc([fx - 8 * scale, y - 12 * scale, fx + 8 * scale, y + 1 * scale], 210, 330,
              fill=(122, 82, 52, alpha), width=max(1, int(0.9 * scale)))
    d.ellipse([x + 26 * scale, y - 16 * scale, x + 46 * scale, y + 3 * scale], fill=glove, outline=edge,
              width=max(1, int(0.8 * scale)))
    im.paste(layer, (0, 0), layer)


def table(im, top=150, top_l=80, top_r=560, bottom_l=-10, bottom_r=650):
    d = ImageDraw.Draw(im, "RGBA")
    d.polygon([(top_l, top), (top_r, top), (bottom_r, FH), (bottom_l, FH)], fill=(31, 20, 18, 255))
    d.polygon([(top_l, top + 6), (top_r, top + 4), (top_r, top + 22), (top_l, top + 24)], fill=(46, 29, 24, 255))
    d.line([(top_l, top + 7), (top_r, top + 5)], fill=(84, 55, 38, 220), width=2)
    # cloth folds follow the perspective edges
    for i in range(5):
        k = 0.12 + i * 0.16
        y0 = top + (FH - top) * k
        xl = top_l + (bottom_l - top_l) * k
        xr = top_r + (bottom_r - top_r) * k
        pts = [(xl, y0 + 8 * math.sin(i)), (xr * 0.34 + xl * 0.66, y0 - 5), (xr * 0.68 + xl * 0.32, y0 + 7), (xr, y0 - 3)]
        d.line(pts, fill=(53, 33, 27, 120), width=2)


def deck(im, x, y, scale=1.0, fan=False):
    d = ImageDraw.Draw(im, "RGBA")
    w, h = 42 * scale, 66 * scale
    for i in range(5):
        d.rounded_rectangle([x - w / 2 + i * 1.4, y - h + i * 1.2, x + w / 2 + i * 1.4, y + i * 1.2], radius=3,
                            fill=(55, 33, 30), outline=(96, 65, 42), width=1)
    d.rounded_rectangle([x - w / 2, y - h, x + w / 2, y], radius=3, fill=(72, 38, 35), outline=(154, 112, 65), width=1)
    d.rectangle([x - w * 0.32, y - h * 0.76, x + w * 0.32, y - h * 0.24], outline=(174, 132, 78), width=1)
    d.ellipse([x - 3, y - h * 0.54, x + 3, y - h * 0.46], fill=(201, 159, 99))
    if fan:
        # 13 thin cards radiating from the deck centre, like a hand of cards
        for i in range(-6, 7):
            ang = math.radians(i * 8 - 90)
            ux, uy = math.cos(ang), math.sin(ang)
            vx, vy = -math.sin(ang), math.cos(ang)
            cx = x + ux * 86 * scale
            cy = y - h * 0.18 + uy * 54 * scale
            half_l, half_w = 14 * scale, 5 * scale
            pts = [
                (cx - ux * half_l - vx * half_w, cy - uy * half_l - vy * half_w),
                (cx - ux * half_l + vx * half_w, cy - uy * half_l + vy * half_w),
                (cx + ux * half_l + vx * half_w, cy + uy * half_l + vy * half_w),
                (cx + ux * half_l - vx * half_w, cy + uy * half_l - vy * half_w),
            ]
            d.polygon(pts, fill=(94, 55, 48), outline=(158, 112, 68))
            d.line([(cx - ux * half_l, cy - uy * half_l), (cx + ux * half_l, cy + uy * half_l)], fill=(190, 143, 88), width=1)


def crystal(im, x, y, scale=1.0, color=(188, 180, 168)):
    d = ImageDraw.Draw(im, "RGBA")
    pts = [(x, y - 18 * scale), (x + 7 * scale, y - 8 * scale), (x + 5 * scale, y), (x - 5 * scale, y), (x - 7 * scale, y - 8 * scale)]
    d.polygon(pts, fill=color, outline=(221, 210, 194))
    d.line([(x, y - 17 * scale), (x + 1, y)], fill=(240, 231, 214), width=1)


def incense(im, x, y, scale=1.0):
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([x - 8 * scale, y - 9 * scale, x + 8 * scale, y], radius=3, fill=(65, 49, 35), outline=(110, 78, 48))
    d.line([(x, y - 10 * scale), (x, y - 42 * scale)], fill=(120, 84, 52), width=1)
    pts = []
    for t in np.linspace(0, 1, 24):
        pts.append((x + math.sin(t * 5.1) * 14 * t - t * 18, y - 42 * scale - t * 60 * scale))
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.line(pts, fill=(196, 190, 178, 80), width=1)
    im.paste(layer, (0, 0), layer)


def feather(im, x, y, scale=1.0):
    d = ImageDraw.Draw(im, "RGBA")
    d.line([(x, y), (x + 48 * scale, y - 50 * scale)], fill=(154, 123, 84), width=1)
    for i in range(7):
        t = 0.2 + i * 0.09
        bx, by = x + 48 * scale * t, y - 50 * scale * t
        d.line([(bx, by), (bx + 9 * scale, by - 12 * scale)], fill=(105, 82, 58, 150), width=1)


def dried(im, x, y, scale=1.0):
    d = ImageDraw.Draw(im, "RGBA")
    for ang in (-26, -10, 10, 28):
        ex, ey = x + math.sin(math.radians(ang)) * 24 * scale, y - 48 * scale
        d.line([(x, y), (ex, ey)], fill=(86, 62, 43), width=1)
        d.ellipse([ex - 4, ey - 4, ex + 4, ey + 4], fill=(112, 76, 52), outline=(150, 106, 66))


def draw_frame(idx):
    im = Image.new("RGB", (FW, FH), (8, 7, 7))
    if idx >= 1:
        im.paste(radial_glow((FW, FH), (320 if idx < 3 else 250, 170 if idx < 3 else 140), 260, strength=42), (0, 0),
                 radial_glow((FW, FH), (320 if idx < 3 else 250, 170 if idx < 3 else 140), 260, strength=42))
    d = ImageDraw.Draw(im, "RGBA")

    if idx == 0:
        d.ellipse([318, 186, 322, 190], fill=(255, 148, 74))
        im.paste(radial_glow((FW, FH), (320, 188), 46, strength=110), (0, 0), radial_glow((FW, FH), (320, 188), 46, strength=110))
    elif idx == 1:
        # angled top-down, candle at table centre, hand from the top edge
        table(im, top=158, top_l=64, top_r=576)
        candle(im, 320, 226, 1.02, with_flame=False)
        hand_top(im, 320, 232, 0.62)
        flame(im, 320, 226, 1.02)
    elif idx == 2:
        # candle moved upper-left; ghost pose shows the stepped, stop-motion feel
        table(im, top=146, top_l=56, top_r=584)
        # ghost of the previous grip at table centre
        ghost = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        hand_top(ghost, 300, 226, 0.58, alpha=64)
        im.paste(ghost, (0, 0), ghost)
        candle(im, 128, 150, 0.9, with_flame=False)
        hand_top(im, 128, 156, 0.56)
        flame(im, 128, 150, 0.9)
        d = ImageDraw.Draw(im, "RGBA")
        d.line([(214, 214), (248, 184)], fill=(204, 160, 105, 72), width=1)
        d.line([(240, 236), (275, 208)], fill=(204, 160, 105, 52), width=1)
    elif idx == 3:
        # camera rises toward overhead; props all already present
        table(im, top=42, top_l=28, top_r=612, bottom_l=-18, bottom_r=658)
        candle(im, 116, 104, 0.82)
        crystal(im, 54, 58, 0.7, (206, 202, 190))
        crystal(im, 588, 58, 0.7, (143, 111, 175))
        crystal(im, 54, 326, 0.7, (63, 62, 64))
        crystal(im, 588, 326, 0.7, (203, 168, 87))
        deck(im, 320, 230, 1.0)
        incense(im, 512, 82, 0.9)
        feather(im, 548, 250, 0.9)
        dried(im, 520, 320, 0.9)
        d.text((230, 34), "机位上升 / 桌面展开", font=fn(10), fill=(198, 166, 122, 190))
    elif idx == 4:
        # fully overhead; title and subtitle appear
        table(im, top=0, top_l=0, top_r=FW, bottom_l=0, bottom_r=FW)
        candle(im, 104, 92, 0.82)
        crystal(im, 46, 45, 0.7, (206, 202, 190))
        crystal(im, 594, 45, 0.7, (143, 111, 175))
        crystal(im, 46, 332, 0.7, (63, 62, 64))
        crystal(im, 594, 332, 0.7, (203, 168, 87))
        deck(im, 322, 232, 1.0)
        incense(im, 525, 72, 0.85)
        feather(im, 552, 242, 0.9)
        dried(im, 526, 326, 0.9)
        d.text((46, 230), "霁", font=fs(52), fill=(232, 214, 190))
        subtitle(d, (48, 292), 21, (222, 197, 162))
        d.text((48, 340), "所求何物？因何而来？", font=fn(10), fill=(182, 162, 139))
    else:
        # deck ready, fan preview, two modes
        table(im, top=0, top_l=0, top_r=FW, bottom_l=0, bottom_r=FW)
        candle(im, 96, 88, 0.8)
        crystal(im, 44, 44, 0.68, (206, 202, 190))
        crystal(im, 596, 44, 0.68, (143, 111, 175))
        crystal(im, 44, 334, 0.68, (63, 62, 64))
        crystal(im, 596, 334, 0.68, (203, 168, 87))
        deck(im, 330, 236, 1.0, fan=True)
        incense(im, 522, 70, 0.85)
        feather(im, 550, 244, 0.9)
        d.text((52, 238), "轻抽一张", font=fs(17), fill=(225, 204, 176))
        d.text((52, 268), "展开牌阵", font=fs(17), fill=(184, 165, 142))
        d.line([(52, 258), (138, 258)], fill=(160, 121, 73, 190), width=1)
        d.line([(52, 288), (138, 288)], fill=(132, 102, 66, 120), width=1)

    im = vignette(im, 162 if idx < 3 else 118)
    arr = np.asarray(im).astype(np.float32)
    arr = np.clip(arr + np.random.default_rng(idx + 3).normal(0, 4.2, (FH, FW, 1)), 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


def main():
    board = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(board)
    d.text((MARGIN, 42), "开场 · 六帧分镜", font=fs(30), fill=INK)
    d.text((MARGIN, 84), "8.0 秒 / 2.5D + three.js 机位 / 手从画面上缘进入 / 8–12fps 逐格感 / 烛光是唯一主光源", font=fn(12), fill=MUTED)
    d.line([MARGIN, 112, W - MARGIN, 112], fill=(55, 46, 38), width=1)

    captions = [
        ("01 / 黑场", "0.0–0.6s", "全黑。只有一粒火星，和房间的底噪。"),
        ("02 / 点燃", "0.6–1.8s", "火苗立住。戴手套的手从画面上缘伸入，托住桌心的烛台。"),
        ("03 / 移烛", "1.8–3.2s", "手把烛台从桌心移到左上；动作是 8–12fps 的逐格感。"),
        ("04 / 俯看", "3.2–5.0s", "手退出。机位从斜俯视升到正上方，桌面道具全部显形。"),
        ("05 / 命名", "5.0–6.4s", "标题「霁」与英文副题浮出。所求何物？因何而来？"),
        ("06 / 待抽", "6.4–8.0s", "牌堆进入待抽状态；简洁 / 展开两种方式出现。"),
    ]

    for i in range(6):
        col, row = i % 3, i // 3
        x = MARGIN + col * (FW + GAP)
        y = HEADER + row * (FH + CAP + GAP)
        frame = draw_frame(i)
        board.paste(frame, (x, y))
        d.rectangle([x, y, x + FW, y + FH], outline=(62, 51, 41), width=1)
        d.text((x, y + 14), captions[i][0], font=fn(12), fill=GOLD)
        d.text((x + FW - 78, y + 14), captions[i][1], font=fn(11), fill=(138, 121, 101))
        d.text((x, y + FH + 22), captions[i][2], font=fn(11), fill=MUTED)

    d.line([MARGIN, H - 38, W - MARGIN, H - 38], fill=(55, 46, 38), width=1)
    d.text((MARGIN, H - 26), "草图只定构图、光位、机位与节奏；材质、手部细节、烟的形态在风格帧阶段再定。", font=fn(11), fill=(126, 112, 95))
    d.text((W - 150, H - 26), "storyboard 02 / 02", font=fn(11), fill=GOLD)

    board.save(OUT, quality=94)
    print(f"wrote {OUT} {board.size}")


if __name__ == "__main__":
    main()