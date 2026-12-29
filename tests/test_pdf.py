"""Table 4-2 against cells read by eye from page 38 of the thesis (page 48 of the PDF)."""
import pytest

from pontaurus import pdf

PLOTS = "M79 M78 M77 G302 M84 G297 G298 G299 G300 G301".split()


@pytest.fixture(scope="module")
def page():
    return pdf.read_page(pdf.A4, 48)


@pytest.fixture(scope="module")
def columns(page):
    return pdf.plot_columns(page, 10)


def test_plots(columns):
    assert [plot for plot, _ in columns] == PLOTS


@pytest.mark.parametrize("name, cells", [
    ("Sesleria phleoides", "2a 2a 2a 2a 2b 2b 2b 2a 1 1m"),
    ("Silene nuncupanda", "1 + . . . 2a 1 1 + +"),
    ("Galium cilicicum (transgr.)", "2a 2a 1m + . 1 . . + ."),
    ("Myosotis alpestris subsp. alpestris", "1 + 1 . . . . . . ."),
])
def test_species(page, columns, name, cells):
    row = {label: values for _, label, values in pdf.species_rows(page, columns)}[name]
    assert [row.get(p, ".") for p in PLOTS] == cells.split()


def test_header(page, columns):
    h = pdf.header(page, columns)
    assert (h["M79"]["locality"], h["M79"]["altitude"], h["M79"]["inclination"], h["M79"]["species_count"]) == ("Kara Göl", "2750", "31", "25")
    assert (h["G301"]["exposition"], h["G301"]["cover_vegetation"], h["G301"]["cover_stones"], h["G301"]["date"]) == ("NE", "15", "?", "?")
    assert (h["M84"]["cover_stones"], h["M84"]["cover_boulders"], h["M84"]["size"]) == ("10", "35", "30")
