"""Download every portfolio image listed in data/projects.json.

images/<project>/<file>        full-size original (unscaled WordPress original when available)
web/<project>/<file>.jpg       web copy, max 1800px wide, for the new site
data/images.json               the image database
data/fetch-log.txt             what happened, per URL
"""
import hashlib, json, os, re, time
from io import BytesIO
from urllib.parse import quote

import requests
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://www.yairsarig.com/wp-content/uploads/"
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
     "Accept": "image/avif,image/webp,image/*,*/*;q=0.8", "Referer": "https://www.yairsarig.com/"}
log = open(os.path.join(ROOT, "data", "fetch-log.txt"), "w", encoding="utf-8")


def say(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    log.write(line + "\n"); log.flush()


def get(url):
    t = time.time()
    try:
        r = requests.get(url, headers=H, timeout=(10, 60))
        say(f"{r.status_code} {len(r.content)}B {time.time()-t:.1f}s {url}")
        if r.ok and r.headers.get("content-type", "").startswith("image"):
            return r.content
    except requests.RequestException as e:
        say(f"ERR {type(e).__name__} {time.time()-t:.1f}s {url}")
    return None


def main():
    projects = json.load(open(os.path.join(ROOT, "data", "projects.json"), encoding="utf-8"))
    get("https://www.yairsarig.com/wp-content/uploads/favicon.png")  # connectivity probe
    records = []
    for order, p in enumerate(projects):
        for n, src in enumerate(p["imgs"]):
            name = src.split("/uploads/")[-1]
            url = BASE + quote(name)
            orig = re.sub(r"-scaled(?=\.\w+$)", "", name)
            data, used = None, url
            if orig != name:
                data = get(BASE + quote(orig)); used = BASE + quote(orig)
            if data is None:
                data = get(url); used = url
            if data is None:
                continue
            fname = os.path.basename(used.split("/uploads/")[-1])
            from urllib.parse import unquote
            fname = unquote(fname)
            rel = f"images/{p['slug']}/{fname}"
            os.makedirs(os.path.join(ROOT, "images", p["slug"]), exist_ok=True)
            open(os.path.join(ROOT, rel), "wb").write(data)
            w = h = None
            web_rel = None
            try:
                im = Image.open(BytesIO(data)); w, h = im.size
                im = im.convert("RGB")
                if im.width > 1800:
                    im = im.resize((1800, round(im.height * 1800 / im.width)), Image.LANCZOS)
                stem = os.path.splitext(fname)[0]
                web_rel = f"web/{p['slug']}/{n:02d}-{re.sub(r'[^A-Za-z0-9_-]', '_', stem)}.jpg"
                os.makedirs(os.path.dirname(os.path.join(ROOT, web_rel)), exist_ok=True)
                im.save(os.path.join(ROOT, web_rel), "JPEG", quality=82, progressive=True)
            except Exception as e:
                say("PIL", e, rel)
            records.append({"project": p["slug"], "project_title": p["title"], "project_order": order,
                            "position": n, "file": rel, "web": web_rel, "source_url": used,
                            "width": w, "height": h, "bytes": len(data),
                            "sha1": hashlib.sha1(data).hexdigest()})
    json.dump(records, open(os.path.join(ROOT, "data", "images.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    say(f"done: {len(records)} images")


if __name__ == "__main__":
    main()
