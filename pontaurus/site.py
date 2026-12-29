"""The website on GitHub Pages: a start page, the photos with an overview, and the thesis.

The photos are copied as they are. Smaller previews are made for the pages only and are not kept in the repository.
"""
import csv
import shutil
import sys
from collections import defaultdict
from datetime import date
from html import escape
from pathlib import Path
from string import Template

from PIL import Image

from pontaurus.pdf import A3, A4, ROOT

COVER = "Dia_00349"  # also the cover photo of the thesis
LEVELS = {
    "high": ("Sure", "The caption in the thesis, the site data or the species point to this plot."),
    "medium": ("Probable", "The photo fits this plot, but another one may fit too, or the match rests partly on the order of the slides."),
    "low": ("Possible", "One of several plots that the photo may show."),
}


def rows(path):
    with (ROOT / path).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def preview(source, target, width):
    """A smaller copy for the pages; a photo that is small already is used as it is."""
    with Image.open(source) as image:
        image.draft("RGB", (width, width))
        image.thumbnail((width, width), Image.Resampling.LANCZOS)
        image.save(target, quality=84, progressive=True, optimize=True)
        return image.size


def day(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {d:%B %Y}"


def where(photo, plots, events):
    """Mountains of the plots; elevation and day only where the match is sure."""
    sure = [events[x["plot"]] for x in plots if x["certainty"] == "high"]
    text = ", ".join(dict.fromkeys(e["namedPlace"] for e in sure or [events[x["plot"]] for x in plots]))
    heights = sorted({int(float(e["minimumElevationInMeters"])) for e in sure if e["minimumElevationInMeters"]})
    if heights:
        text += ", " + " to ".join(f"{h:,}" for h in dict.fromkeys((heights[0], heights[-1]))) + " m"
    return text + ", " + (day(photo["taken"]) if len(photo["taken"]) == 10 else photo["taken"])


def figure(photo, plots, media, events, source):
    reasons = defaultdict(list)
    for x in plots:
        reasons[x["evidence"]].append(x["plot"])
    why = "".join(f"<p>{', '.join(p)}: {escape(reason)}</p>" for reason, p in reasons.items())
    caption = f'<p lang="de">{escape(photo["thesis_caption"])}</p>' if photo["thesis_caption"] else ""
    kind = "frame" + (" slide" if photo["original_file"] else "") + (" upright" if int(photo["height"]) > int(photo["width"]) else "")
    return f"""<li class="photo" id="{photo['photo']}">
<a class="{kind}" href="{photo['file']}"><img src="{source}" width="{photo['width']}" height="{photo['height']}" loading="lazy" alt="{escape(media['title'])}"><span>{photo['photo']}</span></a>
<h3>{escape(media['title'])}</h3>
<p class="where">{escape(where(photo, plots, events))}</p>
{caption}
<details><summary>Reason for the match</summary>{why}</details>
</li>"""


def build(out):
    out = Path(out)
    photos, links = rows("photos/photos.csv"), defaultdict(list)
    for x in rows("photos/plots.csv"):
        links[x["photo"]].append(x)
    media = {m["media_pk"]: m for m in rows("package/media.csv")}
    events = {e["fieldNumber"]: e for e in rows("package/event.csv") if e["eventType"] == "relevé"}
    thesis = next(r for r in rows("package/bibliographic-resource.csv") if r["reference_pk"] == "REF-DOERING-2001")

    for folder in ("photos", "preview", "publication"):
        (out / folder).mkdir(parents=True, exist_ok=True)
    for name in ("style.css", "icon.svg"):
        shutil.copy(ROOT / "site" / name, out / name)
    for name in ["photos.csv", "plots.csv", *(p["file"] for p in photos)]:
        shutil.copy(ROOT / "photos" / name, out / "photos" / name)
    for pdf in (A4, A3):
        shutil.copy(pdf, out / "publication" / pdf.name)

    groups = defaultdict(list)
    for p in photos:
        source = p["file"]
        if int(p["width"]) > 1000:
            source = f"../preview/{p['file']}"
            preview(ROOT / "photos" / p["file"], out / "preview" / p["file"], 900)
        best = min((x["certainty"] for x in links[p["photo"]]), key=list(LEVELS).index)
        groups[best].append(figure(p, links[p["photo"]], media["PHOTO-" + p["photo"]], events, source))
    width, height = preview(ROOT / f"photos/{COVER}.jpg", out / "preview/cover.jpg", 2400)

    slides = sum(bool(p["original_file"]) for p in photos)
    size = lambda f: f"{f.stat().st_size / 1e6:.0f} MB"
    values = {
        "photos": len(photos), "slides": slides, "prints": {2: "two"}.get(len(photos) - slides, len(photos) - slides),
        "releves": len(events), "specimens": f"{len(rows('package/material.csv')):,}",
        "thesis": escape(thesis["title"]), "archive": escape(thesis["referenceID"]), "a4": size(A4), "a3": size(A3),
        "cover_width": width, "cover_height": height,
        "groups": "\n".join(f'<section class="group"><h2>{name}: {len(groups[level])} photos</h2>\n<p>{text}</p>\n<ul class="table">\n' + "\n".join(groups[level]) + "\n</ul></section>"
                            for level, (name, text) in LEVELS.items()),
    }
    for template, page in (("index.html", "index.html"), ("photos.html", "photos/index.html")):
        (out / page).write_text(Template((ROOT / "site" / template).read_text(encoding="utf-8")).substitute(values), encoding="utf-8")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else ROOT / "_site")
