"""
Florida Man Headlines API Builder
----------------------------------
Splits your headlines.json into per-day static files
for hosting as a free API on GitHub Pages.

Usage:
  1. Put this script in the same folder as your headlines.json
  2. Run: python3 build_api.py
  3. Push the generated /api folder to GitHub Pages

Output structure:
  /api/headlines.json         ← full dataset
  /api/04/23.json             ← April 23rd only
  /api/04/index.json          ← all of April
  /api/index.json             ← index of all available dates
"""

import json
import os
from collections import defaultdict

# ── Config ──────────────────────────────────────────
INPUT_FILE  = "headlines.json"   # your raw scraped data
OUTPUT_DIR  = "api"              # folder that gets pushed to GitHub Pages
INCLUDE_IMAGES = False           # publish `image` field in the API outputs
# ────────────────────────────────────────────────────

def load_headlines():
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    # handle both {"headlines": [...]} and bare [...]
    if isinstance(data, list):
        return data
    for key in ("headlines", "items", "articles", "data", "results"):
        if key in data:
            return data[key]
    raise ValueError("Can't find headline array in JSON. Check your file structure.")

def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))

def clean(headline):
    """Ensure each headline has consistent fields."""
    out = {
        "title":    headline.get("title", ""),
        "url":      headline.get("url", ""),
        "source":   headline.get("source", ""),
        "date":     headline.get("date", ""),
        "keywords": headline.get("keywords", []),
    }
    if INCLUDE_IMAGES:
        out["image"] = headline.get("image", "")
    return out

def build():
    print(f"Loading {INPUT_FILE}...")
    headlines = load_headlines()
    print(f"  {len(headlines)} headlines loaded.")

    by_month_day = defaultdict(list)   # {"04/23": [...]}
    by_month     = defaultdict(list)   # {"04": [...]}
    skipped      = 0

    for h in headlines:
        date = h.get("date", "")
        if not date or len(date) < 10:
            skipped += 1
            continue
        try:
            # expects "YYYY-MM-DD"
            _, mm, dd = date[:10].split("-")
        except ValueError:
            skipped += 1
            continue

        entry = clean(h)
        by_month_day[f"{mm}/{dd}"].append(entry)
        by_month[mm].append(entry)

    if skipped:
        print(f"  Skipped {skipped} entries with missing/bad dates.")

    # ── Write per-day files ──
    print("Writing per-day files...")
    date_index = []
    for key, items in sorted(by_month_day.items()):
        mm, dd = key.split("/")
        path = os.path.join(OUTPUT_DIR, mm, f"{dd}.json")
        write_json(path, items)
        date_index.append({"month": mm, "day": dd, "count": len(items)})

    # ── Write per-month index files ──
    print("Writing per-month index files...")
    for mm, items in sorted(by_month.items()):
        path = os.path.join(OUTPUT_DIR, mm, "index.json")
        write_json(path, items)

    # ── Write full dataset ──
    print("Writing full dataset...")
    all_headlines = [clean(h) for h in headlines if h.get("date")]
    write_json(os.path.join(OUTPUT_DIR, "headlines.json"), all_headlines)

    # ── Write date index ──
    print("Writing date index...")
    write_json(os.path.join(OUTPUT_DIR, "index.json"), {
        "total": len(all_headlines),
        "dates": date_index,
        "endpoints": {
            "all":        "/api/headlines.json",
            "by_date":    "/api/{MM}/{DD}.json",
            "by_month":   "/api/{MM}/index.json",
            "date_index": "/api/index.json"
        }
    })

    print(f"\nDone! API written to /{OUTPUT_DIR}/")
    print(f"  {len(by_month_day)} unique dates covered")
    print(f"  {len(all_headlines)} total headlines")
    print(f"\nNext steps:")
    print(f"  1. Push the /{OUTPUT_DIR} folder to your GitHub repo")
    print(f"  2. Enable GitHub Pages in repo Settings → Pages")
    print(f"  3. Your API will be live at:")
    print(f"     https://yourusername.github.io/yourrepo/api/04/23.json")

if __name__ == "__main__":
    build()
