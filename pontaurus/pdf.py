"""Positional reading of the vegetation tables in the thesis PDFs.

The PDFs hold real text, so nothing is OCRed. Every value is assigned to the plot whose
column centre is nearest; a value too far from any column raises an error.
"""
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parent.parent
A4 = ROOT / "publication" / "PonTaurusDIN_A4scr.pdf"
A3 = ROOT / "publication" / "PonTaurusDIN_A3scr.pdf"

COVER = {"r", "+", "1", "1m", "2a", "2b", "3", "4", "5"}
PLOT = re.compile(r"[DMG]\d{2,3}")

# table, file, pages, number of plots
TABLES = [
    ("4-1", A4, (44, 45), 24),
    ("4-2", A4, (48,), 10),
    ("4-3", A4, (50, 51), 7),
    ("4-4", A4, (53, 54), 7),
    ("4-5", A3, (1, 2, 3), 39),
    ("4-6", A3, (4, 5, 6), 49),
]

HEADER_ROWS = [
    ("locality", "Lokalität"),
    ("date", "Datum"),
    ("altitude", "Höhe"),
    ("exposition", "Exposition"),
    ("inclination", "Inklination"),
    ("cover_vegetation", "Deckung der Vegetation"),
    ("cover_stones", "Deckung der Steine"),
    ("cover_boulders", "Deckung der Blöcke"),
    ("size", "Flächengröße"),
    ("species_count", "Artenzahl"),
]


@dataclass
class Word:
    text: str
    x0: float
    x1: float
    top: float
    bottom: float
    upright: bool

    @property
    def cx(self):
        return (self.x0 + self.x1) / 2

    @property
    def cy(self):
        return (self.top + self.bottom) / 2


@dataclass
class Row:
    y: float
    words: list = field(default_factory=list)


@dataclass
class Page:
    number: int
    width: float
    height: float
    upright: list
    rotated: list


def rotated_words(chars, gap=1.5):
    """Words written bottom to top: group characters by column, then read upwards."""
    columns = defaultdict(list)
    for c in chars:
        for key in columns:
            if abs(key - c["x0"]) < 2:
                columns[key].append(c)
                break
        else:
            columns[c["x0"]].append(c)
    words = []
    for cs in columns.values():
        cs.sort(key=lambda c: -c["bottom"])
        run = []
        for c in cs:
            if run and (c["text"].isspace() or run[-1]["top"] - c["bottom"] > gap):
                words.append(run)
                run = []
            if not c["text"].isspace():
                run.append(c)
        if run:
            words.append(run)
    return [
        Word("".join(c["text"] for c in w), min(c["x0"] for c in w), max(c["x1"] for c in w),
             min(c["top"] for c in w), max(c["bottom"] for c in w), False)
        for w in words
    ]


def read_page(path, number):
    with pdfplumber.open(path) as pdf:
        p = pdf.pages[number - 1]
        up = p.filter(lambda o: o["object_type"] != "char" or o["upright"])
        words = [Word(w["text"], w["x0"], w["x1"], w["top"], w["bottom"], True)
                 for w in up.extract_words(x_tolerance=1.5, y_tolerance=2)]
        rot = rotated_words([c for c in p.chars if not c["upright"]])
        return Page(number, p.width, p.height, words, rot)


def rows(words, tolerance=2.2):
    out = []
    for w in sorted(words, key=lambda w: w.bottom):
        if out and abs(out[-1].y - w.bottom) < tolerance:
            out[-1].words.append(w)
        else:
            out.append(Row(w.bottom, [w]))
    for r in out:
        r.words.sort(key=lambda w: w.x0)
    return out


def plot_columns(page, expected):
    """[(plot number, x centre)] for the table on this page."""
    for r in rows(page.upright):
        hits = [w for w in r.words if PLOT.fullmatch(w.text)]
        if len(hits) == expected:
            return [(w.text, w.cx) for w in hits]
    hits = sorted((w for w in page.rotated if PLOT.fullmatch(w.text)), key=lambda w: w.x0)
    if len(hits) == expected:
        return [(w.text, w.cx) for w in hits]
    # 4-6: surveyor letter above the number
    letters = numbers = None
    for r in rows(page.upright):
        a = [w for w in r.words if w.text in ("D", "M", "G")]
        b = [w for w in r.words if re.fullmatch(r"\d{3}", w.text)]
        letters = letters or (a if len(a) == expected else None)
        numbers = numbers or (b if len(b) == expected else None)
    if letters and numbers:
        return [(a.text + b.text, b.cx) for a, b in zip(letters, numbers)]
    raise ValueError(f"page {page.number}: no row with {expected} plot numbers")


def assign(words, columns):
    """{plot: [words]} by nearest column, refusing words between or outside columns."""
    pitch = min(b[1] - a[1] for a, b in zip(columns, columns[1:]))
    out = defaultdict(list)
    for w in words:
        plot, cx = min(columns, key=lambda c: abs(c[1] - w.cx))
        if abs(cx - w.cx) > pitch * 0.55:
            raise ValueError(f"'{w.text}' at x={w.cx:.0f} is not in a plot column")
        out[plot].append(w)
    return out


def species_rows(page, columns):
    """(block, name, {plot: printed cover}) for every species row; empty cells ('.') are left out.

    One value in 4-6 is printed in brackets, '[1m]'; it is returned as printed.
    """
    left = columns[0][1] - (columns[1][1] - columns[0][1]) * 0.6
    block, out = None, []
    started = False
    for r in rows(page.upright):
        label = " ".join(w.text for w in r.words if w.x1 < left)
        values = [w for w in r.words if w.x1 >= left]
        known = [w.text == "." or w.text.strip("[]") in COVER for w in values]
        if started and len(values) == len(columns) and "." in {w.text for w in values} and not all(known):
            raise ValueError(f"page {page.number}: unknown symbol in '{label}'")
        if values and label and all(known):
            if len(values) != len(columns):
                if started:
                    raise ValueError(f"page {page.number}: '{label}' has {len(values)} values")
                continue
            started = True
            cells = assign(values, columns)
            out.append((block, label, {p: ws[0].text for p, ws in cells.items() if ws[0].text != "."}))
        elif label and not values and r.words[0].x0 > min(w.x0 for w in page.upright) + 3:
            block = label
    return out


def boxes(path, number):
    """Vertical rules of the variant boxes: the topmost group of short vertical lines."""
    with pdfplumber.open(path) as pdf:
        lines = [l for l in pdf.pages[number - 1].lines if abs(l["x0"] - l["x1"]) < 1]
    top = min(l["top"] for l in lines)
    return sorted({round(l["x0"], 1) for l in lines if abs(l["top"] - top) < 2})


def header(page, columns):
    """{plot: {field: verbatim value}} from the rows above the species list."""
    left = columns[0][1] - (columns[1][1] - columns[0][1]) * 0.6
    labels, last = {}, None
    for r in rows(page.upright):
        label = " ".join(w.text for w in r.words if w.x1 < left)
        for name, start in HEADER_ROWS:
            if label.startswith(start) and name not in labels:
                labels[name] = r.y - 3
                last = r.y
        if "species_count" in labels:
            break
    order = sorted(labels.items(), key=lambda kv: kv[1])
    edges = [(a[1] + b[1]) / 2 for a, b in zip(order, order[1:])]
    first = order[0][1] - 12 if not page.rotated else order[0][1] - 30
    out = {p: defaultdict(list) for p, _ in columns}
    skip = [r.y for r in rows(page.upright)
            if r.words[0].text == "Variante" or
            sum(bool(re.fullmatch(r"[DMG]?\d{2,3}|[DMG]", w.text)) for w in r.words) == len(columns)
            and r.y < order[0][1]]
    words = [w for w in page.upright + page.rotated
             if first < w.cy < last + 1 and w.x0 >= left and not PLOT.fullmatch(w.text)
             and not (w.upright and any(abs(w.bottom - y) < 4 for y in skip))]
    for plot, ws in assign(merge(words, columns), columns).items():
        for w in sorted(ws, key=lambda w: (w.cy, w.x0) if w.upright else (-w.cy, w.x0)):
            fields = [order[sum(w.cy > e for e in edges)][0]]
            near = [i for i, e in enumerate(edges) if abs(w.cy - e) < 1]
            if w.text == "?" and near:  # one '?' printed across two rows
                fields = [order[near[0]][0], order[near[0] + 1][0]]
            for f in fields:
                out[plot][f].append(w)
    return {p: {f: join(ws) for f, ws in d.items()} for p, d in out.items()}


def merge(words, columns):
    """Join neighbouring words of one cell, such as '01.' 'Aug', before centring them."""
    pitch = min(b[1] - a[1] for a, b in zip(columns, columns[1:]))
    out = [w for w in words if not w.upright]
    for r in rows([w for w in words if w.upright]):
        run = None
        for w in r.words:
            if run and w.x0 - run.x1 < 3.2 and w.x1 - run.x0 < pitch * 1.05 and not w.text[0].isdigit():
                run = Word(run.text + " " + w.text, run.x0, w.x1, run.top, w.bottom, True)
                out[-1] = run
            else:
                run = w
                out.append(run)
    return out


def join(ws):
    text = " ".join(w.text for w in ws)
    return text.replace("- ", "") if re.search(r"\w- \w", text) else text


def variants(path, page, columns):
    """{plot: box index}, or None for plots outside every box."""
    edges = boxes(path, page.number)
    out = {}
    for plot, cx in columns:
        i = sum(cx > e for e in edges) - 1
        out[plot] = i if 0 <= i < len(edges) - 1 else None
    return out
