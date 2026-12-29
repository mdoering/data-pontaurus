# Conflict lists

Where the database and the thesis differ. Every row has a `proposal`. Fill in `decision`:

- `ok` takes the proposal
- any other allowed value overrides it
- `-` means there is nothing to decide

| File | One row is | Values |
|---|---|---|
| `names.csv` | a taxon with one name in the database and another in the thesis | `thesis`, `db` |
| | the same name in relevés outside the thesis tables: column `decision_other_plots` | `thesis`, `db` |
| `presence.csv` | a species that only one source has, with the relevés | `keep`, `drop` |
| `cover.csv` | a species with different cover values in one relevé | a cover value |
| `merges.csv` | what two database records of one species in a relevé become; the thesis shows how they were merged | a cover value |
| `headers.csv` | a different elevation, aspect or community | `thesis`, `db` |
| `specimens.csv` | records whose name differs from the name of the specimen they cite: which one is right? | `record`, `specimen` |

To take every open proposal of a file, or of all files:

```sh
uv run python -m pontaurus.review accept headers cover
uv run python -m pontaurus.review accept all
uv run python -m pontaurus.review status
```

## What was decided

The author decided in December 2026: follow the thesis if in doubt, and keep relevés that are not in the thesis as they are in the database.
In the lists this means:

- **names:** the thesis, except *Bromus tomentellus* subsp. *tomentellus*. Table 4-5 omits the subspecies, but table 4-7 and Appendix A have it.
- **presence:** species that only the database has are dropped, except *Allium tauricola*, which table 4-7 counts.
- **merges:** as the thesis merges. Three combinations it does not have follow from its pairs: `+/+/+` is `1m`, `1/1/1` is `2a`, `+/1/1m` is `1`.
- **cover, headers:** the value of the thesis.
- **specimens:** the name of the record. The name of the specimen stays in the package as an identification that is not accepted. If a label shows that
  Scholz or Parolly identified the specimen, their name should win: set `specimen`.

## How the names were paired

A database name and a printed name are paired if both are left over in the same relevés and belong to the same genus. Pairs
whose cover values agree go first; `same_cover` says in how many records they do. Names of different genera are paired only if they
are always left over together with the same cover.

Relevés outside the thesis tables were never revised for the thesis, so the proposal there is to keep the database name.
