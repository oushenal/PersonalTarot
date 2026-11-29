from PIL import Image, ImageDraw, ImageFont
import numpy as np, math, os

W, H = 600, 1000
INK = (232, 192, 138)
GOLD = (201, 159, 99)
GOLD_HI = (226, 188, 132)
DEEP = (42, 18, 22)

# vertical gradient + a soft central glow, so the back still reads at 132px
y = np.linspace(0, 1, H)[:, None]
base = np.zeros((H, W, 3), dtype=np.float32)
for i, c in enumerate((26, 10, 14)):
    base[:, :, i] = c + ((42, 18, 22)[i] - c) * y
xx, yy = np.meshgrid(np.arange(W), np.arange(H))
d = np.sqrt(((xx - 300) / 300) ** 2 + ((yy - 430) / 500) ** 2)
glow = np.clip(1 - d, 0, 1) ** 2
for i, c in enumerate((24, 8, 4)):
    base[:, :, i] += glow * c
img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")
d = ImageDraw.Draw(img, "RGBA")

# star field
rng = np.random.default_rng(1909)
for _ in range(90):
    x, y0 = rng.integers(30, W - 30), rng.integers(30, H - 30)
    r = rng.choice([1, 1, 1, 2])
    d.ellipse((x - r, y0 - r, x + r, y0 + r), fill=(201, 159, 99, rng.integers(20, 55)))

# thick, readable frame
d.rounded_rectangle((22, 22, W - 22, H - 22), radius=30, outline=GOLD_HI + (220,), width=9)
d.rounded_rectangle((46, 46, W - 46, H - 46), radius=18, outline=GOLD + (150,), width=3)

# corner marks
for cx, cy, sx, sy in ((22, 22, 1, 1), (W - 22, 22, -1, 1), (22, H - 22, 1, -1), (W - 22, H - 22, -1, -1)):
    d.line((cx + 16 * sx, cy, cx + 66 * sx, cy), fill=GOLD_HI + (210,), width=4)
    d.line((cx, cy + 16 * sy, cx, cy + 66 * sy), fill=GOLD_HI + (210,), width=4)

# central sigil: concentric circles, crescent, diamond
cx, cy = 300, 425
d.ellipse((cx - 154, cy - 154, cx + 154, cy + 154), outline=GOLD_HI + (230,), width=9)
d.ellipse((cx - 120, cy - 120, cx + 120, cy + 120), outline=GOLD + (190,), width=3)
d.arc((cx - 132, cy - 132, cx + 132, cy + 132), start=32, end=322, fill=INK + (235,), width=12)
for a in (20, 80, 140, 200, 260, 320):
    px = cx + math.cos(math.radians(a)) * 154
    py = cy + math.sin(math.radians(a)) * 154
    d.ellipse((px - 5, py - 5, px + 5, py + 5), fill=INK + (240,))

# diamond / axis
d.polygon([(cx, cy - 58), (cx + 44, cy), (cx, cy + 58), (cx - 44, cy)], outline=GOLD_HI + (240,), width=7)
d.line((cx, cy - 104, cx, cy - 64), fill=INK + (220,), width=5)
d.line((cx, cy + 64, cx, cy + 104), fill=INK + (220,), width=5)

# small sun / star below the seal
d.line((cx - 54, 742, cx + 54, 742), fill=GOLD + (140,), width=2)

font_path = r"C:\Windows\Fonts\NotoSerifSC-VF.ttf"
seal_font = ImageFont.truetype(font_path, 104)
small_font = ImageFont.truetype(font_path, 22)
try:
    d.text((cx, 820), "霁", font=seal_font, fill=INK + (245,), anchor="mm")
except Exception:
    d.text((cx, 790), "霁", font=seal_font, fill=INK + (245,))
d.text((cx, 892), "T A R O T   ·   1 9 0 9", font=small_font, fill=GOLD + (170,), anchor="mm")

out = r"D:\AI相关\dsh\游戏尝试3\塔罗\src\assets\cards\back.webp"
img.save(out, "WEBP", quality=92, method=6)
print(out, img.size, os.path.getsize(out))