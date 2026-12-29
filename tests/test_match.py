from collections import defaultdict

from pontaurus.match import match


def db(**plots):
    """plot -> [(name, cover)], with running observation ids"""
    out, n = defaultdict(lambda: defaultdict(list)), 0
    for plot, records in plots.items():
        for name, cover in records:
            n += 1
            out[plot][name].append((n, name, cover))
    return out


def result(cells):
    return {(c.plot, c.thesis_name, c.printed, tuple(r[1] for r in c.records)) for c in cells}


def test_same_name_and_leftovers():
    cells = match(db(M1=[("Salvia frigida", "+"), ("Morina persica", "a")]), {"M1": {"Salvia frigida": "+", "Nepeta nuda": "1"}})
    assert result(cells) == {("M1", "Salvia frigida", "+", ("Salvia frigida",)), ("M1", "Nepeta nuda", "1", ()),
                             ("M1", None, None, ("Morina persica",))}


def test_rename_within_genus_prefers_the_pair_with_equal_cover():
    records = [("Galium album", "2a"), ("Galium odoratum", "+")]
    cells = match(db(M1=records, M2=records), {p: {"Galium verum": "2a", "Galium incanum": "+"} for p in ("M1", "M2")})
    assert result(cells) == {(p, t, c, (d,)) for p in ("M1", "M2")
                             for t, c, d in (("Galium verum", "2a", "Galium album"), ("Galium incanum", "+", "Galium odoratum"))}


def test_two_records_printed_as_one():
    printed = {"M1": {"Salvia microstegia": "+"}, "M2": {"Salvia microstegia": "+"}, "M3": {"Salvia microstegia": "1m"}}
    cells = match(db(M1=[("Salvia argentea", "+")], M2=[("Salvia argentea", "+")],
                     M3=[("Salvia microstegia", "+"), ("Salvia argentea", "+")]), printed)
    c = next(c for c in cells if c.plot == "M3")
    assert (c.printed, c.covers) == ("1m", ["+", "+"])


def test_rename_across_genera_needs_every_plot_to_agree():
    printed = {"D1": {"Minuartia meyeri": "1m"}, "D2": {"Minuartia meyeri": "+"}}
    agree = match(db(D1=[("Arenaria serpyllifolia", "1m")], D2=[("Arenaria serpyllifolia", "+")]), printed)
    assert result(agree) == {("D1", "Minuartia meyeri", "1m", ("Arenaria serpyllifolia",)), ("D2", "Minuartia meyeri", "+", ("Arenaria serpyllifolia",))}
    differ = match(db(D1=[("Arenaria serpyllifolia", "1m")], D2=[("Arenaria serpyllifolia", "3")]), printed)
    assert ("D1", None, None, ("Arenaria serpyllifolia",)) in result(differ)
