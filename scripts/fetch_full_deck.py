"""Download the public-domain 1909 RWS deck from Wikimedia Commons.

Builds the 78 canonical titles, asks for 600px thumbnails in batches of 50,
and writes web-sized WebP files plus a provenance manifest.
"""
from __future__ import annotations

import io
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "src" / "assets" / "cards"
OUT.mkdir(parents=True, exist_ok=True)
API = "https://commons.wikimedia.org/w/api.php"
UA = "JiiTarot/0.1 (local build; public-domain deck fetch)"

MAJORS = [
    "The Fool", "The Magician", "The High Priestess", "The Empress", "The Emperor",
    "The Hierophant", "The Lovers", "The Chariot", "Strength", "The Hermit",
    "Wheel of Fortune", "Justice", "The Hanged Man", "Death", "Temperance",
    "The Devil", "The Tower", "The Star", "The Moon", "The Sun", "Judgement",
    "The World",
]
SUITS = ["Cups", "Pentacles", "Swords", "Wands"]
RANKS = {1: "Ace", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six",
         7: "Seven", 8: "Eight", 9: "Nine", 10: "Ten", 11: "Page",
         12: "Knight", 13: "Queen", 14: "King"}


def wanted():
    out = []
    for i, name in enumerate(MAJORS):
        out.append((f"major-{i:02d}", f"File:RWS Tarot 1910 - {i:02d} {name}.png"))
    for suit in SUITS:
        low = suit.lower()
        for n in range(1, 15):
            suffix = f" ({RANKS[n]})" if n in (1, 11, 12, 13, 14) else ""
            out.append((f"{low}-{n:02d}", f"File:RWS Tarot 1910 - {suit} {n:02d}{suffix}.png"))
    return out


def api_batch(batch):
    q = {
        "action": "query", "format": "json",
        "titles": "|".join(t for _, t in batch),
        "prop": "imageinfo", "iiprop": "url|size", "iiurlwidth": "600",
    }
    url = API + "?" + urllib.parse.urlencode(q)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    last = None
    for attempt in range(5):
        try:
            data = json.load(urllib.request.urlopen(req, timeout=60))
            return data["query"]["pages"]
        except Exception as exc:
            last = exc
            time.sleep(5 + attempt * 5)
    raise last


def download(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    last = None
    for attempt in range(5):
        try:
            return urllib.request.urlopen(req, timeout=90).read()
        except Exception as exc:
            last = exc
            time.sleep(6 + attempt * 6)
    raise last


def main():
    items = wanted()
    existing = {p.stem for p in OUT.glob("*.webp")}
    manifest = []
    for start in range(0, len(items), 40):
        batch = items[start:start + 40]
        pages = api_batch(batch)
        by_title = {p["title"]: p for p in pages.values()}
        for cid, title in batch:
            page = by_title.get(title)
            if not page or "imageinfo" not in page:
                print("MISSING", cid, title)
                continue
            info = page["imageinfo"][0]
            url = (info.get("thumburl") or info["url"]).split("?")[0]
            target = OUT / f"{cid}.webp"
            if cid not in existing or target.stat().st_size < 10_000:
                try:
                    raw = download(url)
                    im = Image.open(io.BytesIO(raw)).convert("RGB")
                    w = 600
                    im = im.resize((w, round(im.height * w / im.width)), Image.Resampling.LANCZOS)
                    im.save(target, "WEBP", quality=86, method=6)
                    print("wrote", cid, im.size)
                    time.sleep(1.2)
                except Exception as exc:
                    print("FAIL", cid, exc)
                    continue
            manifest.append({
                "id": cid,
                "title": title,
                "source": url,
                "license": "Public domain (1909 Rider-Waite-Smith; Pamela Colman Smith, died 1951)",
            })
            time.sleep(0.15)
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("downloaded:", len(manifest), "/", len(items))


if __name__ == "__main__":
    main()