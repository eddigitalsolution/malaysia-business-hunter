import hashlib
import io
import json
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from PIL import Image

BASE = Path(r"C:\Users\User\.gemini\antigravity\scratch\malaysia-business-hunter")
DAY_DIR = BASE / "2026-12-27"
SITES_DIR = DAY_DIR / "sample-websites"
USED_IMAGES_PATH = BASE / "used-image-ids.json"

NICHES = {
    "fade-by-sb": ["dark specialty coffee bar espresso", "iced latte cafe cake", "japanese cafe wooden interior", "artisan bakery loaf cake"],
    "douhao-cafe": ["minimalist bright coffee shop", "danish pastry croissant cafe", "iced matcha latte aesthetic", "dog friendly cafe table"],
    "monkey-coffee-cup": ["wood fired pizza melted cheese", "iced cream latte coffee", "creamy pasta restaurant plate", "modern lively cafe interior"],
    "yd-coffee-lab": ["pour over coffee brewing glassware", "minimalist zen tea house", "iced espresso dirty coffee", "asian specialty cafe interior"],
    "toui-studio": ["colorful yarn textile craft", "rug tufting workshop art", "acrylic painting studio canvas", "handmade woven rug"],
    "dodome-tufting": ["tufting yarn wall colorful", "diy craft workshop studio", "handmade patterned rug", "art studio colorful wall"],
    "ruang-puteh-studio": ["minimalist photography studio lighting", "portrait photography softbox", "monochrome fashion shoot studio", "camera tripod studio backdrop"],
    "matahari-event-space": ["intimate indoor wedding floral arch", "warm banquet dinner table candles", "modern boutique event hall", "wedding ceremony floral aisle"],
    "demi-chinta-event-hall": ["grand wedding banquet ballroom", "luxury wedding stage floral decor", "wedding reception round tables", "chandelier wedding venue hall"],
    "aruaru-rooftop-kl": ["rooftop terrace night string lights", "city skyline sunset rooftop dining", "alfresco dinner pasta matcha", "night rooftop lounge gathering"],
}

FILES = ["hero.jpg", "gallery-1.jpg", "gallery-2.jpg", "gallery-3.jpg", "gallery-4.jpg", "gallery-5.jpg"]


def fetch_unsplash_candidates(query, page=1):
    q = urllib.parse.quote(query)
    url = f"https://unsplash.com/napi/search/photos?query={q}&per_page=30&page={page}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("results", [])


def download_and_compress(url, out_path, max_w):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = resp.read()
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    w, h = img.size
    if w > max_w:
        nh = int(h * (max_w / w))
        img = img.resize((max_w, nh), Image.Resampling.LANCZOS)
    img.save(out_path, "JPEG", quality=75, optimize=True, progressive=True)
    data = out_path.read_bytes()
    return hashlib.md5(data).hexdigest(), len(data), img.size[0]


def main():
    used_data = json.loads(USED_IMAGES_PATH.read_text(encoding="utf-8"))
    seen_ids = set(used_data.get("used_openverse_ids", []))
    seen_hashes = set(used_data.get("used_md5_hashes", []))

    for slug, queries in NICHES.items():
        site_dir = SITES_DIR / slug
        site_dir.mkdir(parents=True, exist_ok=True)
        pool = []
        for q in queries:
            try:
                pool.extend(fetch_unsplash_candidates(q, page=1))
            except Exception as exc:
                print(f"Warning fetching '{q}': {exc}")

        idx = 0
        for fname in FILES:
            out_path = site_dir / fname
            if out_path.exists() and out_path.stat().st_size >= 15000:
                continue
            saved = False
            while idx < len(pool):
                item = pool[idx]
                idx += 1
                pid = str(item.get("id", ""))
                if not pid or pid in seen_ids:
                    continue
                img_url = item.get("urls", {}).get("regular") or item.get("urls", {}).get("full")
                if not img_url:
                    continue
                try:
                    max_w = 1280 if fname == "hero.jpg" else 960
                    md5, size_b, width_px = download_and_compress(img_url, out_path, max_w)
                    if md5 in seen_hashes or size_b < 15000 or width_px < 600:
                        out_path.unlink(missing_ok=True)
                        continue
                    seen_ids.add(pid)
                    seen_hashes.add(md5)
                    used_data["used_openverse_ids"].append(pid)
                    used_data["used_md5_hashes"].append(md5)
                    used_data["total_unique_images"] = len(seen_hashes)
                    print(f"[{slug}] {fname}: {size_b//1024}KB ({width_px}px) id={pid}")
                    saved = True
                    break
                except Exception as exc:
                    print(f"Skip {pid}: {exc}")
            if not saved:
                raise RuntimeError(f"Could not find unique image for {slug}/{fname}")

    USED_IMAGES_PATH.write_text(json.dumps(used_data, indent=2), encoding="utf-8")

    # Mandatory self-check
    required_tokens = ["./hero.jpg", "./gallery-1.jpg", "./gallery-5.jpg", "img { display:block", "faq-item", "press-strip", "lbModal", "maps.google.com", "waze.com", "og:image"]
    banned_tokens = ["Sample Website Prototype", "Verified Details Only", "Lorem ipsum", "Open Now (MYT)"]
    all_md5s = set()
    for slug in NICHES:
        site_dir = SITES_DIR / slug
        for fname in FILES:
            p = site_dir / fname
            assert p.exists(), f"Missing {p}"
            sz = p.stat().st_size
            assert 15000 <= sz <= 220000, f"Bad size {p}: {sz}"
            h = hashlib.md5(p.read_bytes()).hexdigest()
            assert h not in all_md5s, f"Duplicate MD5 {h} at {p}"
            all_md5s.add(h)
        html = (site_dir / "index.html").read_text(encoding="utf-8")
        for tok in required_tokens:
            assert tok in html, f"Missing '{tok}' in {slug}/index.html"
        for btok in banned_tokens:
            assert btok not in html, f"Found banned '{btok}' in {slug}/index.html"

    print("SELF-CHECK PASSED: All 10 sites, 60 unique compressed photos, and HTML checks verified.")
    rc = subprocess.run([sys.executable, str(BASE / "publish_to_github.py"), "2026-12-27"], cwd=str(BASE)).returncode
    sys.exit(rc)


if __name__ == "__main__":
    main()
