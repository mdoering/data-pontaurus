"""Write the conflict lists in review/, and read the decisions back.

    python -m pontaurus.review            write or refresh the lists; decisions are kept
    python -m pontaurus.review status     what is still open
    python -m pontaurus.review accept X   accept every open proposal in X.csv ('all' for every list)
"""
import csv
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from pontaurus.db import connect
from pontaurus.match import ORDER, fetch, genus, match
from pontaurus.pdf import ROOT

DIR = Path(os.environ.get("PONTAURUS_REVIEW") or ROOT / "review")
KEYS = {
    "names": ("db_name", "thesis_name"),
    "cover": ("plot", "thesis_name"),
    "merges": ("db_covers",),
    "presence": ("source", "name"),
    "headers": ("field", "plots"),
    "specimens": ("record_name", "specimen_name"),
}
# columns to fill in, with the values allowed besides 'ok' (= take the proposal)
CHOICES = {
    "names": {"decision": {"thesis", "db"}, "decision_other_plots": {"thesis", "db"}},
    "cover": {"decision": set(ORDER)},
    "merges": {"decision": set(ORDER)},
    "presence": {"decision": {"keep", "drop"}},
    "headers": {"decision": {"thesis", "db"}},
    "specimens": {"decision": {"record", "specimen"}},
}
NOTES = [  # what the thesis says about its names
    ("Acantholimon glumaceum", "Acantholimon lycaonicum", "p. 20: A. glumaceum only found below 2000 m, in Emli Boğazı"),
    ("Acantholimon ulicinum s.l.", "Acantholimon lycaonicum", "p. 21: subsp. lycaonicum is now its own species"),
    ("Bromus tomentellus subsp. tomentellus", "Bromus tomentellus", "table 4-7 and Appendix A have the DB's name"),
    ("Erodium cedrorum", "Erodium cedrorum s.l.", "p. 21: the two subspecies were not kept apart"),
    ("Salvia argentea", "Salvia microstegia", "p. 21: rosettes of both species united under S. microstegia"),
    ("Scutellaria orientalis", "Scutellaria orientalis subsp. pinnatifida", "p. 22: all vouchers keyed out as subsp. pinnatifida"),
    ("Thymus sipyleus", "Thymus sipyleus subsp. sipyleus var. sipyleus", "the text on p. 45 still says var. davisianus"),
]
DB_IS_RIGHT = {("Bromus tomentellus subsp. tomentellus", "Bromus tomentellus")}
UNNAMED = re.compile(r"unbestimmt|spec\.|s\.l\.|cf\.")


def note(db, thesis):
    if genus(db) != genus(thesis):
        return "other genus; paired because both are left over in the same plots with the same cover"
    return next((n for d, t, n in NOTES if db.startswith(d) and thesis == t), "")


def merged(covers):
    return "/".join(covers)


def highest(covers):
    return max(covers, key=ORDER.index)


def name_rows(cells, db, printed):
    plots, agree = defaultdict(list), Counter()
    for c in cells:
        if c.printed:
            for _, name, cover in c.records:
                if name != c.thesis_name:
                    plots[name, c.thesis_name].append(c.plot)
                    agree[name, c.thesis_name] += cover == c.printed
    other = Counter(n for p in db.keys() - printed.keys() for n in db[p])
    asked = set()  # names outside the thesis tables are decided once per DB name
    for (d, t), ps in sorted(plots.items(), key=lambda kv: (kv[0][0], -len(kv[1]))):
        ask = other[d] and d not in asked
        asked.add(d)
        yield dict(db_name=d, thesis_name=t, records=len(ps), same_cover=agree[d, t],
                   plots=" ".join(ps[:12]) + (" ..." if len(ps) > 12 else ""), note=note(d, t),
                   proposal="db" if (d, t) in DB_IS_RIGHT else "thesis", decision="", records_in_other_plots=other[d] if ask else "",
                   proposal_other_plots="db" if ask else "", decision_other_plots="" if ask else "-")


def cover_rows(cells):
    for c in cells:
        if c.printed and len(c.records) == 1 and c.covers[0] != c.printed:
            yield dict(plot=c.plot, thesis_name=c.thesis_name, db_name=c.records[0][1], db_cover=c.covers[0],
                       thesis_cover=c.printed, proposal=c.printed, decision="")


def merge_rows(cells, db, printed):
    seen, open_ = defaultdict(Counter), Counter()
    for c in cells:
        if c.printed and len(c.records) > 1:
            seen[merged(c.covers)][c.printed] += 1
        elif not c.printed and len(c.records) > 1:
            open_[merged(c.covers)] += 1
    for p in db.keys() - printed.keys():
        for rs in db[p].values():
            if len(rs) > 1:
                open_[merged(sorted((r[2] for r in rs), key=ORDER.index))] += 1
    for k in sorted(seen.keys() | open_.keys(), key=lambda k: (-open_[k], k)):
        best = seen[k].most_common(1)[0][0] if seen[k] else highest(k.split("/"))
        yield dict(db_covers=k, printed_as=", ".join(f"{c} ({n}x)" for c, n in seen[k].most_common()),
                   records_to_merge=open_[k], reason="as printed" if seen[k] else "highest value",
                   proposal=best, decision="" if open_[k] else "-")


def presence_rows(cells, omits, listed):
    groups = defaultdict(list)
    for c in cells:
        if not c.records:
            groups["thesis", c.thesis_name].append((c.plot, c.printed))
        elif not c.printed:
            groups["db", c.records[0][1]].append((c.plot, merged(c.covers)))
    for (source, name), found in sorted(groups.items(), key=lambda kv: (kv[0][0], -len(kv[1]), kv[0][1])):
        notes = []
        if source == "db":
            if name == "Allium tauricola":
                notes.append("table 4-7 counts it, so table 4-1 left it out by mistake")
            elif n := sum(p in omits for p, _ in found):
                notes.append(f"in {n} of these plots the thesis counts more species than it prints")
            if name not in listed:
                notes.append("not in the species list of the thesis (Appendix A) at all")
        yield dict(source=source, name=name, records=len(found), plots=", ".join(f"{p} ({c})" for p, c in found),
                   note="; ".join(notes),
                   proposal="keep", decision="")


def header_rows(con):
    q = """SELECT f, string_agg(plot, ' ' ORDER BY plot), db, thesis FROM (
        SELECT t.plot, x.* FROM thesis.plot t JOIN legacy.locality l ON l.locality_abrev = t.plot
        JOIN thesis.community c USING (veg_table, box), LATERAL (VALUES
          ('altitude', l.altitude, t.altitude), ('exposition', l.exposition, t.exposition),
          ('inclination', replace(l.inclination, ',', '.'), replace(t.inclination, ',', '.')),
          ('cover_vegetation', l.cover_vegetation, t.cover_vegetation), ('cover_stones', l.cover_stones, t.cover_stones),
          ('cover_boulders', l.cover_boulders, t.cover_boulders), ('size', l.size, t.size)) x(f, db, thesis)
        WHERE x.db IS NOT NULL AND x.thesis ~ '[0-9A-Z]' AND x.db <> x.thesis) y
        GROUP BY f, db, thesis, CASE WHEN f <> 'exposition' THEN plot END ORDER BY 1, 2"""
    for f, plots, d, t in con.execute(q):
        yield dict(field=f, plots=plots, db_value=d, thesis_value=t, proposal="thesis", decision="")
    q = """SELECT string_agg(plot, ' ' ORDER BY plot), l.phytosociety, c.community || coalesce(', ' || c.variant, '')
        || CASE WHEN c.fragment THEN ' (fragment)' ELSE '' END FROM thesis.plot t
        JOIN thesis.community c USING (veg_table, box) JOIN legacy.locality l ON l.locality_abrev = t.plot
        WHERE l.phytosociety IS NOT NULL GROUP BY 2, 3 ORDER BY 2"""
    same = {("Kobresia", "Kobresia"), ("Hypericum kotschyanum", "Hyperico"), ("Sesleria", "Sesleria"),
            ("Marrubium heterodon", "Marrubium heterodon"), ("Marrubium cephalatum", "Marrubium cephalanthum")}
    for plots, d, t in con.execute(q):
        if not any(d.startswith(a) and t.startswith(b) for a, b in same):
            yield dict(field="community", plots=plots, db_value=d, thesis_value=t, proposal="thesis", decision="")


def specimen_rows(con, cells):
    printed = {r[0]: c.thesis_name for c in cells if c.printed for r in c.records}
    q = """SELECT trim(rt.name_excl_authors), trim(st.name_excl_authors), trim(s.field_number), o.observation_id
        FROM legacy.observation o JOIN legacy.specimen s ON s.specimen_id = o.specimen_fk
        JOIN legacy.taxon rt ON rt.taxon_id = o.taxon_fk JOIN legacy.taxon st ON st.taxon_id = s.taxon_fk
        WHERE o.taxon_fk <> s.taxon_fk ORDER BY 1, 2, s.specimen_id"""
    groups = defaultdict(list)
    for r, s, number, oid in con.execute(q):
        groups[r, s].append((number, printed.get(oid)))
    for (r, s), found in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        names = Counter(p for _, p in found if p)
        if UNNAMED.search(s) or r.startswith(s):
            reason, p = "the specimen's name is less precise", "record"
        elif names:
            reason, p = "the thesis does not print the specimen's name", "record"
        else:
            reason, p = "two determinations, not in the thesis tables", "specimen"
        yield dict(record_name=r, specimen_name=s, records=len(found),
                   specimens=" ".join(dict.fromkeys(n for n, _ in found)),
                   printed_as=", ".join(f"{t} ({n}x)" for t, n in names.items()), reason=reason,
                   proposal=p, decision="")


def read(name):
    path = DIR / f"{name}.csv"
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(name, rows):
    DIR.mkdir(exist_ok=True)
    with (DIR / f"{name}.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def omitting(con):
    """Plots where the thesis counts more species than it prints."""
    return {p for p, in con.execute("""SELECT p.plot FROM thesis.plot p JOIN thesis.plot_species USING (plot)
        GROUP BY p.plot, p.species_count HAVING p.species_count::int > count(*)""")}


def refresh():
    db, printed = fetch()
    with connect() as con:
        omits = omitting(con)
        cells = match(db, printed, omits)
        lists = {
            "names": list(name_rows(cells, db, printed)), "cover": list(cover_rows(cells)),
            "merges": list(merge_rows(cells, db, printed)), "presence": list(presence_rows(cells, omits, {n for n, in con.execute("SELECT name FROM thesis.species")})),
            "headers": list(header_rows(con)), "specimens": list(specimen_rows(con, cells)),
        }
    for name, rows in lists.items():
        kept = {tuple(r[k] for k in KEYS[name]): r for r in read(name)}
        for r in rows:
            old = kept.get(tuple(str(r[k]) for k in KEYS[name]))
            for col in CHOICES[name]:
                if old and r[col] == "" and old.get(col):
                    r[col] = old[col]
        write(name, rows)


def open_rows(name):
    return [(r, c) for r in read(name) for c in CHOICES[name] if not r[c].strip()]


def decisions(name):
    """{key: {column: value}} with 'ok' replaced by the proposal. Fails on open or invalid rows."""
    out = {}
    for i, r in enumerate(read(name), 2):
        got = {}
        for col, allowed in CHOICES[name].items():
            v = r[col].strip()
            if v == "ok":
                v = r[col.replace("decision", "proposal")]
            elif not v:
                raise SystemExit(f"review/{name}.csv line {i}: no {col} yet. See 'python -m pontaurus.review status'.")
            elif v != "-" and v not in allowed:
                raise SystemExit(f"review/{name}.csv line {i}: '{v}' is not ok or one of {sorted(allowed)}")
            got[col] = v
        out[tuple(r[k] for k in KEYS[name])] = got
    return out


def accept(name):
    rows = read(name)
    for r in rows:
        for c in CHOICES[name]:
            r[c] = r[c].strip() or "ok"
    write(name, rows)


def main(args):
    if args[:1] == ["accept"]:
        for n in KEYS if args[1:] == ["all"] else args[1:]:
            accept(n)
    elif args[:1] != ["status"]:
        refresh()
    for n in KEYS:
        rows = read(n)
        print(f"{n + '.csv':15} {len(rows):4} rows, {len(open_rows(n)):4} open decisions")


if __name__ == "__main__":
    main(sys.argv[1:])
