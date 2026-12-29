"""Match DB records to printed values, plot by plot, for the plots in both sources.

1. same taxon name
2. renamed taxon: a DB name and a printed name of the same genus that are both unmatched in
   the same plot; the pair that agrees in cover in most plots goes first
3. merged taxon: a DB name left over, whose renamed form is already printed for that plot
4. moved taxon: names of two genera that are left over in the same plots, always with the same cover
What is left is only in one of the two sources.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from pontaurus.db import connect

EMPTY = "."  # an empty cell of a D table, not an observation


@dataclass
class Cell:
    plot: str
    thesis_name: str | None
    printed: str | None
    records: list = field(default_factory=list)  # (observation_id, db name, cover)

    @property
    def covers(self):
        return sorted((r[2] for r in self.records), key=ORDER.index)


ORDER = ["a", "r", "+", "1", "1m", "2a", "2b", "3", "4", "5"]


def genus(name):
    return name.split()[0]


def fetch():
    db, printed = defaultdict(lambda: defaultdict(list)), defaultdict(dict)
    with connect() as con:
        for plot, oid, name, cover in con.execute("""
                SELECT l.locality_abrev, o.observation_id, trim(t.name_excl_authors), trim(o.cover)
                FROM legacy.observation o
                JOIN legacy.locality l ON l.locality_id = o.locality_fk
                JOIN legacy.taxon t ON t.taxon_id = o.taxon_fk ORDER BY 2"""):
            if cover != EMPTY:
                db[plot][name].append((oid, name, cover))
        for plot, name, cover in con.execute("SELECT plot, name, cover FROM thesis.plot_species"):
            printed[plot][name] = cover
    return db, printed


def pairs(db, printed):
    """Counter of (db name, printed name) unmatched in the same plot, and how often cover agrees."""
    n, same = Counter(), Counter()
    for plot in printed.keys() & db.keys():
        left = [d for d in db[plot] if d not in printed[plot]]
        right = [t for t in printed[plot] if t not in db[plot]]
        for d in left:
            for t in right:
                if genus(d) == genus(t):
                    n[d, t] += 1
                    same[d, t] += printed[plot][t] in {r[2] for r in db[plot][d]}
    return n, same


def moved(cells, omits):
    """{(db name, printed name)} for step 4. `omits`: plots where the thesis counts more species than it prints."""
    left, right = defaultdict(list), defaultdict(list)
    for c in cells:
        if not c.printed:
            left[c.plot].append(c)
        elif not c.records:
            right[c.plot].append(c)
    total = Counter(c.records[0][1] for cs in left.values() for c in cs)
    same = Counter((d.records[0][1], t.thesis_name) for p in left.keys() - omits for d in left[p] for t in right[p]
                   if t.printed in d.covers)
    return {k for k, n in same.items() if n >= 2 and n == total[k[0]]}


def match(db=None, printed=None, omits=frozenset()):
    if db is None:
        db, printed = fetch()
    n, same = pairs(db, printed)
    rank = lambda k: (same[k], same[k] / n[k])
    cells = []
    for plot in sorted(printed.keys() & db.keys()):
        rest = dict(db[plot])
        mine = {t: Cell(plot, t, c, list(rest.pop(t, []))) for t, c in printed[plot].items()}
        options = sorted(((d, t) for d in rest for t, c in mine.items() if (d, t) in n and not c.records),
                         key=rank, reverse=True)
        for d, t in options:
            if d in rest and not mine[t].records:
                mine[t].records += rest.pop(d)
        for d in list(rest):
            known = sorted((k for k in n if k[0] == d and k[1] in mine and same[k] >= 2), key=rank, reverse=True)
            if known:
                mine[known[0][1]].records += rest.pop(d)
        cells += mine.values()
        cells += [Cell(plot, None, None, rs) for rs in rest.values()]
    new = moved(cells, omits)
    empty = {(c.plot, c.thesis_name): c for c in cells if c.printed and not c.records}
    for c in [c for c in cells if not c.printed]:
        for d, t in new:
            if c.records[0][1] == d and (c.plot, t) in empty:
                empty[c.plot, t].records += c.records
                cells.remove(c)
    return cells
