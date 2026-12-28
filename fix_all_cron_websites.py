import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.error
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
    # 2026-12-27
    "fade-by-sb": ["espresso coffee bar", "iced coffee latte", "japanese cafe wooden interior", "banana loaf cake bakery"],
    "douhao-cafe": ["minimalist coffee shop interior", "croissant danish pastry", "matcha latte cafe", "cinnamon roll bakery"],
    "monkey-coffee-cup": ["wood fired pizza cheese", "iced latte cream coffee", "pasta restaurant dish", "modern cafe dining"],
    "yd-coffee-lab": ["pour over coffee brewing", "minimalist tea house", "iced espresso glass", "specialty coffee shop"],
    "toui-studio": ["colorful yarn wool", "textile weaving workshop", "acrylic painting canvas", "handmade colorful rug"],
    "dodome-tufting": ["colorful yarn skeins", "diy craft studio", "woven textile rug", "art craft workshop"],
    "ruang-puteh-studio": ["photography studio lighting", "portrait studio softbox", "black and white studio portrait", "camera studio backdrop"],
    "matahari-event-space": ["wedding floral arch", "banquet dinner table candles", "event hall interior", "wedding ceremony aisle"],
    "demi-chinta-event-hall": ["wedding banquet hall", "wedding stage floral decor", "wedding reception tables", "ballroom chandelier"],
    "aruaru-rooftop-kl": ["rooftop terrace night lights", "city skyline sunset dining", "outdoor rooftop cafe", "night lounge patio"],
    # 2026-12-28
    "salt-bake": ["artisan bakery bread", "fresh croissant bakery", "fresh bagels bakery", "bakery pastry counter"],
    "confit-pj": ["french bistro cafe", "sourdough bread butter", "latte art coffee cup", "cozy cafe wooden table"],
    "coal-coffee-drinkery": ["dark espresso coffee bar", "iced coffee cocktail glass", "fried chicken sandwich", "cream puff choux pastry"],
    "nui-kopi": ["vietnamese iced coffee", "vintage coffee shop", "cozy cafe bookshelf", "pound butter cake coffee"],
    "meers-studio": ["portrait photography studio", "studio camera flash lighting", "friends portrait studio", "photo booth portrait"],
    "tuft-oclock": ["yarn craft colorful", "rug weaving craft", "handmade wool rug", "creative art workshop"],
    "flower-plus-penang": ["fresh rose bouquet", "florist flower shop", "floral arrangement bouquet", "flower wrapping studio"],
    "fatimah-grand-hall": ["luxury wedding ballroom", "wedding floral stage", "banquet reception tables", "chandelier event hall"],
    "bukit-dinding-event-hall": ["wedding reception hall", "wedding dais floral", "banquet table centerpiece", "modern event hall"],
    "teratak-sentosa-kl": ["garden wedding outdoor", "intimate garden reception", "tropical villa garden", "outdoor wedding table"],
}

HEADERS = {
    "User-Agent": "MalaysiaBusinessHunter/1.0 (https://github.com/eddigitalsolution/malaysia-business-hunter; educational-portfolio)",
    "Accept": "application/json",
}

def search_openverse(query, page=1, retries=3):
    q = urllib.parse.quote(query)
    url = f"https://api.openverse.org/v1/images/?q={q}&page_size=20&page={page}&extension=jpg&mature=false"
    for attempt in range(retries):
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            out = []
            for item in data.get("results", []):
                pid = item.get("id")
                u = item.get("url")
                w = item.get("width") or 0
                if pid and u and (w == 0 or w >= 600):
                    out.append((f"ov_{pid}", u))
            return out
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < retries - 1:
                wait_s = int(e.headers.get("Retry-After", "65") or "65")
                wait_s = max(15, min(wait_s + 2, 90))
                print(f"  [Openverse 429] Rate limited on '{query}' — waiting {wait_s}s before retry {attempt+2}/{retries}...")
                time.sleep(wait_s)
                continue
            raise
    return []

def search_wikimedia(query):
    q = urllib.parse.quote(f"{query} filetype:bitmap")
    url = (
        "https://commons.wikimedia.org/w/api.php?action=query&generator=search"
        f"&gsrnamespace=6&gsrsearch={q}&gsrlimit=25&prop=imageinfo"
        "&iiprop=url|size|mime&iiurlwidth=1280&format=json"
    )
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    pages = data.get("query", {}).get("pages", {})
    out = []
    for pageid, p in pages.items():
        infos = p.get("imageinfo", [])
        if not infos:
            continue
        info = infos[0]
        if info.get("mime") not in ("image/jpeg", "image/png"):
            continue
        if (info.get("width") or 0) < 600:
            continue
        u = info.get("thumburl") or info.get("url")
        if u:
            out.append((f"wm_{pageid}", u))
    return out

def compress_bytes(raw, max_w, max_h):
    img = Image.open(BytesIO(raw))
    if img.mode != "RGB":
        img = img.convert("RGB")
    w, h = img.size
    if w < 600:
        return None, f"Too narrow: {w}px"
    if w > max_w or h > max_h:
        img.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
    if img.size[0] < 600:
        # Preserve minimum 600px width for tall images by center-cropping height
        ratio = 600 / img.size[0]
        img = img.resize((600, int(img.size[1] * ratio)), Image.Resampling.LANCZOS)
        if img.size[1] > max_h:
            top = (img.size[1] - max_h) // 2
            img = img.crop((0, top, img.size[0], top + max_h))
    quality = 75
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=quality, optimize=True, progressive=True)
    while buf.tell() > 175 * 1024 and quality > 52:
        quality -= 4
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=quality, optimize=True, progressive=True)
    data = buf.getvalue()
    if len(data) < 15 * 1024:
        return None, f"Too small: {len(data)} bytes"
    return data, f"{img.size[0]}x{img.size[1]}, {len(data)//1024}KB, q={quality}"

def fetch_candidates_for_site(slug, queries, used_ids):
    candidates = []
    seen_local = set()
    for q in queries:
        try:
            for pid, u in search_openverse(q, page=1):
                if pid not in used_ids and pid not in seen_local:
                    candidates.append((pid, u))
                    seen_local.add(pid)
            time.sleep(7.0)
        except Exception as e:
            print(f"  [Openverse err] {slug}/{q}: {e}")
            time.sleep(10.0)
        if len(candidates) >= 14:
            break
    return candidates

def main():
    with open(USED_IMG_FILE, "r", encoding="utf-8") as f:
        used_data = json.load(f)

    used_ids = set(used_data.get("used_openverse_ids", [])) | set(used_data.get("used_unsplash_ids", []))
    used_md5s = set(used_data.get("used_md5_hashes", []))
    new_ids = []

    date_dirs = sorted([d for d in REPO.iterdir() if d.is_dir() and re.match(r"^\d{4}-\d{2}-\d{2}$", d.name)])
    print(f"Checking {len(date_dirs)} cron date folders: {[d.name for d in date_dirs]}\n")

    seen_md5_locations = {}
    downloaded_total = 0
    recompressed_total = 0
    still_missing = []

    for ddir in date_dirs:
        sw = ddir / "sample-websites"
        if not sw.exists():
            continue
        site_dirs = sorted([s for s in sw.iterdir() if s.is_dir()])
        print(f"=== {ddir.name} ({len(site_dirs)} sites) ===")
        for sdir in site_dirs:
            html_path = sdir / "index.html"
            if not html_path.exists():
                continue
            html = html_path.read_text(encoding="utf-8", errors="ignore")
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
                if sz > 215 * 1024 and w >= 600:
                    max_w, max_h = (1280, 1280) if fname == "hero.jpg" else (960, 1080)
                    new_bytes, info = compress_bytes(raw, max_w, max_h)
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
                queries = NICHE_QUERIES.get(sdir.name, ["specialty coffee cafe", "artisan bakery", "modern interior", "floral decor"])
                candidates = fetch_candidates_for_site(sdir.name, queries, used_ids)
                idx = 0
                for fname in missing_or_bad:
                    max_w, max_h = (1280, 1280) if fname == "hero.jpg" else (960, 1080)
                    saved = False
                    while idx < len(candidates):
                        pid, img_url = candidates[idx]
                        idx += 1
                        if pid in used_ids:
                            continue
                        try:
                            req = urllib.request.Request(img_url, headers={"User-Agent": HEADERS["User-Agent"]})
                            with urllib.request.urlopen(req, timeout=20) as resp:
                                raw = resp.read()
                            data, info = compress_bytes(raw, max_w, max_h)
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
                        except Exception:
                            continue
                    if not saved:
                        still_missing.append(f"{ddir.name}/{sdir.name}/{fname}")
                        print(f"  [FAIL] {ddir.name}/{sdir.name}/{fname}")

    if new_ids or recompressed_total:
        used_data.setdefault("used_openverse_ids", []).extend(new_ids)
        used_data["used_md5_hashes"] = sorted(used_md5s)
        used_data["total_unique_images"] = len(used_md5s)
        with open(USED_IMG_FILE, "w", encoding="utf-8") as f:
            json.dump(used_data, f, indent=2)

    print("\n================ SUMMARY ================")
    print(f"Downloaded new unique images : {downloaded_total}")
    print(f"Recompressed oversized images: {recompressed_total}")
    print(f"Unique MD5 images verified   : {len(seen_md5_locations)}")
    print(f"Remaining missing images     : {len(still_missing)}")
    for m in still_missing:
        print(" -", m)

    if "--publish" in sys.argv:
        print("\nPublishing to GitHub Pages...")
        subprocess.run([sys.executable, str(REPO / "publish_to_github.py"), "2026-12-28"], check=False)

if __name__ == "__main__":
    main()
