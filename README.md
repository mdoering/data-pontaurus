# PonTaurus 1999

Vegetation survey data from the high mountains of the Taurus in southern Türkiye, published as a
[Darwin Core Data Package](https://dwc.tdwg.org/dp/) (DwC-DP 1.0).

**Website:** <https://mdoering.github.io/data-pontaurus/>, with an introduction, a map of the sites, the photos and the thesis.

In summer 1999 Markus Döring, Darko Tolimir and Gerald Parolly spent three months in Türkiye recording dwarf-shrub,
grassland and thorn-cushion communities of the subalpine and alpine belts. This repository holds the original
sources, the scripts that merge them in Postgres, and the resulting data package:

- **321 relevés** (Braun-Blanquet plots) with cover-abundance values for every vascular plant, 9,813 records
- site data: elevation, aspect, inclination, bedrock, plot size, cover of vegetation, stones and boulders
- the plant communities the relevés were assigned to
- **52 photos** of 1999, linked to the relevés they show or may show: [overview](https://mdoering.github.io/data-pontaurus/sites/) and [list](photos/README.md)
- **1,534 herbarium specimens**, linked to the relevé they were collected in; 59 more places have specimens only

## Status

- The differences between database and thesis are decided ([`review/`](review/README.md)), and `package/` is built from them.
- Not published yet.
- GBIF currently has the specimens only: [doi:10.15468/igasai](https://doi.org/10.15468/igasai). The package is meant to
  replace that dataset. [`docs/gbif-id-mapping.csv`](docs/gbif-id-mapping.csv) lists what each of today's records becomes.

## Sources

| | What | Holds |
|---|---|---|
| `db/pontaurus_pg.sql` | Project database, 2009 dump | 300 relevés (D and M), 9,503 records, 1,534 specimens |
| `db/pontaurus_mysql2009-04.sql` | The same as a MySQL dump | the same rows |
| `db/bgbm-sheets.csv` | Specimens found in the [online herbarium of Berlin](https://herbarium.bgbm.org), December 2026 | 63 specimens, links to 82 images |
| `db/bgbm-determinations.csv` | Later identifications, read from the images of these sheets | 5 specimens |
| `photos/` | Scanned colour slides, and two photos from the thesis | 52 photos, with their origin and the relevés matched to them |
| `publication/PonTaurusDIN_A4scr.pdf` | Döring's diploma thesis, 2001 (German) | vegetation tables 4-1 to 4-4, species list, syntaxa |
| `publication/PonTaurusDIN_A3scr.pdf` | Its large tables | vegetation tables 4-5 and 4-6 |

The thesis tables have 136 relevés of the Bolkar Dağları and Aladağları: 115 are also in the database, and 21 (G) are only
in the thesis. The letter in a relevé number is the surveyor: D Tolimir, G Parolly, M Döring.

> Döring, M. (2001): Vegetationskundliche Untersuchungen an Zwerggesträuchen, Gras- und Dornpolsterformationen. In der
> Hochgebirgsregion der Bolkar Dağları und Aladağları, Taurusgebirge, Türkei. Diplomarbeit, Freie Universität Berlin.
> [archive.org](https://archive.org/details/VegetationskundlicheUntersuchungenInDerHochgebirgsregionDerBolkar)

## How it works

```
db/*.sql ───────► legacy ──┐
                           ├─► review/*.csv ─► survey ─► dwcdp (views) ─► package/
publication/*.pdf ► thesis ┘    (decisions)
```

| Postgres schema | Content | Made by |
|---|---|---|
| `legacy` | the database dump, unchanged | `sql/01_legacy.sql` |
| `thesis` | the tables read from the PDFs, as printed | `sql/02_thesis.sql`, `pontaurus/load.py`, `pdf.py`, `appendix.py` |
| `survey` | both merged; every record names its source | `sql/03_survey.sql`, `pontaurus/survey.py`, `match.py` |
| `dwcdp` | one view per DwC-DP table: [the mapping](docs/mapping.md) | `sql/04_dwcdp.sql`, `pontaurus/export.py` |

Where database and thesis differ, nothing is settled silently. The differences are listed in `review/`, each with a proposal,
and the build stops while a decision is missing. The rule was to follow the thesis; relevés that are not in the thesis keep the names of the
database. Names that lose stay in the package as identifications that are not accepted.

## Build it

Needs Postgres (tested with 17) and [uv](https://docs.astral.sh/uv/).

```sh
make          # everything, from an empty database to package/
make review   # only the conflict lists; decisions already made are kept
make check    # tests, and the extracted tables against other figures in the thesis
make site     # the website, in _site/
```

`make` creates a database `pontaurus` on localhost. Other settings: `make DB=... PG="-h host -U user" PONTAURUS_DSN="..."`.

The website is made from `site/`, `photos/`, `publication/` and `package/` by `pontaurus/site.py`. After a push to `main`, GitHub builds and publishes it
([workflow](.github/workflows/pages.yml)). The data package links to the photos there, so their addresses must not change.
The base map `site/relief.jpg` was drawn once with `pontaurus/relief.py`.

To validate the package, use GBIF's [dwc-dp-analyser](https://github.com/gbif/dwc-dp-analyser).

## How reliable the extraction is

The PDFs hold real text, so nothing went through OCR. `make check` compares the 4,852 extracted values with figures the
thesis prints elsewhere:

- **Species number per plot:** 121 of 136 plots agree. In the other 15 the thesis counts one species more than it prints.
- **Constancy table 4-7:** 3,144 of 3,160 cells agree with the classes recomputed from the plots. 14 of the other 16 are in
  the column of table 4-2, where the thesis used 8 of the 10 plots.

## Known limits

- **Coordinates** mark the mountain area, not the plot. Only some localities quote their own. The uncertainty (1 to 10 km)
  is an estimate made in 2026.
- **Dates:** 115 relevés have no exact date, most of them Tolimir's. They get the period of the dated fieldwork on the same massif,
  or just 1999, and say so.
- **Cover code `a`:** the database uses it 127 times, and its meaning is lost. The thesis prints 21 of the 50 in its relevés as `+` and leaves
  out the other 29. In the other relevés these species are published as present, without a cover value (74 records). The code `.` marks an empty cell and is left out.
- **Photos:** the film and picture numbers of the database are not on the scans. The photos were matched with the relevés in 2026, from the thesis, the
  site data and the order of the slides. Only 9 relevés have a sure match; [`photos/`](photos/README.md) says how sure each one is, and why.
- **Habitat:** the database has habitat codes, but the table that explains them is missing from both dumps.
- **Left out by the thesis:** 101 records of the database are missing in the thesis tables and therefore in the package. They are in the table
  `survey.unpublished`. Specimens collected with them are published, with a remark.
- **Bryophytes and lichens** were not recorded.
- **Names** follow the sources. They were not updated to a current checklist.
- ***Stylidium pilosum*** (M120, M122; specimens 1322 and 1322x122) is a wrong name for a grass, as *Stylidium* is an Australian genus. It is
  published as "Poaceae". The database notes "evtl = Trisetum ?", and the field book calls 1322 a long-haired *Koeleria*. The specimen was not
  checked again.
- **Not included:** constancy table, life form and chorotype spectra, and dendrograms of the thesis. They are derived from the
  relevés or come from other publications.

## Specimens

A full set is in the herbarium of the Botanic Garden and Botanical Museum Berlin (B). Duplicates are at Istanbul University
(ISTE) and in the private herbaria of G. Parolly and H. Kürschner. Hildemar Scholz checked the grasses, Gerald Parolly
the other specimens.

Berlin has put 63 of the specimens online with images, and the package links to them. More may follow, as the herbarium is still being digitised.
Five of these sheets carry a later identification. Both are published: the later one is accepted, and the one of the survey is kept as the older one.

## Licence

- **Data** (`package/`, `review/`, `docs/`): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Code** (`pontaurus/`, `sql/`, `site/`, `tests/`): [Apache 2.0](LICENSE)
- **Photos** (`photos/`): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); the two from the thesis are in the public domain, like the thesis
- **Images** of herbarium sheets are only linked. They belong to the Botanic Garden and Botanical Museum Berlin, which states CC BY-NC-SA 4.0
  in its image manifests and CC BY-SA 3.0 on GBIF
- **Base map** (`site/relief.jpg`): elevation from [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) (SRTM and GMTED2010 courtesy of the U.S. Geological Survey, ETOPO1 courtesy
  of NOAA); coast, lakes and borders from [Natural Earth](https://www.naturalearthdata.com/)
- **Table schemas** (`schemas/`): from [tdwg/dwc](https://github.com/tdwg/dwc), CC BY 4.0
- **Thesis** (`publication/`): released into the public domain by its author

Please cite: Döring M, Tolimir D, Parolly G: *PonTaurus 1999: vegetation relevés and herbarium specimens from the high
mountains of the Taurus, Türkiye.* https://doi.org/10.15468/igasai
