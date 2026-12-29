"""The website on GitHub Pages: a start page, the sites with a map and the photos, and the thesis.

The photos are copied as they are. Smaller previews are made for the pages only and are not kept in the repository.
"""
import csv
import math
import re
import shutil
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import date
from html import escape
from pathlib import Path
from string import Template

from PIL import Image

from pontaurus.pdf import A3, A4, ROOT

MAP = (26.0, 42.2, 35.65, 41.75)  # west, east, south, north of site/relief.jpg
COVER = "Dia_00349"  # also the cover photo of the thesis
LEVELS = ["high", "medium", "low"]
SURVEYORS = {"AG-DOERING": "Markus Döring", "AG-TOLIMIR": "Darko Tolimir", "AG-PAROLLY": "Gerald Parolly"}
# where the name stands next to its circle: right, down, and the side of the text that is fixed
LABELS = {
    "": (0, 21, "middle"), "Sandras Dağ": (0, -12, "middle"), "Akdağ (Lycia)": (-13, 6, "end"), "Kızlar Sivrisi": (-6, 29, "middle"), "Tahtalı Dağ": (14, 16, "start"),
    "Bakırlı Dağ": (-14, -12, "end"), "Dedegöl": (14, 5, "start"), "Geyik Dağları": (14, 2, "start"), "Oyuklu Dağ": (10, 16, "start"),
    "Bolkar Dağları": (-25, 5, "end"), "Aladağları": (20, 5, "start"), "Kaçkar Dağları": (0, 25, "middle"),
}
TOWNS = {"İstanbul": (28.98, 41.01), "Ankara": (32.86, 39.93), "İzmir": (27.14, 38.42), "Antalya": (30.71, 36.89), "Konya": (32.48, 37.87), "Adana": (35.32, 37.0), "Trabzon": (39.72, 41.0)}
SEAS = {"Black Sea": (38.4, 41.45), "Mediterranean Sea": (31.6, 35.95)}


def mercator(lon, lat):
    """Position on a world map one unit wide, as web maps use it."""
    return (lon + 180) / 360, 0.5 - math.asinh(math.tan(math.radians(lat))) / (2 * math.pi)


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


def period(events):
    """First to last day of the plots; just the year if no day is known."""
    days = sorted(d for e in events for d in e["eventDate"].split("/") if len(d) == 10)
    if not days:
        return "in 1999"
    first, last = date.fromisoformat(days[0]), date.fromisoformat(days[-1])
    if first == last:
        return "on " + day(days[0])
    return f"from {first.day}{'' if first.month == last.month else f' {first:%B}'} to {day(days[-1])}"


def span(events):
    heights = sorted(int(float(e["minimumElevationInMeters"])) for e in events if e["minimumElevationInMeters"])
    return " to ".join(f"{h:,}" for h in dict.fromkeys((heights[0], heights[-1]))) + " m"


def listing(words):
    return " and ".join([", ".join(words[:-1]), words[-1]] if len(words) > 1 else words)


def number(n, word):
    if n == 1:
        return f"1 {word}"
    return f"{n:,} {word}s" if n else f"no {word}s"


def slug(name):
    plain = unicodedata.normalize("NFKD", name.replace("ı", "i")).encode("ascii", "ignore").decode().lower()
    return re.sub("[^a-z]+", "-", plain).strip("-")


def on_map(lon, lat, width, height):
    west, east, south, north = MAP
    (left, top), (right, bottom), (x, y) = mercator(west, north), mercator(east, south), mercator(lon, lat)
    return round((x - left) / (right - left) * width, 1), round((y - top) / (bottom - top) * height, 1)


def overview(sites):
    """The map, with one circle for each mountain. The area of a circle grows with the number of plots."""
    with Image.open(ROOT / "site/relief.jpg") as image:
        width, height = 1200, round(1200 * image.height / image.width)
    parts = [f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg">', f'<image href="../relief.jpg" width="{width}" height="{height}"/>']
    for name, place in SEAS.items():
        x, y = on_map(*place, width, height)
        parts.append(f'<text class="sea" x="{x}" y="{y}" text-anchor="middle">{name}</text>')
    for name, place in TOWNS.items():
        x, y = on_map(*place, width, height)
        parts.append(f'<g class="town"><circle cx="{x}" cy="{y}" r="2.5"/><text class="town" x="{x + 6}" y="{y + 4}">{name}</text></g>')
    for name, events in sites:
        plots = [e for e in events if e["eventType"] == "relevé"]
        used = plots or events
        x, y = on_map(*(sum(float(e[c]) for e in used) / len(used) for c in ("decimalLongitude", "decimalLatitude")), width, height)
        right, down, anchor = LABELS[name]
        circle = f'<circle cx="{x}" cy="{y}" r="{2 * math.sqrt(len(plots)):.1f}"/>' if plots else f'<circle class="single" cx="{x}" cy="{y}" r="4.5"/>'
        title = f"{title_of(name)}: {number(len(plots), 'plot') if plots else 'specimens only'}"
        parts.append(f'<a href="#{slug(title_of(name))}"><title>{title}</title>{circle}<text x="{x + right:.1f}" y="{y + down:.1f}" text-anchor="{anchor}">{title_of(name)}</text></a>')
    return "\n".join(parts + ["</svg>"])


def title_of(name):
    """The one place that belongs to no mountain is on the coast near İzmir."""
    return name or "Doğanbey"


def summary(events, specimens):
    plots = [e for e in events if e["eventType"] == "relevé"]
    collected = number(sum(specimens[e["event_pk"]] for e in events), "specimen")
    if not plots:
        return f"{events[0]['stateProvince']}. No plots, only {collected}, collected {period(events)}."
    who = [SURVEYORS[a] for a, _ in Counter(e["recordedBy_fk"] for e in plots).most_common()]
    return f"{' and '.join(sorted({p for e in plots for p in e['stateProvince'].split('/')}))}. {number(len(plots), 'plot')} at {span(plots)}, recorded {period(plots)} by {listing(who)}. {collected[0].upper() + collected[1:]}."


def figure(photo, plots, media, events, source):
    sure = [events[x["plot"]] for x in plots if x["certainty"] == "high"]
    where = f'<p class="where">{span(sure)}, {day(photo["taken"])}</p>\n' if sure else ""
    reasons = defaultdict(list)
    for x in plots:
        reasons[x["evidence"]].append(x["plot"])
    why = "".join(f"<p>{', '.join(p)}: {escape(reason)}</p>" for reason, p in reasons.items())
    caption = f'<p lang="de">{escape(photo["thesis_caption"])}</p>' if photo["thesis_caption"] else ""
    kind = "frame" + (" slide" if photo["original_file"] else "") + (" upright" if int(photo["height"]) > int(photo["width"]) else "")
    return f"""<li class="photo" id="{photo['photo']}">
<a class="{kind}" href="../photos/{photo['file']}"><img src="{source}" width="{photo['width']}" height="{photo['height']}" loading="lazy" alt="{escape(media['title'])}"><span>{photo['photo']}</span></a>
<h3>{escape(media['title'])}</h3>
{where}{caption}
<details><summary>Reason for the match</summary>{why}</details>
</li>"""


def build(out):
    out = Path(out)
    photos, links = rows("photos/photos.csv"), defaultdict(list)
    for x in rows("photos/plots.csv"):
        links[x["photo"]].append(x)
    media = {m["media_pk"]: m for m in rows("package/media.csv")}
    places = defaultdict(list)
    for e in rows("package/event.csv"):
        places[e["namedPlace"]].append(e)
    events = {e["fieldNumber"]: e for site in places.values() for e in site if e["eventType"] == "relevé"}
    material = rows("package/material.csv")
    specimens = Counter(m["collectionEvent_fk"] for m in material)
    # in the order of the journey; a site without an exact day comes last
    sites = sorted(places.items(), key=lambda s: min((e["eventDate"] for e in s[1] if len(e["eventDate"]) > 4), default="9"))
    thesis = next(r for r in rows("package/bibliographic-resource.csv") if r["reference_pk"] == "REF-DOERING-2001")

    for folder in ("photos", "preview", "publication", "sites"):
        (out / folder).mkdir(parents=True, exist_ok=True)
    for name in ("style.css", "icon.svg", "relief.jpg"):
        shutil.copy(ROOT / "site" / name, out / name)
    for name in ["photos.csv", "plots.csv", *(p["file"] for p in photos)]:
        shutil.copy(ROOT / "photos" / name, out / "photos" / name)
    for pdf in (A4, A3):
        shutil.copy(pdf, out / "publication" / pdf.name)

    shown = defaultdict(list)
    for p in photos:
        source = f"../photos/{p['file']}"
        if int(p["width"]) > 1000:
            source = f"../preview/{p['file']}"
            preview(ROOT / "photos" / p["file"], out / "preview" / p["file"], 900)
        best = min(links[p["photo"]], key=lambda x: LEVELS.index(x["certainty"]))
        shown[events[best["plot"]]["namedPlace"]].append((LEVELS.index(best["certainty"]), figure(p, links[p["photo"]], media["PHOTO-" + p["photo"]], events, source)))
    width, height = preview(ROOT / f"photos/{COVER}.jpg", out / "preview/cover.jpg", 2400)

    slides = sum(bool(p["original_file"]) for p in photos)
    size = lambda f: f"{f.stat().st_size / 1e6:.0f} MB"
    values = {
        "photos": len(photos), "slides": slides, "prints": {2: "two"}.get(len(photos) - slides, len(photos) - slides),
        "releves": len(events), "specimens": f"{len(material):,}",
        "thesis": escape(thesis["title"]), "archive": escape(thesis["referenceID"]), "a4": size(A4), "a3": size(A3),
        "cover_width": width, "cover_height": height,
        "mountains": sum(any(e["eventType"] == "relevé" for e in site) for site in places.values()), "map": overview(sites),
        "groups": "\n".join(f'<section class="group" id="{slug(title_of(name))}"><h2>{title_of(name)}</h2>\n<p>{escape(summary(site, specimens))}</p>\n'
                            + ('<ul class="table">\n' + "\n".join(f for _, f in sorted(shown[name], key=lambda x: x[0])) + "\n</ul>" if shown[name] else "") + "</section>" for name, site in sites),
    }
    for template, page in (("index.html", "index.html"), ("sites.html", "sites/index.html"), ("moved.html", "photos/index.html")):
        (out / page).write_text(Template((ROOT / "site" / template).read_text(encoding="utf-8")).substitute(values), encoding="utf-8")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else ROOT / "_site")
