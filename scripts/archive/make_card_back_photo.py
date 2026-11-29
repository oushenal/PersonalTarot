"""Rectify the actual painted deck-top into a straight 3:5 card back."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

ROOT = Path(r"D:\AI相关\dsh\游戏尝试3\塔罗")
SRC = ROOT / "src" / "assets" / "scene" / "deck.png"
OUT = ROOT / "src" / "assets" / "cards" / "back.webp"

# top, left, right, bottom corners of the top card in deck.png
# order for Image.QUAD: upper-left, lower-left, lower-right, upper-right
QUAD = (37, 47, 73, 458, 356, 437, 323, 17)


def main():
    im = Image.open(SRC).convert("RGB")
    warped = im.transform((600, 1000), Image.QUAD, QUAD, resample=Image.BICUBIC)
    # gently lift the midtones; the plate is dark but the card should keep its wear
    warped = ImageEnhance.Brightness(warped).enhance(1.10)
    warped = ImageEnhance.Contrast(warped).enhance(1.07)
    warped = ImageEnhance.Color(warped).enhance(1.04)
    warped = warped.filter(ImageFilter.UnsharpMask(radius=1.2, percent=90, threshold=2))
    # The bottom few pixels are the page block under the top card. Crop just
    # above it and let the 8% vertical re-fit keep the cover's proportions.
    warped = warped.crop((0, 0, 600, 920)).resize((600, 1000), Image.LANCZOS)
    mask = Image.new("L", (600, 1000), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 599, 999), radius=26, fill=255)
    out = Image.new("RGBA", (600, 1000), (0, 0, 0, 0))
    out.paste(warped, (0, 0), mask)
    out.save(OUT, "WEBP", quality=92, method=6)
    print("wrote", OUT)


if __name__ == "__main__":
    main()