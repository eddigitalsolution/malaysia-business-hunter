import hashlib
import json
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from io import BytesIO
from pathlib import Path
from PIL import Image

REPO = Path(r"C:\Users\User\.gemini\antigravity\scratch\malaysia-business-hunter")
USED_IMG_FILE = REPO / "used-image-ids.json"

REQUIRED_HTML = ["img { display:block", "faq-item", "press-strip", "lbModal", "maps.google.com", "waze.com", "og:image"]
FORBIDDEN_HTML = ["Sample Website Prototype", "Verified Details Only", "Lorem ipsum", "Demo Site", "Open Now (MYT)", "Closed Now"]

NICHE_QUERIES = {
    "salt-bake": ["artisan bakery croissant", "fresh bread loaf", "bagel bakery", "bakery counter interior"],
    "confit-pj": ["french bistro cafe", "sourdough toast butter", "latte art coffee cup", "cozy cafe interior"],
    "coal-coffee-drinkery": ["dark moody coffee bar", "espresso cocktail mocktail", "fried chicken sandwich", "pastry choux cafe"],
    "nui-kopi": ["vietnamese iced coffee", "vintage coffee shop", "cozy reading cafe books", "butter cake coffee"],
    "meers-studio": ["portrait photography studio", "studio lighting camera", "friends photoshoot fun", "minimalist photo booth"],
    "tuft-oclock": ["colorful yarn craft", "rug tufting textile workshop", "handmade colorful rug", "creative craft studio"],
    "flower-plus-penang": ["fresh flower bouquet", "florist shop flowers", "floral arrangement roses", "flower workshop wrapping"],
    "fatimah-grand-hall": ["luxury wedding banquet hall", "wedding stage floral decor", "wedding reception tables", "chandeliers ballroom"],
    "bukit-dinding-event-hall": ["wedding reception hall", "malay wedding pelamin", "banquet dining table floral", "event venue interior"],
    "teratak-sentosa-kl": ["garden wedding villa", "intimate outdoor wedding", "tropical boutique villa", "wedding table garden"],
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json",
}

def infer_queries(slug, html):
    if slug in NICHE_QUERIES:
        return NICHE_QUERIES[slug]
    txt = (slug + " " + html[:1500]).lower()
    if any(k in txt for k in ["wedding", "hall", "banquet", "event", "nikah", "palace", "rooftop"]):
        return ["wedding banquet hall", "wedding floral decor", "event venue interior", "wedding reception tables"]
    if any(k in txt for k in ["tuft", "pottery", "ceramic", "art", "craft"]):
        return ["ceramic pottery studio", "handmade craft workshop", "colorful yarn art", "creative studio interior"]
    if any(k in txt for k in ["florist", "flower", "floral"]):
        return ["fresh flower bouquet", "florist boutique shop", "floral arrangement", "botanical flowers"]
    if any(k in txt for k in ["photo", "shoot", "selfie", "portrait"]):
        return ["portrait photography studio", "minimalist photo studio", "camera lighting studio", "friends portrait"]
    if any(k in txt for k in ["barber", "groom", "salon"]):
        return ["modern barbershop interior", "classic barber grooming", "haircut barbershop", "vintage barber chair"]
    return ["specialty coffee cafe", "artisan bakery pastry", "cozy cafe interior", "latte art coffee"]

def search_unsplash(query, page=1):
    q = urllib.parse.quote(query)
    url = f"https://unsplash.com/napi/search/photos?query={q}&per_page=30&page={page}"
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("results", [])

def compress_bytes(raw, max_width):
    img = Image.open(BytesIO(raw))
    if img.mode != "RGB":
        img = img.convert("RGB")
    w, h = img.size
    if w < 600:
        return None, f"Too narrow: {w}px"
    if w > max_width:
        new_h = int(h * (max_width / w))
        img = img.resize((max_width, new_h), Image.Resampling.LANCZOS)
    quality = 75
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=quality, optimize=True, progressive=True)
    while buf.tell() > 175 * 1024 and quality > 56:
        quality -= 4
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=quality, optimize=True, progressive=True)
    data = buf.getvalue()
    if len(data) < 15 * 1024:
        return None, f"Too small: {len(data)} bytes"
    return data, f"{img.size[0]}x{img.size[1]}, {len(data)//1024}KB, q={quality}"

def main():
    with open(USED_IMG_FILE, "r", encoding="utf-8") as f:
        used_data = json.load(f)

    used_ids = set(used_data.get("used_unsplash_ids", [])) | set(used_data.get("used_openverse_ids", []))
    used_md5s = set(used_data.get("used_md5_hashes", []))
    new_ids = []

    date_dirs = sorted([d for d in REPO.iterdir() if d.is_dir() and re.match(r"^\d{4}-\d{2}-\d{2}$", d.name)])
    print(f"Checking {len(date_dirs)} cron date folders: {[d.name for d in date_dirs]}\n")

    seen_md5_locations = {}
    html_warnings = []
    downloaded_total = 0
    recompressed_total = 0

    for ddir in date_dirs:
        sw = ddir / "sample-websites"
        if not sw.exists():
            print(f"[WARN] Missing sample-websites/ in {ddir.name}")
            continue
        site_dirs = sorted([s for s in sw.iterdir() if s.is_dir()])
        print(f"=== {ddir.name} ({len(site_dirs)} sites) ===")
        for sdir in site_dirs:
            html_path = sdir / "index.html"
            if not html_path.exists():
                html_warnings.append(f"[{ddir.name}/{sdir.name}] Missing index.html")
                continue
            html = html_path.read_text(encoding="utf-8", errors="ignore")

            # 1. Check HTML rules
            miss_req = [r for r in REQUIRED_HTML if r not in html]
            if miss_req:
                html_warnings.append(f"[{ddir.name}/{sdir.name}] Missing HTML tokens: {miss_req}")
            found_forb = [f for f in FORBIDDEN_HTML if f.lower() in html.lower()]
            if found_forb:
                html_warnings.append(f"[{ddir.name}/{sdir.name}] Forbidden text: {found_forb}")

            # 2. Check referenced local images & ensure at least hero + gallery-1..gallery-5 exist
            ref_imgs = sorted(set(re.findall(r'src=["\']\./([^"\']+\.jpg)["\']', html, re.I)))
            needed_imgs = sorted(set(ref_imgs) | {"hero.jpg", "gallery-1.jpg", "gallery-2.jpg", "gallery-3.jpg", "gallery-4.jpg", "gallery-5.jpg"})

            missing_or_bad = []
            for fname in needed_imgs:
                fp = sdir / fname
                if not fp.exists():
                    missing_or_bad.append(fname)
                    continue
                raw = fp.read_bytes()
                sz = len(raw)
                try:
                    with Image.open(BytesIO(raw)) as im:
                        w = im.size[0]
                except Exception:
                    missing_or_bad.append(fname)
                    continue
                if sz > 220 * 1024 and w >= 600:
                    max_w = 1280 if fname == "hero.jpg" else 960
                    new_bytes, info = compress_bytes(raw, max_w)
                    if new_bytes:
                        fp.write_bytes(new_bytes)
                        raw = new_bytes
                        recompressed_total += 1
                        print(f"  [RECOMPRESS] {ddir.name}/{sdir.name}/{fname}: {info}")
                md5 = hashlib.md5(raw).hexdigest()
                if md5 in seen_md5_locations:
                    print(f"  [DUP-REPLACE] {ddir.name}/{sdir.name}/{fname} duplicates {seen_md5_locations[md5]}")
                    missing_or_bad.append(fname)
                else:
                    seen_md5_locations[md5] = f"{ddir.name}/{sdir.name}/{fname}"
                    used_md5s.add(md5)

            if missing_or_bad:
                queries = infer_queries(sdir.name, html)
                candidates = []
                seen_local = set()
                for q in queries:
                    for page in (1, 2):
                        try:
                            for item in search_unsplash(q, page=page):
                                pid = item.get("id")
                                if not pid or pid in used_ids or pid in seen_local:
                                    continue
                                urls = item.get("urls", {})
                                u = urls.get("regular") or urls.get("full") or urls.get("raw")
                                if u:
                                    candidates.append((pid, u))
                                    seen_local.add(pid)
                        except Exception as e:
                            print(f"  [SEARCH ERR] {sdir.name}/{q}: {e}")
                        if len(candidates) >= len(missing_or_bad) * 4:
                            break
                    if len(candidates) >= len(missing_or_bad) * 4:
                        break

                idx = 0
                for fname in missing_or_bad:
                    max_w = 1280 if fname == "hero.jpg" else 960
                    saved = False
                    while idx < len(candidates):
                        pid, img_url = candidates[idx]
                        idx += 1
                        if pid in used_ids:
                            continue
                        try:
                            req = urllib.request.Request(img_url, headers={"User-Agent": HEADERS["User-Agent"]})
                            with urllib.request.urlopen(req, timeout=25) as resp:
                                raw = resp.read()
                            data, info = compress_bytes(raw, max_w)
                            if not data:
                                continue
                            md5 = hashlib.md5(data).hexdigest()
                            if md5 in used_md5s or md5 in seen_md5_locations:
                                continue
                            (sdir / fname).write_bytes(data)
                            used_ids.add(pid)
                            used_md5s.add(md5)
                            seen_md5_locations[md5] = f"{ddir.name}/{sdir.name}/{fname}"
                            new_ids.append(pid)
                            downloaded_total += 1
                            saved = True
                            print(f"  [SAVED] {ddir.name}/{sdir.name}/{fname} <- {pid} ({info})")
                            break
                        except Exception as e:
                            print(f"  [DL ERR] {sdir.name}/{fname} ({pid}): {e}")
                    if not saved:
                        print(f"  [FAIL] Could not download replacement for {ddir.name}/{sdir.name}/{fname}")

    if new_ids or recompressed_total:
        used_data.setdefault("used_unsplash_ids", []).extend(new_ids)
        used_data["used_md5_hashes"] = sorted(used_md5s)
        used_data["total_unique_images"] = len(used_md5s)
        with open(USED_IMG_FILE, "w", encoding="utf-8") as f:
            json.dump(used_data, f, indent=2)

    print("\n================ SUMMARY ================")
    print(f"Downloaded new unique images : {downloaded_total}")
    print(f"Recompressed oversized images: {recompressed_total}")
    print(f"Unique MD5 images verified   : {len(seen_md5_locations)}")
    print(f"HTML/structure warnings      : {len(html_warnings)}")
    for w in html_warnings:
        print(" -", w)

    if "--publish" in sys.argv:
        print("\nPublishing to GitHub Pages...")
        subprocess.run([sys.executable, str(REPO / "publish_to_github.py"), "2026-12-28"], check=False)

if __name__ == "__main__":
    main()
