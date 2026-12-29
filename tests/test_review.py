import csv

import pytest

from pontaurus import review
from pontaurus.checks import constancy


@pytest.fixture
def lists(tmp_path, monkeypatch):
    monkeypatch.setattr(review, "DIR", tmp_path)

    def write(decision):
        with (tmp_path / "cover.csv").open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["plot", "thesis_name", "db_cover", "thesis_cover", "proposal", "decision"])
            w.writerow(["D1", "Salvia frigida", "a", "+", "+", decision])
    return write


def test_open_decisions_stop_the_build(lists):
    lists("")
    with pytest.raises(SystemExit, match="cover.csv line 2: no decision"):
        review.decisions("cover")


def test_unknown_decisions_stop_the_build(lists):
    lists("maybe")
    with pytest.raises(SystemExit, match="'maybe' is not ok"):
        review.decisions("cover")


@pytest.mark.parametrize("given, taken", [("ok", "+"), ("1m", "1m")])
def test_decisions(lists, given, taken):
    lists(given)
    assert review.decisions("cover") == {("D1", "Salvia frigida"): {"decision": taken}}


def test_accept_keeps_decisions(lists):
    lists("1m")
    review.accept("cover")
    assert review.read("cover")[0]["decision"] == "1m"
    lists("")
    review.accept("cover")
    assert review.read("cover")[0]["decision"] == "ok"


def test_constancy_classes():
    assert [constancy(n, 10) for n in (0, 1, 2, 3, 4, 5, 6, 8, 9, 10)] == [".", "r", "I", "II", "II", "III", "III", "IV", "V", "V"]
    assert constancy(1, 2) == "III"
