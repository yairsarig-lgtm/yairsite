"""Build the static site (index.html + work/<slug>.html) from data/projects.json and data/images.json."""
import html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = ROOT
projects = json.load(open(os.path.join(ROOT, "data", "projects.json"), encoding="utf-8"))
images = json.load(open(os.path.join(ROOT, "data", "images.json"), encoding="utf-8"))
E = html.escape
ACCENT = "#E8462A"
EMAIL = "yairsarig@gmail.com"

by_proj = {}
for im in images:
    if im.get("web"):
        by_proj.setdefault(im["project"], []).append(im)
for v in by_proj.values():
    v.sort(key=lambda x: x["position"])


def parse(p):
    t = p["text"]
    t = re.sub(r"\s+Prev\S.*$|\s+Next\S.*$", "", t)
    client = website = ""
    m = re.search(r"\sClient\s(.+)$", t)
    if m:
        rest, t = m.group(1), t[:m.start()]
        w = re.search(r"https?://\S+", rest)
        if w:
            website = w.group(0)
        client = re.split(r"\s(?:Website|System Design|Art|Game Status|Web and mobile design)\b|\shttps?://", rest)[0].strip()
    t = re.sub(r"\s*See the video here:.*$", "", t).strip()
    # drop the page's repeated heading: the description starts at its first "starter" word
    m = re.search(r"\b(Logo and|Logo,|Design for|Website and|Web site|System|Mobile|A collection|Rollup|Graphic design|"
                  r"UI/UX|UI and|My own|New website|Site,|Site design|Game Design|Various|Book cover|2 UI/UX)\b", t)
    if m:
        t = t[m.start():]
    desc = t.strip(" -–")
    if desc and desc[0].islower():
        desc = desc[0].upper() + desc[1:]
    tags = []
    low = desc.lower()
    for key, tag in [("ui/ux", "UI/UX"), ("system", "Product"), ("app", "App"), ("site", "Web"), ("web", "Web"), ("logo", "Branding"),
                     ("book", "Print"), ("booklet", "Print"), ("rollup", "Print"), ("invitation", "Print"), ("presentation", "Presentation"),
                     ("game", "Game"), ("fan art", "Art"), ("landing", "Web"), ("graphic design", "Graphic")]:
        if key in low and tag not in tags:
            tags.append(tag)
    fix = FIXES.get(p["slug"], {})
    desc, client = fix.get("desc", desc), fix.get("client", client)
    return {"desc": desc, "client": client, "website": website, "tags": tags[:3] or ["Design"]}


FIXES = {
    "phone-away-from-home": {"desc": "Site, logo and landing page designs for Phone away from home.", "client": "Phone away from home"},
    "luxur": {"client": "Luxur"},
    "populari-kettle-korn-logo": {"client": "Populari"},
    "zoom-logo": {"client": "Zoom"},
    "yrth-book": {"client": "“You arrrre the hero!”"},
    "beeeye": {"desc": "UI/UX design for BeeEye Systems – a client credit scoring system."},
    "seedx": {"desc": "UI/UX design for Seed-X Genee Breeder – a seed genetic traits detection system designed to compress breeding times and significantly increase breeding probability."},
    "ibm": {"desc": "Various projects for IBM, including many presentations, short films, animations and printed materials."},
}


HEAD = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="claude:search" content="Minimal portfolio website for UI/UX designer Yair Sarig. Visitors browse a large two-column grid of project mockups and open case-study pages with full image galleries. Off-white background, black Space Grotesk headlines and a single orange-red accent. A designer portfolio, studio website or case-study showcase."><meta name="description" content="{desc}">
<link rel="icon" href="{pre}favicon.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500&family=Space+Grotesk:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{pre}style.css"></head><body>
<header class="wrap top"><a class="logo" href="{pre}index.html">Yair Sarig<i>.</i></a>
<nav aria-label="Main"><a href="{pre}index.html#work">Work</a><a href="{pre}index.html#about">About</a><a href="{pre}index.html#contact">Contact</a></nav></header>
"""
FOOT = """<footer id="contact" class="foot"><div class="wrap">
<p class="eyebrow light">Have a project?</p>
<a class="talk" href="mailto:{email}">Let's talk<i> →</i></a>
<div class="fine"><span>© 2026 Yair Sarig</span><a href="mailto:{email}">{email}</a></div>
</div></footer>
<script>const io=new IntersectionObserver(es=>es.forEach(e=>{{if(e.isIntersecting){{e.target.classList.add('in');io.unobserve(e.target)}}}}),{{rootMargin:'0px 0px -8% 0px'}});document.querySelectorAll('.rise').forEach(el=>io.observe(el));</script>
</body></html>"""

CSS = """:root{--ink:#111;--muted:#6B6B66;--soft:#45453F;--bg:#F7F7F5;--tile:#E7E6E1;--line:#DAD9D4;--accent:%s}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 Inter,system-ui,sans-serif;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}a:hover{color:var(--accent)}
i{font-style:normal;color:var(--accent)}
img{display:block;max-width:100%%}
.wrap{max-width:1280px;margin:0 auto;padding:0 40px}
.top{display:flex;flex-wrap:wrap;gap:16px;justify-content:space-between;align-items:center;padding-top:32px;padding-bottom:32px}
.logo{font:500 18px 'Space Grotesk',sans-serif;letter-spacing:-.01em}
nav{display:flex;gap:32px;font-size:14px}
.eyebrow{margin:0;font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.eyebrow.light{color:#A3A39C}
.hero{padding-top:120px;padding-bottom:96px}
h1{margin:32px 0 0;font:400 clamp(44px,7.4vw,104px)/1 'Space Grotesk',sans-serif;letter-spacing:-.035em;max-width:1100px}
.facts{margin-top:64px;display:flex;flex-wrap:wrap;gap:48px;color:var(--soft)}
.facts b{display:block;font:400 32px 'Space Grotesk',sans-serif;color:var(--ink)}
.facts p{margin:0;max-width:360px}
.section{padding-bottom:120px}
.rule{display:flex;justify-content:space-between;align-items:baseline;border-top:1px solid var(--ink);padding-top:16px;margin-bottom:40px}
.rule h2{margin:0;font-size:13px;font-weight:500;letter-spacing:.08em;text-transform:uppercase}
.rule span{font-size:13px;color:var(--muted)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%%,520px),1fr));gap:64px 40px}
.card{display:flex;flex-direction:column;gap:16px}
.card .pic{aspect-ratio:4/3;background:var(--tile);overflow:hidden}
.card .pic img{width:100%%;height:100%%;object-fit:cover;transition:transform .8s cubic-bezier(.2,.7,.2,1)}
.card:hover .pic img{transform:scale(1.035)}
.card .meta{display:flex;justify-content:space-between;gap:16px;align-items:baseline}
.card .t{font:400 22px 'Space Grotesk',sans-serif;letter-spacing:-.01em}
.card .s{font-size:14px;color:var(--muted);text-align:right}
.card:hover .s{color:var(--muted)}
.list a{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,2fr) minmax(0,1fr);gap:16px;padding:18px 8px;border-bottom:1px solid var(--line)}
.list a:hover{background:#EFEFEC;color:var(--ink)}.list a span+span{color:var(--muted)}.list a span:last-child{text-align:right}
.about{display:flex;flex-wrap:wrap;gap:40px}
.about p{flex:2 1 480px;margin:0;font:400 32px/1.3 'Space Grotesk',sans-serif;letter-spacing:-.015em}
.about ul{flex:1 1 260px;list-style:none;margin:0;padding:0;color:var(--soft);display:flex;flex-direction:column;gap:12px}
.foot{background:var(--ink);color:#F7F7F5}.foot .wrap{padding-top:120px;padding-bottom:48px}
.talk{display:inline-block;margin-top:24px;font:400 clamp(36px,6vw,80px)/1.05 'Space Grotesk',sans-serif;letter-spacing:-.03em;color:#F7F7F5}
.talk:hover{color:var(--accent)}
.fine{margin-top:120px;display:flex;flex-wrap:wrap;gap:24px;justify-content:space-between;font-size:13px;color:#A3A39C}
.fine a{color:#F7F7F5}
.proj{padding-top:96px;padding-bottom:64px}
.back{font-size:14px;color:var(--muted)}
.spec{margin-top:64px;display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:32px;border-top:1px solid var(--ink);padding-top:24px}
.spec small{display:block;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin-bottom:8px}
.spec .d{grid-column:span 2;color:var(--soft);margin:0}
.gallery{display:flex;flex-direction:column;gap:40px}
.gallery img{width:100%%;height:auto;background:var(--tile)}
.next{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:16px;border-top:1px solid var(--ink);padding-top:24px;margin-top:120px}
.next b{font:400 clamp(36px,5vw,64px) 'Space Grotesk',sans-serif;letter-spacing:-.03em}
.rise{opacity:0;transform:translateY(24px);transition:opacity .9s ease,transform .9s cubic-bezier(.2,.7,.2,1)}
.rise.in{opacity:1;transform:none}
@media (max-width:640px){.wrap{padding-left:20px;padding-right:20px}.hero{padding-top:64px}nav{gap:20px}.spec .d{grid-column:auto}.list a{grid-template-columns:1fr 1fr}.list a span:last-child{display:none}.about p{font-size:24px}}
@media (prefers-reduced-motion:reduce){.rise{opacity:1;transform:none;transition:none}}
""" % ACCENT


def card(p, info, pre):
    imgs = by_proj.get(p["slug"], [])
    cover = f'<img src="{pre}{imgs[0]["web"]}" alt="{E(p["title"])}" loading="lazy">' if imgs else ""
    return (f'<a class="card rise" href="{pre}work/{p["slug"]}.html"><div class="pic">{cover}</div>'
            f'<div class="meta"><span class="t">{E(p["title"])}</span><span class="s">{E(" · ".join(info["tags"]))}</span></div></a>')


def main():
    os.makedirs(os.path.join(OUT, "work"), exist_ok=True)
    open(os.path.join(OUT, "style.css"), "w").write(CSS)
    infos = {p["slug"]: parse(p) for p in projects}
    shown = [p for p in projects if by_proj.get(p["slug"])]
    featured, rest = shown[:12], shown[12:]

    h = HEAD.format(title="Yair Sarig – UI/UX designer &amp; artist", desc="Yair Sarig – UI/UX designer and artist in Israel. 17+ years of websites, product UI, branding and print.", pre="")
    h += """<main><section class="wrap hero"><p class="eyebrow">UI/UX designer &amp; artist — Israel</p>
<h1>I love to make clean, beautiful things with complex ideas<i>.</i></h1>
<div class="facts"><div><b>17+</b>years in design</div><div><b>%d</b>projects here</div><p>Websites, product UI, branding and print — for startups, banks and people with a good idea.</p></div></section>
<section id="work" class="wrap section"><div class="rule"><h2>Selected work</h2><span>%d projects</span></div><div class="grid">""" % (len(shown), len(shown))
    h += "".join(card(p, infos[p["slug"]], "") for p in featured)
    h += '</div></section><section class="wrap section"><div class="rule"><h2>More work</h2></div><div class="list">'
    for p in rest:
        i = infos[p["slug"]]
        h += f'<a href="work/{p["slug"]}.html"><span>{E(p["title"])}</span><span>{E(i["client"] or "")}</span><span>{E(" · ".join(i["tags"]))}</span></a>'
    h += """</div></section>
<section id="about" class="wrap section"><div class="rule"><h2>About</h2></div><div class="about">
<p>Design started as a hobby and became my work. For more than 17 years I've helped businesses turn complicated products into interfaces people actually enjoy using.</p>
<ul><li>UI/UX &amp; product design</li><li>Websites &amp; landing pages</li><li>Branding &amp; logos</li><li>Print, presentations &amp; motion</li></ul></div></section></main>"""
    h += FOOT.format(email=EMAIL)
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(h)

    for k, p in enumerate(shown):
        i = infos[p["slug"]]
        nxt = shown[(k + 1) % len(shown)]
        h = HEAD.format(title=f"{E(p['title'])} – Yair Sarig", desc=E(i["desc"][:150]), pre="../")
        h += f'<main><section class="wrap proj"><a class="back" href="../index.html#work">← All work</a><h1>{E(p["title"])}<i>.</i></h1><div class="spec">'
        if i["client"]:
            h += f'<div><small>Client</small>{E(i["client"])}</div>'
        h += f'<div><small>Scope</small>{E(" · ".join(i["tags"]))}</div>'
        if i["website"]:
            h += f'<div><small>Website</small><a href="{E(i["website"])}" target="_blank" rel="noopener">{E(re.sub(r"^https?://(www\\.)?", "", i["website"]).rstrip("/"))}</a></div>'
        h += f'<p class="d">{E(i["desc"])}</p></div></section><section class="wrap gallery">'
        for im in by_proj[p["slug"]]:
            wh = f' width="{im["width"]}" height="{im["height"]}"' if im.get("width") else ""
            h += f'<img class="rise" src="../{im["web"]}" alt="{E(p["title"])}" loading="lazy"{wh}>'
        h += f'</section><section class="wrap section"><a class="next" href="{nxt["slug"]}.html"><span class="eyebrow">Next project</span><b>{E(nxt["title"])} <i>→</i></b></a></section></main>'
        h += FOOT.format(email=EMAIL).replace('href="mailto', 'href="mailto')
        open(os.path.join(OUT, "work", p["slug"] + ".html"), "w", encoding="utf-8").write(h)
    print("built", len(shown), "project pages")


if __name__ == "__main__":
    main()
