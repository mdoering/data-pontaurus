"""Split names as written in the sources into a certain name and its qualifier."""
import re
from dataclasses import dataclass, field

WRONG = {  # names that cannot be right: the taxon that is certain, and why
    "Stylidium pilosum": ("Poaceae", 'an unidentified grass; the name cannot be right, as Stylidium is an Australian genus of another family. '
                          'The field book calls specimen 1322 a long-haired Koeleria, and a note in the project database says "evtl = Trisetum ?"'),
}
MARKER = r"(?:subsp\.|var\.|subgenus)"


@dataclass
class Name:
    verbatim: str
    scientific: str                             # what the determiner was sure of
    rank: str
    formula: str = "A"                          # taxonFormula, Arctos vocabulary
    named: list = field(default_factory=list)   # the taxa of the formula (cf., aff., or)
    remark: str | None = None

    @property
    def parts(self):
        """genus, specific epithet, infraspecific epithet"""
        words = [w for w in self.scientific.split() if not re.fullmatch(MARKER + "|×", w)]
        if self.rank in ("family", "phylum"):
            return None, None, None
        return words[0], words[1] if len(words) > 1 else None, words[-1] if len(words) > 2 else None


def rank(name):
    if " var. " in name:
        return "variety"
    if " subsp. " in name:
        return "subspecies"
    if " " in name:
        return "species"
    return "family" if name.endswith("aceae") else "genus"


def parse(text):
    text = " ".join(text.split())
    if text.startswith("noch unbestimmt"):
        return Name(text, "Tracheophyta", "phylum", remark="not identified")
    if text in WRONG:
        sure, why = WRONG[text]
        return Name(text, sure, rank(sure), "A sp.", remark=why)
    remark, s = None, text
    if m := re.search(r" [?“](\w)[?”]$", s):
        s, remark = s[:m.start()], f'form "{m[1]}" of the survey, not a published name'
    for mark, meaning in ((" s.l.", "in the wide sense (sensu lato)"), (" agg.", "species aggregate"),
                          (" s.str.", "in the strict sense (sensu stricto)")):
        if s.endswith(mark):
            s, remark = s.removesuffix(mark), meaning
    s = s.replace(" x ", " × ")
    if m := re.fullmatch(r"(\w+)(?: subgenus \w+)? spec\.(.*)", s):
        return Name(text, m[1], rank(m[1]), "A sp.", remark="possibly a new species" if "nova" in m[2] else remark)
    if m := re.fullmatch(r"(\w+) cf\. ([\w-]+(?: / [\w-]+)+)", s):
        taxa = [f"{m[1]} {e}" for e in m[2].split(" / ")]
        return Name(text, m[1], "genus", " or ".join("ABCDEF"[:len(taxa)]), taxa, remark)
    if m := re.search(r" (cf|aff)\. ", s):
        sure = re.sub(rf" {MARKER}$", "", s[:m.start()])
        return Name(text, sure, rank(sure), f"A {m[1]}.", [s[:m.start()] + " " + s[m.end():]], remark)
    return Name(text, s, rank(s), remark=remark)
