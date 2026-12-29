"""Repair and parse the locality texts of the database."""
import re
from math import asin, cos, radians, sin, sqrt

TURKISH = str.maketrans("ýþðÝÞÐ¼Ï", "ışğİŞĞşİ")  # Turkish text once read as Latin-1
COMPASS = {"NWN": "NNW", "SWS": "SSW", "NON": "NNE", "NNO": "NNE", "ONO": "ENE", "OSO": "ESE", "NO": "NE", "SO": "SE", "O": "E"}
POINTS = {"N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"}


def repair(text):
    if not text or not text.strip():
        return None
    s = " ".join(text.translate(TURKISH).split())
    s = re.sub(r"(\d{3,4})(\d{4})m$", r"\1-\2m", s)              # lost dash in an elevation range
    s = re.sub(r"(\d)\?(\d\d)\?\?", r"\1´\2´´", s)               # lost minute and second signs
    s = re.sub(r"\?([A-Z][\w ]+)\?", r'"\1"', s)                 # lost quotes
    s = re.sub(r"\?(?=[a-zış])", "İ", s)
    s = re.sub(r"(?<=[a-z])(?=(?:N ?\d\d°|\d+km ))", " ", s)     # missing space
    return re.sub(r",? *m$", "", s) if re.search(r"[, ]m$", s) else s


def aspect(text):
    """German or English compass point as English. O is Ost (east)."""
    s = (text or "").strip()
    s = COMPASS.get(s, s)
    return s if s in POINTS else None


def elevation(text):
    """(min, max) in metres"""
    n = [int(x) for x in re.findall(r"\d+", text or "")]
    return (min(n), max(n)) if n else (None, None)


def number(text):
    s = (text or "").strip().replace(",", ".")
    return s if re.fullmatch(r"\d+(\.\d+)?(-\d+)?", s) else None


def coordinates(text):
    """(lat, lon, verbatim, has decimals) quoted in a locality text.
    What looks like seconds are hundredths of a minute: values above 59 occur."""
    found = list(re.finditer(r"(\d{2,3})°\s?(\d\d)(?:[´ ]{1,2}(\d\d)(?=[´ ,]|$))?", text or ""))
    if len(found) < 2:
        return None
    lat, lon = (int(m[1]) + (int(m[2]) + int(m[3] or 0) / 100) / 60 for m in found[:2])
    start = re.search(r"(?:Lat\. ?|N ?)?$", text[:found[0].start()]).start()
    end = re.match(r"´{0,2} ?E?", text[found[1].end():]).end() + found[1].end()
    return round(lat, 5), round(lon, 5), text[start:end].strip(" ,"), bool(found[0][3])


def distance(a, b):
    """metres between two (lat, lon)"""
    la1, lo1, la2, lo2 = map(radians, (*a, *b))
    h = sin((la2 - la1) / 2) ** 2 + cos(la1) * cos(la2) * sin((lo2 - lo1) / 2) ** 2
    return 12742000 * asin(sqrt(h))
