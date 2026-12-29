import csv

from pontaurus.pdf import ROOT
from pontaurus.survey import sheets


def test_sheets_belong_together():
    found = sheets()
    for key in ("field_number", "barcode", "gbif_key"):
        assert len({s[key] for s in found}) == len(found)
    for s in found:
        code = s["barcode"].replace(" ", "")
        assert s["url"] == f"https://herbarium.bgbm.org/object/{code}"
        assert s["images"] and all(f"/{code}_" in i for i in s["images"])


def test_sheets_are_of_known_specimens():
    with (ROOT / "docs/gbif-id-mapping.csv").open(encoding="utf-8") as f:
        assert {s["field_number"] for s in sheets()} <= {r["old_catalogNumber"] for r in csv.DictReader(f)}
