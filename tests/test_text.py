import pytest

from pontaurus import places
from pontaurus.names import parse


@pytest.mark.parametrize("text, scientific, rank, formula, named", [
    ("Salvia frigida", "Salvia frigida", "species", "A", []),
    ("Thymus sipyleus subsp. sipyleus var. sipyleus", "Thymus sipyleus subsp. sipyleus var. sipyleus", "variety", "A", []),
    ("Erodium cedrorum s.l.", "Erodium cedrorum", "species", "A", []),
    ("Poa bulbosa agg.", "Poa bulbosa", "species", "A", []),
    ("Centaurea virgata ?A?", "Centaurea virgata", "species", "A", []),
    ("Centaurea virgata “A”", "Centaurea virgata", "species", "A", []),
    ("Allium spec.", "Allium", "genus", "A sp.", []),
    ("Poaceae spec.", "Poaceae", "family", "A sp.", []),
    ("Festuca subgenus Leucopoda spec.", "Festuca", "genus", "A sp.", []),
    ("Astragalus spec. subsp. 2", "Astragalus", "genus", "A sp.", []),
    ("Medicago x varia", "Medicago × varia", "species", "A", []),
    ("Allium cf. scorodoprasum subsp. rotundum", "Allium", "genus", "A cf.", ["Allium scorodoprasum subsp. rotundum"]),
    ("Silene caryophylloides subsp. cf. masmenaea", "Silene caryophylloides", "species", "A cf.",
     ["Silene caryophylloides subsp. masmenaea"]),
    ("Sideritis aff. phlomoides", "Sideritis", "genus", "A aff.", ["Sideritis phlomoides"]),
    ("Silene cf. marschallii s.l.", "Silene", "genus", "A cf.", ["Silene marschallii"]),
    ("Muscari cf. neglectum / armeniacum / bourgaei", "Muscari", "genus", "A or B or C",
     ["Muscari neglectum", "Muscari armeniacum", "Muscari bourgaei"]),
    ("noch unbestimmt !!!", "Tracheophyta", "phylum", "A", []),
    ("Stylidium pilosum", "Poaceae", "family", "A sp.", []),
])
def test_names(text, scientific, rank, formula, named):
    n = parse(text)
    assert (n.scientific, n.rank, n.formula, n.named) == (scientific, rank, formula, named)


def test_name_parts():
    assert parse("Thymus sipyleus subsp. sipyleus var. davisianus").parts == ("Thymus", "sipyleus", "davisianus")
    assert parse("Medicago x varia").parts == ("Medicago", "varia", None)
    assert parse("Poaceae spec.").parts == (None, None, None)


@pytest.mark.parametrize("text, fixed", [
    ("Aladaglari, N of Karayalak (below Yalak Bogazý), 2120m", "Aladaglari, N of Karayalak (below Yalak Bogazı), 2120m"),
    ("Area between the Þubasý Yayla", "Area between the Şubası Yayla"),
    ("Ye¼il Göl", "Yeşil Göl"),
    ("Ïzmir", "İzmir"),
    ("Büyük Geyik Dagi, 22002400m", "Büyük Geyik Dagi, 2200-2400m"),
    ("Büyük Geyik Dagi, 2000m", "Büyük Geyik Dagi, 2000m"),
    ("Aladaglari, northern part (?Black Aladaglari?)", 'Aladaglari, northern part ("Black Aladaglari")'),
    ("above MeydanN 37°24?32?? O 34°33?70??, 2620m", "above Meydan N 37°24´32´´ O 34°33´70´´, 2620m"),
    ("Çoruh valley NE ?spir", "Çoruh valley NE İspir"),
    ("Uçarsu waterfall, m", "Uçarsu waterfall"),
    ("  ", None),
])
def test_repair(text, fixed):
    assert places.repair(text) == fixed


@pytest.mark.parametrize("text, lat, lon", [
    ("Lat.37°26´09´´N, long.34°34´85´´E, 2360m", 37.43483, 34.58083),
    ("Lat.37°03´N, long.028°48´E, 2100m", 37.05, 28.8),
    ("2200m. N37°03 26, O28°48 85", 37.05433, 28.81417),
    ("N37°24´67´´, O34°33´23´´, 2620m", 37.41117, 34.55383),
])
def test_coordinates(text, lat, lon):
    assert places.coordinates(text)[:2] == (lat, lon)


def test_no_coordinates():
    assert places.coordinates("Sandras Dagi above Agla, 2200m") is None


def test_header_values():
    assert [places.aspect(x) for x in ("O", "NO", "NWN", "SWS", "E", "S", "-", "?", None)] == \
        ["E", "NE", "NNW", "SSW", "E", "S", None, None, None]
    assert places.elevation("1900-2100") == (1900, 2100)
    assert places.elevation("~ 1800") == (1800, 1800)
    assert places.elevation("?") == (None, None)
    assert [places.number(x) for x in ("0,5", "0-2", "S", "", "25")] == ["0.5", "0-2", None, None, "25"]
