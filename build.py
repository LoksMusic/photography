#!/usr/bin/env python3
"""Builds docs/ from catalogue.json.

  python3 build.py               build the site
  python3 build.py --new FOLDER  list photos in FOLDER that are not in the catalogue yet
"""
import hashlib, html, json, shutil, sys
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs"
C = json.loads((ROOT / "catalogue.json").read_text())
# Folders holding the original files, one per line. Kept off GitHub.
SRC = ROOT / "sources.txt"
SOURCES = SRC.read_text().split("\n") if SRC.exists() else []
MAX, THUMB = 2400, 640
e = html.escape


def photo_id(src):
    """Neutral, stable file name, so nothing about a photo is spelled out in its address."""
    return hashlib.sha1(src.encode()).hexdigest()[:8]


def strip_webp(data):
    """Drop EXIF and XMP from a WebP without re-encoding the picture."""
    out, i = b"", 12
    while i + 8 <= len(data):
        tag, n = data[i:i + 4], int.from_bytes(data[i + 4:i + 8], "little")
        body = data[i + 8:i + 8 + n]
        i += 8 + n + (n & 1)
        if tag in (b"EXIF", b"XMP "):
            continue
        if tag == b"VP8X":
            body = bytes([body[0] & ~0x0C]) + body[1:]
        out += tag + n.to_bytes(4, "little") + body + (b"\0" if n & 1 else b"")
    return b"RIFF" + (len(out) + 4).to_bytes(4, "little") + b"WEBP" + out


def find(src):
    """Look for an original by file name, in any subfolder of the source folders."""
    for d in SOURCES:
        for p in (ROOT / d).rglob("*"):
            if p.name == src:
                return p


def prepare(cat, p):
    p["slug"] = photo_id(p["src"])
    d = OUT / "photos" / cat["slug"]
    d.mkdir(parents=True, exist_ok=True)
    full, small = d / f"{p['slug']}.webp", d / f"{p['slug']}-s.webp"
    src = find(p["src"])
    if src and (not full.exists() or src.stat().st_mtime > full.stat().st_mtime):
        im = Image.open(src)
        if im.format == "WEBP" and max(im.size) <= 2500 and im.getexif().get(274, 1) == 1:
            full.write_bytes(strip_webp(src.read_bytes()))
        else:
            icc = im.info.get("icc_profile")
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((MAX, MAX), Image.LANCZOS)
            im.save(full, quality=86, method=6, icc_profile=icc, exif=b"")
        small.unlink(missing_ok=True)
    if not full.exists():
        sys.exit(f"Missing photo: {p['src']} ({cat['slug']})")
    im = Image.open(full)
    p["w"], p["h"] = im.size
    if not small.exists():
        icc = im.info.get("icc_profile")
        t = im.convert("RGB")
        if p["w"] / p["h"] > 2.2:
            t.thumbnail((1600, 1600), Image.LANCZOS)
        else:
            t.thumbnail((THUMB, 4000), Image.LANCZOS)
        t.save(small, quality=80, method=6, icc_profile=icc, exif=b"")
    p["sw"] = Image.open(small).width
    p["ref"] = f"{cat['slug']}/{p['slug']}"


def fill(c):
    """1 when the last gallery row is too short to stretch across the page."""
    room, used = 100 - 2 * 2.2, 0
    for p in c["photos"]:
        r = p["w"] / p["h"]
        w = 100 if r > 2.2 else r * c["row"]
        used = w if not used or used + 1.5 + w > room else used + 1.5 + w
    return int(used < room * 0.6)


def page(title, desc, body, root, cls, here=None, style=""):
    nav = "".join(
        f'<a href="{root}{c["slug"]}/"{" aria-current=page" if c is here else ""}>{e(c["title"])}</a>'
        for c in C["categories"])
    og = f'<meta property="og:image" content="{C["url"].rstrip("/")}/assets/share.jpg"><meta name="twitter:card" content="summary_large_image">' if C["url"] else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">{og}
<link rel="icon" href="{root}assets/icon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bai+Jamjuree:wght@500;700&family=Kaisei+Tokumin:wght@800&display=swap">
<link rel="stylesheet" href="{root}assets/site.css">
<script src="{root}assets/site.js" defer></script>
</head>
<body class="{cls}" style="{style}">
<a class="skip" href="#main">Skip to photos</a>
<header class="top"><a class="name" href="{root or './'}">{e(C["name"])}</a><nav aria-label="Categories">{nav}<a href="#contact">Contact</a></nav></header>
<main id="main">
{body}
</main>
<footer class="foot" id="contact">
<h2>Contact</h2>
<p class="reach"><a href="https://www.instagram.com/{e(C["instagram"])}/">Instagram @{e(C["instagram"])}</a><a href="mailto:{e(C["email"])}">{e(C["email"])}</a></p>
<p class="end"><span>© {e(C["name"])}</span><a href="#main">Back to top</a></p>
</footer>
</body>
</html>
"""


def levels(ref):
    """Tone range of a picture, so dark and pale photos both print well."""
    h = Image.open(OUT / "photos" / f"{ref}-s.webp").convert("L").histogram()
    total, run, out = sum(h), 0, []
    for v, n in enumerate(h):
        run += n
        while len(out) < 2 and run >= total * (0.04, 0.93)[len(out)]:
            out.append(round(v / 255, 3))
    return {"lo": out[0], "hi": max(out[1], out[0] + 0.25)}


def halftone(url, focus, **extra):
    d = " ".join(f'data-{k}="{v}"' for k, v in extra.items())
    return f'<canvas class="tone" data-src="{url}" data-fx="{focus[0]}" data-fy="{focus[1]}" {d} aria-hidden="true"></canvas>'


def band(c, root, tag="h2"):
    cover = next(p for p in c["photos"] if p["src"] == c["cover"])
    url = f"{root}photos/{cover['ref']}-s.webp"
    n = len(c["photos"])
    noun = "piece" if c["slug"] == "graphic-design" else "photo"
    inner = f"""{halftone(url, c["focus"], paper=c["paper"], dot=c["dot"], **levels(cover["ref"]))}
<img class="lens" src="{url}" alt="" loading="lazy" style="object-position:{c['focus'][0]*100:g}% {c['focus'][1]*100:g}%">
<{tag} class="stretch" data-text="{e(c['title'])}">{e(c["title"])}</{tag}>
<span class="count">{n} {noun}{"" if n == 1 else "s"}</span>"""
    style = f"--paper:{c['paper']};--dot:{c['dot']};--rest:{c['disc']*100:g}%;--n:{n}"
    if tag == "h1":
        return f'<div class="band lead" style="{style}">{inner}</div>'
    return f'<a class="band" href="{root}{c["slug"]}/" style="{style}">{inner}</a>'


def build():
    for c in C["categories"]:
        for p in c["photos"]:
            prepare(c, p)
        slugs = [p["slug"] for p in c["photos"]]
        if len(set(slugs)) != len(slugs):
            sys.exit(f"Two photos in {c['slug']} share a file name")
    hero_ref = next(p["ref"] for c in C["categories"] for p in c["photos"] if p["src"] == C["hero"]["photo"])
    refs = {p["ref"]: p for c in C["categories"] for p in c["photos"]}

    # Remove pictures and pages that left the catalogue
    keep = {OUT / "photos" / f"{r}{s}.webp" for r in refs for s in ("", "-s")}
    for f in (OUT / "photos").rglob("*.webp"):
        if f not in keep:
            f.unlink()

    slugs = {c["slug"] for c in C["categories"]}
    for d in [*OUT.iterdir(), *(OUT / "photos").iterdir()]:
        if d.is_dir() and d.name not in slugs | {"photos", "assets"}:
            shutil.rmtree(d)

    for f in ("site.css", "site.js", "icon.svg"):
        shutil.copy(ROOT / "src" / f, OUT / "assets" / f)
    (OUT / ".nojekyll").touch()

    first, last = C["name"].split(" ", 1)
    h = C["hero"]
    herd = "".join(f'<i style="--i:{i}"></i>' for i in range(12))
    hero = f"""<section class="hero" aria-label="{e(C["name"])}, photography">
{halftone(f"photos/{hero_ref}-s.webp", h["focus"], hero=1, **levels(hero_ref))}
<div class="herd" aria-hidden="true">{herd}</div>
<h1 aria-label="{e(C["name"])}"><span class="stretch" data-text="{e(first)}">{e(first)}</span><span class="stretch" data-text="{e(last)}">{e(last)}</span></h1>
</section>
"""
    desc = f"Photography and graphic design by {C['name']}."
    (OUT / "index.html").write_text(page(f"{C['name']} — Photography", desc,
        hero + '<div class="bands">' + "\n".join(band(c, "") for c in C["categories"]) + "</div>", "", "home"))

    cats = C["categories"]
    for i, c in enumerate(cats):
        figs = []
        for k, p in enumerate(c["photos"]):
            r = p["w"] / p["h"]
            u = f"../photos/{p['ref']}"
            figs.append(f"""<figure style="--ar:{r:.4f}"{' class="wide"' if r > 2.2 else ""}>
<a class="shot" href="{u}.webp"><img src="{u}-s.webp" srcset="{u}-s.webp {p['sw']}w, {u}.webp {p['w']}w" sizes="{'100vw' if r > 2.2 else f'(max-width:700px) 100vw, {round(r*c['row']*1.2)}vw'}" width="{p['w']}" height="{p['h']}" alt="{e(p['alt'])}"{'' if k < 3 else ' loading="lazy"'}></a></figure>""")
        body = band(c, "../", "h1") + '\n<div class="gallery">' + "\n".join(figs) + "</div>\n" \
            + '<div class="bands next">' + band(cats[(i + 1) % len(cats)], "../") + "</div>" \
            + """
<dialog class="box" aria-label="Photo viewer"><img alt=""><p class="cap" aria-live="polite"></p>
<div class="ctl"><button data-go="-1">Previous</button><button data-go="1">Next</button><button data-close>Close</button></div></dialog>"""
        d = OUT / c["slug"]
        d.mkdir(exist_ok=True)
        (d / "index.html").write_text(page(f"{c['title']} — {C['name']}", f"{c['title']}: {desc}", body, "../", "cat", c,
                                           f"--paper:{c['paper']};--dot:{c['dot']};--row:{c['row']}vw;--fill:{fill(c)}"))
    print(f"Built {len(cats)} categories, {len(refs)} pictures → {OUT}")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--new":
        known = {p["src"] for c in C["categories"] for p in c["photos"]}
        for f in sorted(Path(sys.argv[2]).rglob("*")):
            if f.suffix.lower() in (".webp", ".jpg", ".jpeg", ".png", ".tif", ".tiff") and f.name not in known:
                print(f.name)
    else:
        build()
