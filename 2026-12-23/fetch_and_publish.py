"""Stage the 10 generated hero images, download & compress verified Pexels/Unsplash
gallery-1.jpg..gallery-5.jpg per site, run mandatory checks, and push to GitHub Pages.
"""
import os
import subprocess
import urllib.request
from PIL import Image

ROOT = r"C:\Users\User\.gemini\antigravity\scratch\malaysia-business-hunter"
BRAIN = r"C:\Users\User\.gemini\antigravity\brain\af46adc5-3621-41a8-bca0-b5ef59add6ad"
BATCH = os.path.join(ROOT, "2026-12-23", "sample-websites")

HERO_MAP = {
    "ichigo-ichie-cafe": "ichigo_ichie_cafe_hero_1797998851341.jpg",
    "the-baking-trip": "the_baking_trip_hero_1797998843962.jpg",
    "yue-coffee-bar": "yue_coffee_bar_hero_1797998886450.jpg",
    "st-sugar-tang": "st20_sugar_tang_cafe_penang_1797998888684.jpg",
    "selpho-studio": "selpho_studio_hero_1797998894360.jpg",
    "lds-interior-studio": "lds_interior_kl_living_room_1797999082585.jpg",
    "sariya-florist": "sariya_florist_hero_bouquet_1797999082037.jpg",
    "dkathira-wedding-hall": "dkathira_wedding_hall_hero_1797998845444.jpg",
    "riyaaz-event-space": "riyaaz_event_space_garden_wedding_1797999081494.jpg",
    "astana-salim-hall": "astana_salim_ballroom_hero_1797999213865.jpg",
}

GALLERY_URLS = {
    "ichigo-ichie-cafe": [
        "https://images.pexels.com/photos/31599066/pexels-photo-31599066.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/38737533/pexels-photo-38737533.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/6747870/pexels-photo-6747870.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/30880092/pexels-photo-30880092.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/30312693/pexels-photo-30312693.jpeg?auto=compress&cs=tinysrgb&w=960",
    ],
    "the-baking-trip": [
        "https://images.pexels.com/photos/38959004/pexels-photo-38959004.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/39240989/pexels-photo-39240989.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/30403209/pexels-photo-30403209.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/15822363/pexels-photo-15822363.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/30472483/pexels-photo-30472483.jpeg?auto=compress&cs=tinysrgb&w=960",
    ],
    "yue-coffee-bar": [
        "https://images.pexels.com/photos/6747870/pexels-photo-6747870.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/30312693/pexels-photo-30312693.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/15822363/pexels-photo-15822363.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/30741549/pexels-photo-30741549.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/30472483/pexels-photo-30472483.jpeg?auto=compress&cs=tinysrgb&w=960",
    ],
    "st-sugar-tang": [
        "https://images.pexels.com/photos/18548422/pexels-photo-18548422.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/38737533/pexels-photo-38737533.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/39171791/pexels-photo-39171791.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/10692506/pexels-photo-10692506.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/17593648/pexels-photo-17593648.jpeg?auto=compress&cs=tinysrgb&w=960",
    ],
    "selpho-studio": [
        "https://images.pexels.com/photos/29708251/pexels-photo-29708251.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/7170875/pexels-photo-7170875.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/34921744/pexels-photo-34921744.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/8089669/pexels-photo-8089669.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.unsplash.com/photo-1591965293284-79d4586f4520?auto=format&fit=crop&w=960&q=75",
    ],
    "lds-interior-studio": [
        "https://images.pexels.com/photos/7166645/pexels-photo-7166645.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/6903157/pexels-photo-6903157.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/8186477/pexels-photo-8186477.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/38975400/pexels-photo-38975400.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/8135496/pexels-photo-8135496.jpeg?auto=compress&cs=tinysrgb&w=960",
    ],
    "sariya-florist": [
        "https://images.pexels.com/photos/30972357/pexels-photo-30972357.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/5409690/pexels-photo-5409690.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/5410085/pexels-photo-5410085.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/13306125/pexels-photo-13306125.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/7858828/pexels-photo-7858828.jpeg?auto=compress&cs=tinysrgb&w=960",
    ],
    "dkathira-wedding-hall": [
        "https://images.pexels.com/photos/30215011/pexels-photo-30215011.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/37669408/pexels-photo-37669408.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/31280461/pexels-photo-31280461.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/32476128/pexels-photo-32476128.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/17315403/pexels-photo-17315403.jpeg?auto=compress&cs=tinysrgb&w=960",
    ],
    "riyaaz-event-space": [
        "https://images.pexels.com/photos/17206082/pexels-photo-17206082.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/37828118/pexels-photo-37828118.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/12954015/pexels-photo-12954015.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/29051739/pexels-photo-29051739.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/18322558/pexels-photo-18322558.jpeg?auto=compress&cs=tinysrgb&w=960",
    ],
    "astana-salim-hall": [
        "https://images.pexels.com/photos/30215011/pexels-photo-30215011.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/37669408/pexels-photo-37669408.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/33852468/pexels-photo-33852468.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/11712500/pexels-photo-11712500.jpeg?auto=compress&cs=tinysrgb&w=960",
        "https://images.pexels.com/photos/32476128/pexels-photo-32476128.jpeg?auto=compress&cs=tinysrgb&w=960",
    ],
}


def compress_jpg(src_path: str, dst_path: str, max_w: int) -> None:
    with Image.open(src_path) as im:
        im = im.convert("RGB")
        if im.width > max_w:
            ratio = max_w / float(im.width)
            im = im.resize((max_w, int(im.height * ratio)), Image.Resampling.LANCZOS)
        im.save(dst_path, "JPEG", quality=75, optimize=True, progressive=True)


def download(url: str, dst: str) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r, open(dst, "wb") as f:
        f.write(r.read())


def main() -> None:
    for slug, hero_file in HERO_MAP.items():
        site_dir = os.path.join(BATCH, slug)
        os.makedirs(site_dir, exist_ok=True)
        compress_jpg(os.path.join(BRAIN, hero_file), os.path.join(site_dir, "hero.jpg"), 1280)

        for idx, url in enumerate(GALLERY_URLS[slug], start=1):
            dst_gal = os.path.join(site_dir, f"gallery-{idx}.jpg")
            tmp_path = dst_gal + ".tmp"
            download(url, tmp_path)
            compress_jpg(tmp_path, dst_gal, 960)
            os.remove(tmp_path)

    forbidden = ["Sample Website Prototype", "Verified Details Only", "Lorem ipsum", "Open Now (MYT)"]
    required = ["./hero.jpg", "./gallery-1.jpg", "./gallery-5.jpg", "img { display:block", "faq-item", "press-strip", "lbModal", "maps.google.com", "waze.com", "og:image"]
    for slug in HERO_MAP:
        site_dir = os.path.join(BATCH, slug)
        for fn in ["hero.jpg"] + [f"gallery-{i}.jpg" for i in range(1, 6)]:
            p = os.path.join(site_dir, fn)
            sz = os.path.getsize(p)
            assert 15_000 <= sz <= 220_000, f"{p} size {sz} out of range"
        html = open(os.path.join(site_dir, "index.html"), encoding="utf-8").read()
        for r in required:
            assert r in html, f"{slug} missing {r}"
        for f in forbidden:
            assert f not in html, f"{slug} contains forbidden {f}"

    subprocess.run(["git", "add", "-A"], cwd=ROOT, check=True)
    subprocess.run(["git", "commit", "-m", "Add 10 Malaysian business websites (2026-12-23)"], cwd=ROOT, check=True)
    subprocess.run(["git", "push", "origin", "main"], cwd=ROOT, check=True)
    print("All 60 local photos staged, verified, and pushed to GitHub Pages!")


if __name__ == "__main__":
    main()
