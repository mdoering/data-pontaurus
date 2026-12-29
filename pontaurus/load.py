"""Load the thesis tables and appendices into the thesis schema."""
from datetime import date

from pontaurus import appendix, pdf
from pontaurus.db import connect
from pontaurus.pdf import ROOT

MONTHS = {"Jul": 7, "Aug": 8}


def parse_date(text):
    if not text or text == "?":
        return None
    day, month = text.replace(".", ". ").split()
    return date(1999, MONTHS[month], int(day.strip(".")))


def insert(cur, table, row):
    cur.execute(f"INSERT INTO {table} ({', '.join(row)}) VALUES ({', '.join(['%s'] * len(row))})",
                list(row.values()))


def load_table(cur, veg_table, path, pages, count):
    block = None
    for i, number in enumerate(pages):
        page = pdf.read_page(path, number)
        columns = pdf.plot_columns(page, count)
        if i == 0:
            plots = [p for p, _ in columns]
            head = pdf.header(page, columns)
            # 4-2 and 4-3 have no variant box
            box = {p: 0 for p in plots} if veg_table in ("4-2", "4-3") else pdf.variants(path, page, columns)
            for pos, p in enumerate(plots, 1):
                insert(cur, "thesis.plot", dict(
                    plot=p, veg_table=veg_table, box=-1 if box[p] is None else box[p], position=pos,
                    page=number, event_date=parse_date(head[p].get("date")), **head[p]))
        elif [p for p, _ in columns] != plots:
            raise ValueError(f"{veg_table}: plots differ between pages")
        for b, name, cells in pdf.species_rows(page, columns):
            block = b or block  # a block continues on the next page
            clean = name.replace("(transgr.)", "").strip()
            for p, cover in cells.items():
                insert(cur, "thesis.plot_species", dict(
                    plot=p, name=clean, cover=cover.strip("[]"), printed=cover, transgressive=clean != name, block=block,
                    veg_table=veg_table, page=number))


def main():
    with connect() as con, con.cursor() as cur:
        cur.execute((ROOT / "sql" / "02_thesis.sql").read_text())
        for s in appendix.syntaxa():
            insert(cur, "thesis.syntaxon", s)
        for s in appendix.species():
            insert(cur, "thesis.species", s)
        for t in pdf.TABLES:
            load_table(cur, *t)


if __name__ == "__main__":
    main()
