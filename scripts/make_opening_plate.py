"""Compose the opening plate with the deck and stones present.

The interactive table layers the deck and stones over a clean plate.  During the
opening, those DOM layers are not visible yet, so the reveal looked empty.  This
script bakes a quiet, uncluttered version of the table for the reveal.
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SCENE = ROOT / "src" / "assets" / "scene"
CRYSTALS = ROOT / "src" / "assets" / "crystals"
OUT = SCENE / "opening-plate.jpg"

LAYOUT = {
    "clear": (1292, 320, 86, 80, -8),
    "silver-obsidian": (1366, 362, 92, 86, 9),
    "green-fluorite": (1428, 404, 74, 92, -5),
    "peridot": (1308, 448, 74, 82, 7),
    "blue-calcite": (1520, 610, 78, 72, -10),
    "obsidian": (1452, 548, 92, 100, 5),
    "amethyst": (1296, 508, 98, 94, -4),
    "garnet": (1486, 600, 62, 58, 12),
    "smoky-quartz": (1376, 460, 84, 76, -7),
    "yellow-fluorite": (1392, 538, 72, 76, 8),
}


def place(im: Image.Image, sprite: Image.Image, x: int, y: int, w: int, h: int, angle: float):
    sprite = sprite.convert("RGBA").resize((w, h), Image.LANCZOS)
    sprite = sprite.rotate(angle, resample=Image.BICUBIC, expand=True)
    # The layout values are centre points.
    im.alpha_composite(sprite, (int(x - sprite.width / 2), int(y - sprite.height / 2)))


def main():
    base = Image.open(SCENE / "table-new.jpg").convert("RGBA")
    deck = Image.open(SCENE / "deck.png").convert("RGBA")
    deck = deck.resize((312, 402), Image.LANCZOS)
    base.alpha_composite(deck, (804, 390))

    for stone_id, (x, y, w, h, r) in LAYOUT.items():
        path = CRYSTALS / f"{stone_id}.png"
        if path.exists():
            place(base, Image.open(path), x, y, w, h, r)

    # Slight grade so the baked plate matches the live table's vignette.
    base = base.convert("RGB")
    base.save(OUT, quality=92, subsampling=1)
    print(OUT, base.size)


if __name__ == "__main__":
    main()