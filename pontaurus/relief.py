"""Draws the base map of the sites, site/relief.jpg. It is kept in the repository, so this only needs to run to change it:

    uv run --with numpy python -m pontaurus.relief <folder for downloads>

Elevation: Terrain Tiles on AWS (SRTM, GMTED2010 and ETOPO1 for this area). Coast, lakes and borders: Natural Earth. All are free to use.
"""
import json
import math
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from pontaurus.pdf import ROOT
from pontaurus.site import MAP, mercator

ZOOM = 8
TILES = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
SHAPES = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/{}.geojson"
WIDTH = 2400
SEA, LAKE, BORDER = (197, 213, 223), (178, 200, 214), (120, 134, 143)
LAND = [(0, (222, 231, 224)), (700, (226, 229, 214)), (1500, (228, 218, 196)), (2300, (236, 229, 216)), (3200, (252, 251, 249))]


def download(url, path):
    if not path.exists():
        with urllib.request.urlopen(url, timeout=90) as answer:
            path.write_bytes(answer.read())
    return path


def elevation(folder, left, top, right, bottom):
    """Metres above the sea for the pixels of the map at this zoom level."""
    xs, ys = range(int(left // 256), int(right // 256) + 1), range(int(top // 256), int(bottom // 256) + 1)
    names = [(x, y) for x in xs for y in ys]
    with ThreadPoolExecutor(12) as pool:
        files = list(pool.map(lambda n: download(TILES.format(z=ZOOM, x=n[0], y=n[1]), folder / f"{ZOOM}-{n[0]}-{n[1]}.png"), names))
    sheet = np.zeros((len(ys) * 256, len(xs) * 256), dtype=np.float32)
    for (x, y), file in zip(names, files):
        with Image.open(file) as image:
            red, green, blue = np.moveaxis(np.asarray(image.convert("RGB"), dtype=np.float32), 2, 0)
        sheet[(y - ys[0]) * 256:(y - ys[0] + 1) * 256, (x - xs[0]) * 256:(x - xs[0] + 1) * 256] = red * 256 + green + blue / 256 - 32768
    x, y = round(left - xs[0] * 256), round(top - ys[0] * 256)
    return sheet[y:y + round(bottom - top), x:x + round(right - left)]


def shade(height):
    """Light from the north-west, slopes drawn steeper than they are."""
    metres = 40075016 * math.cos(math.radians(38.5)) / (256 * 2 ** ZOOM)
    dy, dx = np.gradient(height * 2.2 / metres)
    slope, aspect = np.arctan(np.hypot(dx, dy)), np.arctan2(-dx, dy)
    sun, up = math.radians(315), math.radians(45)
    return np.clip(math.sin(up) * np.cos(slope) + math.cos(up) * np.sin(slope) * np.cos(sun - aspect), 0, 1) / math.sin(up)


def main(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    west, east, south, north = MAP
    (left, top), (right, bottom) = ([v * 256 * 2 ** ZOOM for v in mercator(*p)] for p in ((west, north), (east, south)))
    height = elevation(folder, left, top, right, bottom)
    steps, colours = zip(*LAND)
    rgb = np.stack([np.interp(height, steps, [c[i] for c in colours]) for i in range(3)], axis=2)
    light = 0.45 + 0.55 * shade(np.maximum(height, 0))
    image = Image.fromarray(np.clip(rgb * light[..., None], 0, 255).astype(np.uint8))

    shape = lambda name: json.loads(download(SHAPES.format(name), folder / f"{name}.geojson").read_text(encoding="utf-8"))["features"]
    pixels = lambda ring: [((x * 256 * 2 ** ZOOM - left), (y * 256 * 2 ** ZOOM - top)) for x, y in (mercator(*p[:2]) for p in ring if abs(p[1]) < 85)]
    near = lambda ring: any(west - 3 < p[0] < east + 3 and south - 3 < p[1] < north + 3 for p in ring)

    def polygons(name):
        for f in shape(name):
            g = f["geometry"]
            yield from [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]

    def mask(name):
        area = Image.new("L", image.size, 0)
        draw = ImageDraw.Draw(area)
        for outer, *holes in polygons(name):
            if near(outer):
                draw.polygon(pixels(outer), fill=255)
                for hole in holes:
                    draw.polygon(pixels(hole), fill=0)
        return area

    image = Image.composite(image, Image.new("RGB", image.size, SEA), mask("ne_10m_land"))
    image.paste(LAKE, mask=mask("ne_10m_lakes"))
    draw = ImageDraw.Draw(image)
    for f in shape("ne_10m_admin_0_boundary_lines_land"):
        g = f["geometry"]
        for line in [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]:
            if near(line):
                draw.line(pixels(line), fill=BORDER, width=3, joint="curve")
    image = image.resize((WIDTH, round(WIDTH * image.height / image.width)), Image.Resampling.LANCZOS)
    image.save(ROOT / "site/relief.jpg", quality=82, progressive=True, optimize=True)
    print(image.size, (ROOT / "site/relief.jpg").stat().st_size)


if __name__ == "__main__":
    main(sys.argv[1])
