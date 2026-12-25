"""Fetch 60 unique niche-matched Unsplash photos, compress with Pillow, update used-image-ids.json, and verify all 10 Batch 7 sites."""
import hashlib
import io
import json
import pathlib
import urllib.parse
import urllib.request
from PIL import Image

ROOT = pathlib.Path(r"C:\Users\User\.gemini\antigravity\scratch\malaysia-business-hunter")
BATCH = ROOT / "2026-12-25"
SITES_DIR = BATCH / "sample-websites"
USED_IMG_PATH = ROOT / "used-image-ids.json"

SITES = {
    "talker-coffee-chocolate": ["coffee roaster pour over", "iced coffee latte cafe", "chocolate cake dessert"],
    "heyday-cafe": ["brunch cafe rice bowl", "bagel sandwich coffee", "cozy cafe interior"],
    "brewside-cafe": ["espresso bar night cafe", "iced latte coffee glass", "dark coffee shop"],
    "le-butterie": ["french croissant bakery", "matcha cake dessert", "artisan bakery pastry"],
    "the-fame-studio": ["portrait photography studio", "studio lighting camera", "friends portrait studio"],
    "tuft-second-studio": ["yarn rug tufting craft", "colorful yarn studio", "handmade textile craft"],
    "kelly-florist": ["flower bouquet florist", "rose floral arrangement", "flower shop studio"],
    "meloraa-event-space": ["modern wedding banquet hall", "wedding reception table", "event venue stage"],
    "alamy-event-hall": ["luxury wedding hall decor", "floral wedding arch", "banquet dinner candles"],
    "urban-park-hall": ["architectural event hall", "grand wedding reception", "modern hall dining"],
}

HEADERS = {"User-Agent": "Mozilla/5.0"}


def search_unsplash(query: str, page: int = 1) -> list[dict]:
    url = f"https://unsplash.com/napi/search/photos?query={urllib.parse.quote(query)}&per_page=30&page={page}"
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("results", [])


def download_and_compress(url: str, dest: pathlib.Path, max_w: int) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = resp.read()
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    if img.width > max_w:
        new_h = int(img.height * (max_w / img.width))
        img = img.resize((max_w, new_h), Image.Resampling.LANCZOS)
    img.save(dest, "JPEG", quality=75, optimize=True, progressive=True)
    return hashlib.md5(dest.read_bytes()).hexdigest()


def main() -> None:
    used_data = json.loads(USED_IMG_PATH.read_text(encoding="utf-8"))
    used_ids = set(used_data.get("used_unsplash_ids", []) + used_data.get("used_openverse_ids", []))
    used_hashes = set(used_data.get("used_md5_hashes", []))
    new_ids = []

    for slug, queries in SITES.items():
        folder = SITES_DIR / slug
        candidates = []
        for q in queries:
            for page in (1, 2):
                try:
                    candidates.extend(search_unsplash(q, page))
                except Exception as exc:
                    print(f"Search warn ({slug}, {q}): {exc}")
                if len(candidates) >= 24:
                    break
        targets = [("hero.jpg", 1280)] + [(f"gallery-{i}.jpg", 960) for i in range(1, 6)]
        idx = 0
        for fname, max_w in targets:
            dest = folder / fname
            if dest.exists() and 15_000 <= dest.stat().st_size <= 220_000:
                continue
            saved = False
            while idx < len(candidates) and not saved:
                item = candidates[idx]
                idx += 1
                pid = item.get("id")
                raw_url = item.get("urls", {}).get("regular") or item.get("urls", {}).get("full")
                if not pid or not raw_url or pid in used_ids:
                    continue
                try:
                    md5 = download_and_compress(raw_url, dest, max_w)
                    size = dest.stat().st_size
                    if md5 in used_hashes or not (15_000 <= size <= 220_000):
                        dest.unlink(missing_ok=True)
                        continue
                    used_ids.add(pid)
                    used_hashes.add(md5)
                    new_ids.append(pid)
                    saved = True
                    print(f"Saved {slug}/{fname} ({size // 1024} KB)")
                except Exception as exc:
                    print(f"Download skip ({pid}): {exc}")
            if not saved:
                raise RuntimeError(f"Could not find unique image for {slug}/{fname}")

    used_data.setdefault("used_unsplash_ids", []).extend(new_ids)
    used_data["used_md5_hashes"] = sorted(used_hashes)
    used_data["total_unique_images"] = len(used_hashes)
    USED_IMG_PATH.write_text(json.dumps(used_data, indent=2), encoding="utf-8")

    # Mandatory self-check
    req_tokens = ["./hero.jpg", "./gallery-1.jpg", "./gallery-5.jpg", "img { display:block", "faq-item", "press-strip", "lbModal", "maps.google.com", "waze.com", "og:image"]
    bad_tokens = ["Sample Website Prototype", "Verified Details Only", "Lorem ipsum", "Open Now (MYT)"]
    all_hashes = set()
    for slug in SITES:
        folder = SITES_DIR / slug
        html = (folder / "index.html").read_text(encoding="utf-8")
        for tok in req_tokens:
            assert tok in html, f"Missing {tok} in {slug}"
        for bad in bad_tokens:
            assert bad not in html, f"Forbidden {bad} in {slug}"
        for fname in ["hero.jpg"] + [f"gallery-{i}.jpg" for i in range(1, 6)]:
            p = folder / fname
            assert p.exists(), f"Missing {p}"
            sz = p.stat().st_size
            assert 15_000 <= sz <= 220_000, f"Size out of range {p}: {sz}"
            h = hashlib.md5(p.read_bytes()).hexdigest()
            assert h not in all_hashes, f"Duplicate MD5 hash in {p}"
            all_hashes.add(h)
    print(f"ALL CHECKS PASSED: {len(SITES)} sites, {len(all_hashes)} unique images verified.")


if __name__ == "__main__":
    main()
