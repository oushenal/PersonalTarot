#!/usr/bin/env python3
"""Download the curated public-domain / CC reference set for the tarot site.

All images are saved under references/images/<group>/ and a machine-readable
manifest plus a contact sheet are generated. Re-run with --contact-only to
rebuild only the contact sheet.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
IMG_ROOT = ROOT / "references" / "images"
UA = "CandleTarotReferenceBoard/1.0 (local design research; contact: local)"

# Curated list. `url` is a Wikimedia thumb/original URL or Special:Redirect.
# Licenses are recorded for the internal moodboard; final site art will be original.
ITEMS = [
    # --- Lighting, composition, material ---
    {
        "group": "paintings",
        "file": "la_tour_magdalene.jpg",
        "title": "The Penitent Magdalene — Georges de La Tour",
        "url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b9/Georges_de_La_Tour_006.jpg/1280px-Georges_de_La_Tour_006.jpg",
        "page": "https://commons.wikimedia.org/wiki/File:Georges_de_La_Tour_006.jpg",
        "license": "Public domain",
        "author": "Georges de La Tour",
        "note": "Single candle as the only light source; hand, wax, sleeve and face are all modelled by one warm falloff. Key reference for the intro lighting.",
    },
    {
        "group": "paintings",
        "file": "caravaggio_fortune_teller.jpg",
        "title": "The Fortune Teller — Caravaggio (Louvre)",
        "url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/1/14/The_Fortune_Teller-Caravaggio_%28Louvre%29.jpg/1280px-The_Fortune_Teller-Caravaggio_%28Louvre%29.jpg",
        "page": "https://commons.wikimedia.org/wiki/File:The_Fortune_Teller-Caravaggio_(Louvre).jpg",
        "license": "Public domain",
        "author": "Caravaggio",
        "note": "Two pairs of hands, a palm reading, fabric and a shallow dark ground. Reference for the gloved hand's pose and the intimate, slightly conspiratorial mood.",
    },
    {
        "group": "paintings",
        "file": "waterhouse_crystal_ball.jpg",
        "title": "The Crystal Ball — John William Waterhouse",
        "url": "https://upload.wikimedia.org/wikipedia/commons/9/99/John_William_Waterhouse_-_The_Crystal_Ball.JPG",
        "page": "https://commons.wikimedia.org/wiki/File:John_William_Waterhouse_-_The_Crystal_Ball.JPG",
        "license": "Public domain",
        "author": "John William Waterhouse",
        "note": "Occult still life without neon or purple: smoke, bowl, fabric, a seated figure. Reference for the reading atmosphere, not for literal composition.",
    },
    {
        "group": "paintings",
        "file": "claesz_candle.jpg",
        "title": "Still Life with Lighted Candle — Pieter Claesz",
        "url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/1/1f/Pieter_Claesz_-_Still_Life_with_Lighted_Candle_-_947_-_Mauritshuis.jpg/1280px-Pieter_Claesz_-_Still_Life_with_Lighted_Candle_-_947_-_Mauritshuis.jpg",
        "page": "https://commons.wikimedia.org/wiki/File:Pieter_Claesz_-_Still_Life_with_Lighted_Candle_-_947_-_Mauritshuis.jpg",
        "license": "Public domain",
        "author": "Pieter Claesz",
        "note": "Tabletop choreography: a dark cloth, a few objects, one flame. Reference for the right-hand prop cluster (stones, dried flowers, incense).",
    },
    {
        "group": "paintings",
        "file": "candlelight_singer.jpg",
        "title": "Le Jeune Chanteur — The Candlelight Master",
        "url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d8/Ma%C3%AEtre_%C3%A0_la_Chandelle_-_Le_Jeune_Chanteur_%281650%29.jpg/1280px-Ma%C3%AEtre_%C3%A0_la_Chandelle_-_Le_Jeune_Chanteur_%281650%29.jpg",
        "page": "https://commons.wikimedia.org/wiki/File:Ma%C3%AEtre_%C3%A0_la_Chandelle_-_Le_Jeune_Chanteur_(1650).jpg",
        "license": "Public domain",
        "author": "The Candlelight Master",
        "note": "A hand shielding / holding a candle, with the flame close to skin. Reference for the hand-candle silhouette and the warm rim light.",
    },
    # --- Tarot deck material ---
    {
        "group": "cards",
        "file": "rws_star.jpg",
        "title": "The Star — Rider–Waite–Smith",
        "url": "https://commons.wikimedia.org/wiki/Special:Redirect/file/RWS_Tarot_17_Star.jpg",
        "page": "https://commons.wikimedia.org/wiki/File:RWS_Tarot_17_Star.jpg",
        "license": "Public domain",
        "author": "Pamela Colman Smith",
        "note": "The visual tone we want to echo: flat, symbolic, quiet, a limited palette. Not necessarily the final deck art.",
    },
    {
        "group": "cards",
        "file": "rws_moon.jpg",
        "title": "The Moon — Rider–Waite–Smith",
        "url": "https://commons.wikimedia.org/wiki/Special:Redirect/file/RWS_Tarot_18_Moon.jpg",
        "page": "https://commons.wikimedia.org/wiki/File:RWS_Tarot_18_Moon.jpg",
        "license": "Public domain",
        "author": "Pamela Colman Smith",
        "note": "A card that reads well at small size: one strong silhouette, two towers, a path. Reference for card legibility on a dark table.",
    },
    {
        "group": "cards",
        "file": "rws_high_priestess.jpg",
        "title": "The High Priestess — Rider–Waite–Smith",
        "url": "https://commons.wikimedia.org/wiki/Special:Redirect/file/RWS_Tarot_02_High_Priestess.jpg",
        "page": "https://commons.wikimedia.org/wiki/File:RWS_Tarot_02_High_Priestess.jpg",
        "license": "Public domain",
        "author": "Pamela Colman Smith",
        "note": "Symmetry and held secrecy; useful for the back-of-card / face-down state.",
    },
    {
        "group": "cards",
        "file": "rws_death.jpg",
        "title": "Death — Rider–Waite–Smith",
        "url": "https://commons.wikimedia.org/wiki/Special:Redirect/file/RWS_Tarot_13_Death.jpg",
        "page": "https://commons.wikimedia.org/wiki/File:RWS_Tarot_13_Death.jpg",
        "license": "Public domain",
        "author": "Pamela Colman Smith",
        "note": "A card people recognise instantly; a test for how much detail survives the card size.",
    },
    {
        "group": "cards",
        "file": "rws_ace_cups.jpg",
        "title": "Ace of Cups — Rider–Waite–Smith",
        "url": "https://commons.wikimedia.org/wiki/Special:Redirect/file/RWS_Tarot_Ace_of_Cups.jpg",
        "page": "https://commons.wikimedia.org/wiki/File:RWS_Tarot_Ace_of_Cups.jpg",
        "license": "Public domain",
        "author": "Pamela Colman Smith",
        "note": "Ace cards carry the suit's whole visual language; useful when designing a consistent original deck.",
    },
    {
        "group": "cards",
        "file": "rws_back.jpg",
        "title": "Waite–Smith Roses and Lilies card back",
        "url": "https://upload.wikimedia.org/wikipedia/commons/f/fc/Waite%E2%80%93Smith_Tarot_Roses_and_Lilies_cropped.jpg",
        "page": "https://commons.wikimedia.org/wiki/File:Waite%E2%80%93Smith_Tarot_Roses_and_Lilies_cropped.jpg",
        "license": "Public domain",
        "author": "Unknown, possibly Pamela Colman Smith",
        "note": "Historic back design. We will draw an original back, but this shows how a restrained repeating motif reads at card scale.",
    },
    # --- Table, props, materials ---
    {
        "group": "scene",
        "file": "tarot_fan.jpg",
        "title": "Tarot fan and three-card spread",
        "url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/37/Tarot_cards_-_3_card_spread.jpg/1280px-Tarot_cards_-_3_card_spread.jpg",
        "page": "https://commons.wikimedia.org/wiki/File:Tarot_cards_-_3_card_spread.jpg",
        "license": "CC0",
        "author": "Nosferattus",
        "note": "Mechanics reference for the fan: a clean arc, even overlap, one card slid forward. The blue velvet is not our palette.",
    },
    {
        "group": "scene",
        "file": "tarot_candles.jpg",
        "title": "Three-card spread with candles",
        "url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/8/83/Tarot_cards_-_3_card_spread_with_candles.jpg/1280px-Tarot_cards_-_3_card_spread_with_candles.jpg",
        "page": "https://commons.wikimedia.org/wiki/File:Tarot_cards_-_3_card_spread_with_candles.jpg",
        "license": "CC0",
        "author": "Nosferattus",
        "note": "A real tabletop with candles; useful for scale relationships and warm/cool contrast. We will replace the deck and props with original art.",
    },
    {
        "group": "scene",
        "file": "incense_smoke.jpg",
        "title": "Incense smoke at Sri Dalada Maligawa",
        "url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/da/Smoke_of_incenses_Sri_Dalada_Maligawa.jpg/1280px-Smoke_of_incenses_Sri_Dalada_Maligawa.jpg",
        "page": "https://commons.wikimedia.org/wiki/File:Smoke_of_incenses_Sri_Dalada_Maligawa.jpg",
        "license": "CC0",
        "author": "Bergentroll",
        "note": "Smoke density and the way it catches a warm light. We will rebuild it as a soft particle / shader layer, not a photo.",
    },
    {
        "group": "scene",
        "file": "quartz_cluster.jpg",
        "title": "Quartz cluster — Minas Gerais",
        "url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/c/ce/Quartz_Br%C3%A9sil.jpg/1280px-Quartz_Br%C3%A9sil.jpg",
        "page": "https://commons.wikimedia.org/wiki/File:Quartz_Br%C3%A9sil.jpg",
        "license": "CC BY-SA 4.0",
        "author": "Didier Descouens",
        "note": "Raw quartz facets and the milky interior; reference for the small stone stack on the right.",
    },
    {
        "group": "scene",
        "file": "dried_protea.jpg",
        "title": "Dried protea",
        "url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/1/19/Protea_dried_for_decoration_purposes.webp/1280px-Protea_dried_for_decoration_purposes.webp",
        "page": "https://commons.wikimedia.org/wiki/File:Protea_dried_for_decoration_purposes.webp",
        "license": "CC BY-SA 4.0",
        "author": "Valeria Klewes",
        "note": "Papery, desaturated petals and a strong silhouette. Reference for the dried flower arrangement; final art will use a simpler, darker stem shape.",
    },
    {
        "group": "scene",
        "file": "black_glove.jpg",
        "title": "Black peccary driving glove",
        "url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/db/Peccary_Driving_Glove_Black.jpg/1280px-Peccary_Driving_Glove_Black.jpg",
        "page": "https://commons.wikimedia.org/wiki/File:Peccary_Driving_Glove_Black.jpg",
        "license": "Public domain",
        "author": "GoldTrader",
        "note": "Leather grain, seams and the way a glove breaks at the knuckles. Material reference only; the hand pose comes from the paintings.",
    },
    {
        "group": "scene",
        "file": "velvet.jpg",
        "title": "Dark blue stage velvet",
        "url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/0/02/Stage_Cubicle_Curtains_Dark_Blue_velvet.jpg/1280px-Stage_Cubicle_Curtains_Dark_Blue_velvet.jpg",
        "page": "https://commons.wikimedia.org/wiki/File:Stage_Cubicle_Curtains_Dark_Blue_velvet.jpg",
        "license": "CC BY-SA 4.0",
        "author": "Julesbishop",
        "note": "How velvet folds catch a low light. We will use a deeper oxblood / near-black cloth, not this blue.",
    },
    {
        "group": "scene",
        "file": "hands.jpg",
        "title": "Hands — Unsplash",
        "url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/c/cb/Hands_%28Unsplash%29.jpg/1280px-Hands_%28Unsplash%29.jpg",
        "page": "https://commons.wikimedia.org/wiki/File:Hands_(Unsplash).jpg",
        "license": "CC0",
        "author": "Daiga Ellaby",
        "note": "Anatomy and gesture reference for the hand; not a lighting reference.",
    },
]

CONTACT_GROUPS = [("paintings", "Light & composition"), ("cards", "Card material"), ("scene", "Table & props")]


def download(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as response:
        data = response.read()
    if len(data) < 2000:
        raise ValueError(f"suspiciously small file: {len(data)} bytes")
    dest.write_bytes(data)
    if dest.suffix.lower() == ".webp":
        with Image.open(dest) as im:
            im.convert("RGB").save(dest.with_suffix(".jpg"), quality=90)
        dest.unlink()
        dest = dest.with_suffix(".jpg")
    # Normalize huge images to a sensible moodboard size.
    with Image.open(dest) as im:
        im = ImageOps.exif_transpose(im)
        if max(im.size) > 1600:
            im.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
            im.save(dest, quality=90, optimize=True)


def fetch_all(force: bool = False) -> list[dict]:
    results = []
    for index, item in enumerate(ITEMS):
        group_dir = IMG_ROOT / item["group"]
        group_dir.mkdir(parents=True, exist_ok=True)
        dest = group_dir / item["file"]
        if dest.suffix.lower() == ".webp":
            dest = dest.with_suffix(".jpg")
        status = "cached"
        if force or not dest.exists():
            try:
                download(item["url"], dest)
                status = "downloaded"
            except Exception as exc:  # noqa: BLE001
                print(f"[{index:02d}] FAIL {item['file']}: {exc}")
                results.append({**item, "local": None, "status": "failed"})
                time.sleep(1.5)
                continue
        digest = hashlib.sha256(dest.read_bytes()).hexdigest()[:12]
        results.append(
            {
                **item,
                "local": str(dest.relative_to(ROOT)).replace("\\", "/"),
                "bytes": dest.stat().st_size,
                "sha256_12": digest,
                "status": status,
            }
        )
        print(f"[{index:02d}] {status:10s} {item['file']}")
        time.sleep(0.8)
    return results


def contact_sheet(manifest: list[dict]) -> None:
    by_group = {group: [m for m in manifest if m["group"] == group and m.get("local")] for group, _ in CONTACT_GROUPS}
    cols = 4
    cell_w, cell_h = 360, 300
    pad = 24
    header_h = 56
    total_rows = sum((len(rows) + cols - 1) // cols for rows in by_group.values())
    width = cols * cell_w + pad * 2
    height = header_h * len(CONTACT_GROUPS) + total_rows * cell_h + pad
    sheet = Image.new("RGB", (width, height), "#11100f")
    draw = ImageDraw.Draw(sheet)
    font_path = "C:/Windows/Fonts/msyh.ttc"
    try:
        title_font = ImageFont.truetype(font_path, 27)
        label_font = ImageFont.truetype(font_path, 17)
        small_font = ImageFont.truetype(font_path, 14)
    except OSError:
        title_font = label_font = small_font = ImageFont.load_default()

    y = pad
    for group, heading in CONTACT_GROUPS:
        draw.text((pad, y), heading, fill="#e8c98a", font=title_font)
        y += header_h
        for idx, item in enumerate(by_group[group]):
            col = idx % cols
            row = idx // cols
            x = pad + col * cell_w
            cy = y + row * cell_h
            thumb_box = (cell_w - 36, 210)
            try:
                with Image.open(ROOT / item["local"]) as im:
                    im = ImageOps.exif_transpose(im).convert("RGB")
                    im.thumbnail(thumb_box, Image.Resampling.LANCZOS)
                    px = x + (cell_w - im.width) // 2
                    py = cy + (210 - im.height) // 2
                    sheet.paste(im, (px, py))
            except Exception:
                draw.rectangle((x + 12, cy + 8, x + cell_w - 12, cy + 218), outline="#553", width=1)
            label = item["title"].split("—")[0].strip()
            draw.text((x + 12, cy + 220), label[:34], fill="#f0e7d8", font=label_font)
            draw.text((x + 12, cy + 244), item["license"][:30], fill="#9d8e79", font=small_font)
            draw.text((x + 12, cy + 264), item["group"], fill="#6f6354", font=small_font)
        y += ((len(by_group[group]) + cols - 1) // cols) * cell_h

    out = ROOT / "references" / "contact-sheet.jpg"
    sheet.save(out, quality=88, optimize=True)
    print(f"contact sheet -> {out}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="re-download everything")
    parser.add_argument("--contact-only", action="store_true")
    args = parser.parse_args()

    manifest_path = ROOT / "references" / "manifest.json"
    if args.contact_only:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    else:
        manifest = fetch_all(force=args.force)
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"manifest -> {manifest_path}")
    contact_sheet(manifest)


if __name__ == "__main__":
    main()