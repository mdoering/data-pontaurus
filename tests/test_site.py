import csv
import re

import pytest

from pontaurus.pdf import ROOT
from pontaurus.site import build

ADDRESS = "https://mdoering.github.io/data-pontaurus/"


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build(out)
    return out


@pytest.fixture(scope="module")
def media():
    with (ROOT / "package/media.csv").open(encoding="utf-8", newline="") as f:
        return [m for m in csv.DictReader(f) if m["media_pk"].startswith("PHOTO-")]


def test_site_has_the_original_of_every_photo_in_the_package(site, media):
    assert len(media) == 52
    for m in media:
        assert m["accessURI"].startswith(ADDRESS + "photos/")
        path = m["accessURI"].removeprefix(ADDRESS)
        assert (site / path).read_bytes() == (ROOT / path).read_bytes(), path


def test_photo_page_has_the_place_each_photo_links_to(site, media):
    page = (site / "photos/index.html").read_text(encoding="utf-8")
    for m in media:
        address, place = m["furtherInformationURL"].split("#")
        assert address == ADDRESS + "photos/"
        assert page.count(f'id="{place}"') == 1
        assert f"<h3>{m['title']}</h3>" in page


def test_links_inside_the_site_work(site):
    for page in ("index.html", "photos/index.html"):
        text = (site / page).read_text(encoding="utf-8")
        assert "$" not in text
        for link in re.findall(r'(?:href|src)="([^"]+)"', text):
            if not link.startswith("https://"):
                target = (site / page).parent / link
                assert (target / "index.html" if target.is_dir() else target).is_file(), f"{page}: {link}"
