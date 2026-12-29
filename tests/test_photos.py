import csv
import hashlib
from collections import defaultdict

from PIL import Image

from pontaurus.pdf import ROOT
from pontaurus.survey import photo_plots, photos

FOLDER = ROOT / "photos"


def table(name):
    with (ROOT / f"package/{name}.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_list_and_folder_hold_the_same_images():
    listed = photos()
    assert len({p["photo"] for p in listed}) == len(listed)
    assert {p["file"] for p in listed} == {f.name for f in FOLDER.glob("*.jpg")}
    for p in listed:
        assert hashlib.sha256((FOLDER / p["file"]).read_bytes()).hexdigest() == p["sha256"], p["file"]


def test_slides_are_the_full_scans():
    for p in photos():
        with Image.open(FOLDER / p["file"]) as image:
            assert image.size == (int(p["width"]), int(p["height"])), p["file"]
        if p["original_file"]:
            assert sorted(image.size) == [2250, 3350], p["file"]


def test_every_photo_has_a_plot_and_a_reason():
    links = photo_plots()
    assert {x["photo"] for x in links} == {p["photo"] for p in photos()}
    assert len({(x["photo"], x["plot"]) for x in links}) == len(links)
    for x in links:
        assert x["certainty"] in ("high", "medium", "low") and x["evidence"], x


def test_exact_date_only_for_a_sure_match():
    sure = {x["photo"] for x in photo_plots() if x["certainty"] == "high"}
    for p in photos():
        assert (len(p["taken"]) == 10) == (p["photo"] in sure), p["photo"]


def test_package_links_the_photos_and_says_how_sure():
    media = {m["media_pk"]: m for m in table("media")}
    linked = defaultdict(set)
    for x in table("event-media"):
        linked[x["media_fk"]].add(x["event_fk"])
    expected = defaultdict(dict)
    for x in photo_plots():
        expected["PHOTO-" + x["photo"]]["PonTaurus:" + x["plot"]] = x
    assert linked == {k: set(v) for k, v in expected.items()}
    assert set().union(*linked.values()) <= {e["event_pk"] for e in table("event")}
    word = {"high": "Relevé", "medium": "Probably relevé", "low": "Possibly relevé"}
    for pk, plots in expected.items():
        best = min((x["certainty"] for x in plots.values()), key=list(word).index)
        assert media[pk]["title"].startswith(word[best]), media[pk]["title"]
        assert media[pk]["accessURI"].startswith("https://raw.githubusercontent.com/mdoering/data-pontaurus/main/photos/")
        for x in plots.values():
            assert f"{x['plot']} {x['certainty']}" in media[pk]["comments"]
