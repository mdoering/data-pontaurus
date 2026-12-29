"""Appendix A (species with chorotype, life form, diagnostic value) and C (syntaxa)."""
import re

import pdfplumber

from pontaurus.pdf import A4

SPECIES_PAGES = range(95, 111)
SYNTAXA_PAGES = (115, 116)
NAME_WORDS = {"subsp.", "var.", "cf.", "s.l.", "agg.", "spec.", "x", "×", "“A”", "f.", "aff."}


def words(line):
    """Words as lists of characters, split on spaces and gaps."""
    out, run = [], []
    for c in line["chars"]:
        if c["text"].isspace() or (run and c["x0"] - run[-1]["x1"] > 1.2):
            if run:
                out.append(run)
            run = []
        if not c["text"].isspace():
            run.append(c)
    return out + [run] if run else out


def italic(c):
    return "Italic" in c["fontname"]


def split_name(line):
    """(name, authorship, verbatim line). Small capitals are turned back into lower case."""
    name, author, verbatim = [], [], []
    for w in words(line):
        # an author can follow the epithet without a space ("oculus-christiL.")
        parts, run = [], [w[0]]
        for c in w[1:]:
            if italic(c) != italic(run[-1]) and c["text"].isalpha():
                parts.append(run)
                run = [c]
            else:
                run.append(c)
        parts.append(run)
        for p in parts:
            raw = "".join(c["text"] for c in p)
            verbatim.append(raw)
            if raw in NAME_WORDS or sum(map(italic, p)) > len(p) / 2:
                name.append(raw)
                if raw in ("subsp.", "var."):
                    author.append(None)
            else:
                author.append("".join(c["text"].lower() if c["size"] < 9 else c["text"] for c in p))
    # authorship of the lowest rank only
    if None in author:
        last = len(author) - author[::-1].index(None)
        author = author[last:]
    text = " ".join(author)
    text = re.sub(r"-\s+", "-", text)
    return " ".join(name), text or None, " ".join(verbatim)


def species():
    out, family, current = [], None, None
    with pdfplumber.open(A4) as pdf:
        for number in SPECIES_PAGES:
            for l in pdf.pages[number - 1].extract_text_lines(x_tolerance=1.5):
                chars = [c for c in l["chars"] if not c["text"].isspace()]
                bold = all("Bold" in c["fontname"] for c in chars)
                size = max(c["size"] for c in chars)
                if bold and round(size) == 12:
                    family = l["text"].strip()
                elif l["x0"] > 120 and round(size) == 9 and current:
                    current["traits"] += " " + l["text"].strip()
                elif l["x0"] < 90 and round(size) == 10 and any(map(italic, chars)):
                    name, author, verbatim = split_name(l)
                    current = dict(family=family, name=name, authorship=author, verbatim=verbatim,
                                   page=number, traits="")
                    out.append(current)
    for s in out:
        traits = re.sub(r"\bder([A-Z]) (?=[a-z])", r"der \1", s.pop("traits").strip().rstrip(" -"))
        parts = [p.strip() for p in traits.split(" - ", 2)]
        s["chorotype"], s["life_form"], s["diagnostic"] = (parts + [None] * 3)[:3]
    return out


def syntaxa():
    """Syntaxa with rank from the indentation; parents are the last less indented line."""
    ranks = {84: "class", 107: "order", 116: "suborder", 130: "alliance", 152: "association"}
    out, path = [], {}
    with pdfplumber.open(A4) as pdf:
        for number in SYNTAXA_PAGES:
            for l in pdf.pages[number - 1].extract_text_lines(x_tolerance=1.5):
                size = round(max(c["size"] for c in l["chars"] if not c["text"].isspace()))
                x = round(l["x0"])
                text = l["text"].strip()
                if size != 12 or x not in ranks or text.startswith("Eine alphabetische"):
                    continue
                path = {k: v for k, v in path.items() if k < x}
                m = re.match(r"(.+?)(?: (?=\(?(?:Br\.-Bl|Qu[ée]zel|Hein|Akman|Ohba|Oberd|R[üu]bel|Parolly|"
                             r"R\. Tx|Pawlowski|Rivas|Hohenester|Doing|Koch|Grabherr)))(.+)", text)
                out.append(dict(name=m[1].strip("“”"), authorship=m[2], rank=ranks[x], page=number,
                                parent=path[max(path)] if path else None))
                path[x] = out[-1]["name"]
    return out
