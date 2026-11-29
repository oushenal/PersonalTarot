#!/usr/bin/env python3
"""Search Wikimedia Commons for reference imagery and print a compact shortlist.

Usage:
    python scripts/commons_search.py "tarot reading" "candle still life"
"""
from __future__ import annotations

import json
import re
import sys
import urllib.parse
import urllib.request

API = "https://commons.wikimedia.org/w/api.php"
UA = "CandleTarotReferenceBoard/1.0 (local design research)"


def strip_html(value: str) -> str:
    return re.sub(r"<[^>]+>", "", value or "").replace("&amp;", "&").strip()


def search(term: str, limit: int = 12) -> list[dict]:
    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": term,
        "gsrnamespace": "6",
        "gsrlimit": str(limit),
        "prop": "imageinfo",
        "iiprop": "url|size|extmetadata",
        "iiurlwidth": "1200",
        "format": "json",
    }
    url = f"{API}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as response:
        data = json.load(response)

    rows = []
    for page in data.get("query", {}).get("pages", {}).values():
        info = (page.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata", {})
        rows.append(
            {
                "title": page.get("title", ""),
                "width": info.get("width"),
                "height": info.get("height"),
                "license": strip_html(
                    meta.get("LicenseShortName", {}).get("value", "")
                ),
                "artist": strip_html(meta.get("Artist", {}).get("value", "")),
                "description": strip_html(
                    meta.get("ImageDescription", {}).get("value", "")
                )[:180],
                "thumb": info.get("thumburl", ""),
                "page": info.get("descriptionurl", ""),
            }
        )
    return rows


def main() -> None:
    terms = sys.argv[1:] or ["tarot reading", "candle still life"]
    for term in terms:
        print(f"\n### {term}")
        try:
            rows = search(term)
        except Exception as exc:  # noqa: BLE001
            print(f"ERROR: {exc}")
            continue
        for row in rows:
            print(
                f"- {row['title']} | {row['width']}x{row['height']} | "
                f"{row['license']} | {row['artist'][:50]}"
            )
            if row["description"]:
                print(f"  {row['description']}")
            print(f"  {row['thumb']}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()