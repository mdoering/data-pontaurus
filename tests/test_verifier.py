import pytest

from pontaurus.survey import verifier


@pytest.mark.parametrize("number, name, confirmed_by, agent", [
    ("447", "Aethionema cordatum", "Parolly", "AG-PAROLLY"),
    ("1096", "Dactylis spec.", "H.Scholz", "AG-SCHOLZ"),
    ("718", "Poa cf. diversifolia", "H.Scholz", None),  # "von scholz nicht bestimmt !"
    ("1322", "Stylidium pilosum", "H.Scholz", None),
    ("1322x122", "noch unbestimmt !!!", "Parolly", None),  # nothing to verify
])
def test_verifier(number, name, confirmed_by, agent):
    assert verifier(number, name, confirmed_by) == agent
