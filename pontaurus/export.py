"""Write the views of schema `dwcdp` as a DwC-DP 1.0 package: python -m pontaurus.export [folder]"""
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from pontaurus import eml
from pontaurus.db import connect
from pontaurus.pdf import ROOT

SCHEMAS = ROOT / "schemas/dwc-dp-1.0"
ORDER = """event survey survey-target survey-target-descriptor survey-survey-target occurrence material material-identifier
media material-media event-media identification identification-taxon identification-agent-role event-assertion occurrence-assertion agent protocol bibliographic-resource
event-reference""".split()


def text(v):
    return "" if v is None else str(v).lower() if isinstance(v, bool) else str(v)


def table_schema(spec, fields):
    """The schema with only the fields used; the field descriptors stay as published."""
    drop = ("fields", "primaryKey", "foreignKeys", "weakPrimaryKey", "weakForeignKeys", "url")
    out = {k: v for k, v in spec.items() if k not in drop}
    out["fields"] = [f for f in spec["fields"] if f["name"] in fields]
    for key in ("primaryKey", "weakPrimaryKey"):
        if spec.get(key) in fields:
            out[key] = spec[key]
    for key in ("foreignKeys", "weakForeignKeys"):
        used = [k for k in spec.get(key) or [] if k["fields"] in fields or k["fields"][0] in fields]
        if used:
            out[key] = used
    return out


def write_table(con, name, folder):
    spec = json.loads((SCHEMAS / f"{name}.json").read_text())
    cur = con.execute(f'SELECT * FROM dwcdp."{name.replace("-", "_")}" ORDER BY 1, 2')
    cols, rows = [c.name for c in cur.description], cur.fetchall()
    known = [f["name"] for f in spec["fields"]]
    if unknown := set(cols) - set(known):
        raise SystemExit(f"{name}: not DwC-DP fields: {unknown}")
    required = {f["name"] for f in spec["fields"] if (f.get("constraints") or {}).get("required")}
    used = [c for c in known if c in cols and (c in required or any(r[cols.index(c)] is not None for r in rows))]
    if missing := required - set(used):
        raise SystemExit(f"{name}: required fields missing: {missing}")
    index = [cols.index(c) for c in used]
    with (folder / f"{name}.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(used)
        w.writerows([text(r[i]) for i in index] for r in rows)
    print(f"{name + '.csv':32} {len(rows):6} rows")
    return {"name": name, "path": f"{name}.csv", "profile": "tabular-data-resource", "format": "csv", "mediatype": "text/csv",
            "encoding": "utf-8", "schema": table_schema(spec, used)}


def main(args):
    folder = Path(args[0]) if args else ROOT / "package"
    folder.mkdir(parents=True, exist_ok=True)
    with connect() as con:
        con.execute((ROOT / "sql/04_dwcdp.sql").read_text())
        resources = [write_table(con, t, folder) for t in ORDER]
        meta = eml.METADATA
        (folder / "eml.xml").write_text(eml.document(con), encoding="utf-8")
        write_mapping(con, folder)
    package = {
        "profile": "https://rs.tdwg.org/dwc-dp/1.0/dwc-dp-profile.json",
        "name": "pontaurus", "id": meta["id"], "title": meta["title"], "version": meta["version"],
        "description": "\n\n".join(meta["abstract"]),
        "licenses": [{"name": "CC-BY-4.0", "path": "https://creativecommons.org/licenses/by/4.0/", "title": "Creative Commons Attribution 4.0"}],
        "contributors": [{"title": n, "role": "author"} for n in meta["creators"]],
        "keywords": meta["keywords"],
        "created": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "resources": resources,
    }
    (folder / "datapackage.json").write_text(json.dumps(package, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_mapping(con, folder):
    """Which specimen and occurrence each of today's GBIF records becomes; next to the package, not in it."""
    target = folder.parent / "docs" / "gbif-id-mapping.csv"
    target.parent.mkdir(exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["old_institutionCode", "old_collectionCode", "old_catalogNumber", "new_materialEntityID", "new_occurrenceID", "shares_occurrence"])
        w.writerows(con.execute("""SELECT 'BGBM', 'Pontaurus', field_number, 'urn:catalog:BGBM:Pontaurus:' || field_number, occurrence_id,
            CASE WHEN count(*) OVER (PARTITION BY occurrence_id) > 1 THEN 'yes' ELSE '' END FROM survey.specimen ORDER BY specimen_id"""))


if __name__ == "__main__":
    main(sys.argv[1:])
