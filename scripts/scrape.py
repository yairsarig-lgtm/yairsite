"""Crawl yairsarig.com and download every image/mockup into images/, with a JSON database.

Output:
  images/<page-slug>/<file>      – the downloaded files (originals where possible)
  data/images.json               – one record per image (url, file, page, alt, size, dims, sha1)
  data/pages.json                – one record per page (url, slug, title, headings, text, images)
"""
import hashlib, json, os, re, sys, time
from collections import deque
from urllib.parse import urljoin, urlparse, unquote

import requests
from bs4 import BeautifulSoup
from PIL import Image

START = "https://www.yairsarig.com/"
HOST = "yairsarig.com"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_DIR = os.path.join(ROOT, "images")
DATA_DIR = os.path.join(ROOT, "data")
UA = {"User-Agent": "Mozilla/5.0 (yairsite archiver)"}
IMG_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".avif")
SKIP_PATH = ("/wp-admin", "/wp-login", "/feed", "/xmlrpc", "/wp-json", "/comments", "?replytocom")

s = requests.Session()
s.headers.update(UA)


def same_site(u):
    h = urlparse(u).netloc.lower()
    return h.endswith(HOST)


def norm(u):
    p = urlparse(u)
    host = p.netloc.lower()
    if host == HOST:
        host = "www." + HOST
    return p._replace(scheme="https", netloc=host, fragment="", query="").geturl().rstrip("/") + "/"


def slug_of(page_url):
    path = urlparse(page_url).path.strip("/")
    return path.split("/")[-1] if path else "home"


def original_of(url):
    """WordPress resized copy foo-1024x768.png -> foo.png"""
    return re.sub(r"-\d{2,5}x\d{2,5}(?=\.[a-zA-Z0-9]+$)", "", url)


def biggest_from_srcset(srcset):
    best, bw = None, -1
    for part in srcset.split(","):
        bits = part.strip().split()
        if not bits:
            continue
        w = int(re.sub(r"\D", "", bits[1]) or 0) if len(bits) > 1 else 0
        if w > bw:
            best, bw = bits[0], w
    return best


CSS_URL = re.compile(r"url\(\s*['\"]?([^'\")]+)['\"]?\s*\)")


def images_in(html, base):
    soup = BeautifulSoup(html, "html.parser")
    found = []  # (url, alt)
    for img in soup.find_all(["img", "source"]):
        alt = img.get("alt", "") or ""
        for attr in ("src", "data-src", "data-lazy-src", "data-orig-file", "data-large-file"):
            if img.get(attr):
                found.append((urljoin(base, img[attr]), alt))
        for attr in ("srcset", "data-srcset", "data-lazy-srcset"):
            if img.get(attr):
                b = biggest_from_srcset(img[attr])
                if b:
                    found.append((urljoin(base, b), alt))
    for a in soup.find_all("a", href=True):  # lightbox links to full images
        if a["href"].lower().split("?")[0].endswith(IMG_EXT):
            found.append((urljoin(base, a["href"]), a.get("title", "") or ""))
    for tag in soup.find_all(style=True):
        for m in CSS_URL.findall(tag["style"]):
            found.append((urljoin(base, m), ""))
    for st in soup.find_all("style"):
        for m in CSS_URL.findall(st.get_text()):
            found.append((urljoin(base, m), ""))
    for tag in soup.find_all(attrs={"data-settings": True}):  # Elementor background slideshows etc.
        for m in re.findall(r"https?:\\?/\\?/[^\"']+?\.(?:png|jpe?g|gif|webp|svg)", tag["data-settings"]):
            found.append((m.replace("\\/", "/"), ""))
    css_links = [urljoin(base, l["href"]) for l in soup.find_all("link", rel="stylesheet", href=True)
                 if "uploads/elementor/css" in l["href"]]
    return soup, found, css_links


def page_info(soup, url):
    title = (soup.title.get_text(strip=True) if soup.title else "")
    heads = [h.get_text(" ", strip=True) for h in soup.find_all(["h1", "h2", "h3", "h4"]) if h.get_text(strip=True)]
    main = soup.find("main") or soup.body or soup
    for t in main.find_all(["script", "style", "nav", "header", "footer"]):
        t.decompose()
    text = re.sub(r"\s+", " ", main.get_text(" ", strip=True))
    return {"url": url, "slug": slug_of(url), "title": title, "headings": heads, "text": text[:6000]}


def fetch(u, **kw):
    for i in range(3):
        try:
            r = s.get(u, timeout=40, **kw)
            return r
        except requests.RequestException as e:
            print("retry", u, e)
            time.sleep(2 * (i + 1))
    return None


def main():
    os.makedirs(IMG_DIR, exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)
    seen, q, pages = set(), deque([START]), []
    img_refs = {}  # url -> {alt, pages:set}
    css_seen = set()

    # seed with sitemap if any
    for sm in ("wp-sitemap.xml", "sitemap_index.xml", "sitemap.xml"):
        r = fetch(urljoin(START, sm))
        if r is not None and r.ok and "<loc>" in r.text:
            locs = re.findall(r"<loc>([^<]+)</loc>", r.text)
            for loc in locs:
                if loc.endswith(".xml"):
                    rr = fetch(loc)
                    if rr is not None and rr.ok:
                        q.extend(re.findall(r"<loc>([^<]+)</loc>", rr.text))
                else:
                    q.append(loc)
            break

    while q and len(seen) < 400:
        u = norm(q.popleft())
        if u in seen or not same_site(u) or any(x in u for x in SKIP_PATH) or u.lower().rstrip("/").endswith(IMG_EXT):
            continue
        seen.add(u)
        r = fetch(u)
        if r is None or not r.ok or "text/html" not in r.headers.get("content-type", ""):
            continue
        print("page", u)
        soup, found, css_links = images_in(r.text, u)
        info = page_info(BeautifulSoup(r.text, "html.parser"), u)
        for cl in css_links:
            if cl in css_seen:
                continue
            css_seen.add(cl)
            cr = fetch(cl)
            if cr is not None and cr.ok:
                found += [(urljoin(cl, m), "") for m in CSS_URL.findall(cr.text)]
        page_imgs = []
        for iu, alt in found:
            iu = iu.split("?")[0].split("#")[0]
            if not iu.lower().endswith(IMG_EXT) or not same_site(iu):
                continue
            rec = img_refs.setdefault(iu, {"alt": alt, "pages": []})
            if alt and not rec["alt"]:
                rec["alt"] = alt
            if info["slug"] not in rec["pages"]:
                rec["pages"].append(info["slug"])
            if iu not in page_imgs:
                page_imgs.append(iu)
        info["images"] = page_imgs
        pages.append(info)
        for a in soup.find_all("a", href=True):
            nu = urljoin(u, a["href"])
            if same_site(nu) and urlparse(nu).scheme.startswith("http"):
                q.append(nu)

    # media library too
    pg = 1
    while True:
        r = fetch(urljoin(START, f"wp-json/wp/v2/media?per_page=100&page={pg}"))
        if r is None or not r.ok:
            break
        items = r.json()
        if not items:
            break
        for it in items:
            src = it.get("source_url")
            if src:
                rec = img_refs.setdefault(src, {"alt": it.get("alt_text", ""), "pages": []})
                if "media-library" not in rec["pages"]:
                    rec["pages"].append("media-library")
        pg += 1

    # collapse resized copies onto originals
    wanted = {}
    for iu, rec in img_refs.items():
        key = original_of(iu)
        w = wanted.setdefault(key, {"variants": [], "alt": "", "pages": []})
        w["variants"].append(iu)
        w["alt"] = w["alt"] or rec["alt"]
        for p in rec["pages"]:
            if p not in w["pages"]:
                w["pages"].append(p)

    records, used_names = [], set()
    for orig, w in sorted(wanted.items()):
        cands = [orig] + sorted(set(w["variants"]) - {orig})
        r = None
        for c in cands:
            r = fetch(c)
            if r is not None and r.ok and len(r.content) > 0:
                got = c
                break
            r = None
        if r is None:
            print("FAILED", orig)
            continue
        folder = w["pages"][0] if w["pages"] else "misc"
        name = unquote(os.path.basename(urlparse(got).path))
        rel = os.path.join("images", folder, name)
        n = 2
        while rel in used_names:
            b, e = os.path.splitext(name)
            rel = os.path.join("images", folder, f"{b}-{n}{e}")
            n += 1
        used_names.add(rel)
        os.makedirs(os.path.join(ROOT, os.path.dirname(rel)), exist_ok=True)
        with open(os.path.join(ROOT, rel), "wb") as f:
            f.write(r.content)
        width = height = None
        try:
            with Image.open(os.path.join(ROOT, rel)) as im:
                width, height = im.size
        except Exception:
            pass
        records.append({
            "id": hashlib.sha1(got.encode()).hexdigest()[:10],
            "file": rel.replace(os.sep, "/"),
            "source_url": got,
            "alt": w["alt"],
            "pages": w["pages"],
            "width": width, "height": height,
            "bytes": len(r.content),
            "sha1": hashlib.sha1(r.content).hexdigest(),
        })
        print("img", rel)

    with open(os.path.join(DATA_DIR, "images.json"), "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
    with open(os.path.join(DATA_DIR, "pages.json"), "w", encoding="utf-8") as f:
        json.dump(pages, f, ensure_ascii=False, indent=2)
    print(f"done: {len(pages)} pages, {len(records)} images")


if __name__ == "__main__":
    sys.exit(main())
