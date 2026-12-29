"""Check the extracted tables against figures the thesis prints elsewhere: python -m pontaurus.checks

- species number in each plot header (Artenzahl)
- constancy classes of table 4-7, recomputed from the plots
"""
import re
from collections import Counter

import pdfplumber

from pontaurus.db import connect
from pontaurus.pdf import A4

PAGES = range(82, 90)
CLASSES = r"(?:r|I{1,3}|IV|V|xx?|\.)"
ROW = re.compile(rf"^(\S.*?)((?:\s+{CLASSES}){{12}})$")
# column of table 4-7: vegetation table and box; columns 7 and 8 are other authors' data
COLUMNS = {"1a": ("4-1", 2), "1b": ("4-1", 0), "1c": ("4-1", 1), "1d": ("4-1", 3), "2": ("4-2", 0), "3": ("4-4", 0),
           "4": ("4-5", 0), "5a": ("4-6", 1), "5b": ("4-6", 2), "6": ("4-3", 0)}


def constancy(n, plots):
    share = n / plots
    if n == 0:
        return "."
    if n == 1 and share < 0.2:
        return "r"
    return ["I", "II", "III", "IV", "V"][min(4, max(0, -int(-share * 100 // 20) - 1))]


def printed():
    out, counts = {}, None
    with pdfplumber.open(A4) as pdf:
        for n in PAGES:
            for line in pdf.pages[n - 1].extract_text().splitlines():
                if line.startswith("Anzahl der Aufnahmen"):
                    counts = dict(zip(COLUMNS, map(int, line.split()[3:13])))
                if m := ROW.match(line.strip()):
                    out[re.sub(r"\s*\(transgr\.\)", "", m[1])] = dict(zip(COLUMNS, m[2].split()))
    return out, counts


def main():
    with connect() as con:
        short = con.execute("""SELECT plot, species_count::int - count(*) FROM thesis.plot JOIN thesis.plot_species USING (plot)
                               GROUP BY plot, species_count HAVING species_count::int <> count(*) ORDER BY 1""").fetchall()
        plots = con.execute("SELECT count(*) FROM thesis.plot").fetchone()[0]
        print(f"species number: {plots - len(short)} of {plots} plots agree; printed minus extracted:", dict(Counter(d for _, d in short)))
        size = {c: con.execute("SELECT count(*) FROM thesis.plot WHERE veg_table = %s AND box = %s", k).fetchone()[0] for c, k in COLUMNS.items()}
        found = {(c, name): n for c, k in COLUMNS.items() for name, n in con.execute(
            "SELECT name, count(*) FROM thesis.plot_species s JOIN thesis.plot p USING (plot) WHERE p.veg_table = %s AND box = %s GROUP BY 1", k)}
    table, counts = printed()
    print("plots per column:", ", ".join(f"{c} {size[c]}" + ("" if size[c] == counts[c] else f" (printed {counts[c]})") for c in COLUMNS))
    good, bad = 0, []
    for name, row in table.items():
        for c, value in row.items():
            n = found.get((c, name), 0)
            mine = constancy(n, size[c])
            if mine == value:
                good += 1
            else:
                bad.append((c, name, value, mine, f"{n}/{size[c]}"))
    print(f"constancy: {len(table)} species, {good} of {good + len(bad)} cells agree ({sum(v != '.' for r in table.values() for v in r.values())} not empty)")
    for b in bad:
        print("  column %-3s %-60s printed %-4s recomputed %-4s %s" % b)


if __name__ == "__main__":
    main()
