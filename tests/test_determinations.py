import csv
import re
from collections import defaultdict

import pytest

from pontaurus.pdf import ROOT
from pontaurus.survey import determinations, sheets


def test_determinations_are_from_linked_sheets():
    found = determinations()
    assert {d["field_number"] for d in found} <= {s["field_number"] for s in sheets()}
    assert all(d["name"] and d["identified_by"] for d in found)
    assert all(d["date"] is None or re.fullmatch(r"20\d\d(-\d\d){0,2}", d["date"]) for d in found)


@pytest.fixture(scope="module")
def identifications():
    with (ROOT / "package/identification.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_one_accepted_identification(identifications):
    for key in ("occurrence_fk", "materialEntity_fk"):
        accepted = defaultdict(int)
        for r in identifications:
            if r[key]:
                accepted[r[key]] += r["isAcceptedIdentification"] == "true"
        assert set(accepted.values()) == {1}


def test_old_and_new_names_are_published(identifications):
    history = {(r["materialEntity_fk"], r["scientificName"], r["dateIdentified"]): r for r in identifications}
    old, new = history["SP-860", "Scorzonera rigida", ""], history["SP-860", "Scorzonera pygmaea", "2019"]
    assert (old["isAcceptedIdentification"], new["isAcceptedIdentification"]) == ("false", "true")
    assert (old["identifiedBy_fk"], new["identifiedBy"]) == ("AG-DOERING", "E. Hatami")
    assert old["occurrence_fk"] == new["occurrence_fk"]
