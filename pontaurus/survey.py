"""Merge database and thesis into the schema `survey`, using the decisions in review/."""
import csv
import re
from collections import defaultdict

from pontaurus import names, places, review
from pontaurus.db import connect
from pontaurus.match import EMPTY, ORDER, fetch, match
from pontaurus.pdf import ROOT

AGENTS = [("AG-DOERING", "Markus Döring", "M", "Relevés M; collector of all specimens; author of the thesis"),
          ("AG-TOLIMIR", "Darko Tolimir", "D", "Relevés D"),
          ("AG-PAROLLY", "Gerald Parolly", "G", "Relevés G; checked the specimens other than grasses"),
          ("AG-SCHOLZ", "Hildemar Scholz", None, "Checked the grasses (Poaceae)")]
# The database names a confirmer for every specimen: Scholz for the grasses, Parolly for all others. M. Döring confirmed in 2026 that
# Parolly did check them. The thesis (chapter 3.2) only says "further, critical taxa".
CONFIRMED = {"H.Scholz": "AG-SCHOLZ", "Parolly": "AG-PAROLLY"}
NOT_CONFIRMED = {"718", "718x72", "1322"}  # "von scholz nicht bestimmt !", and Stylidium
SURVEYOR = {prefix: a for a, _, prefix, _ in AGENTS if prefix}
MASSIF = {"Akdag": "Akdağ (Lycia)", "Aladaglari": "Aladağları", "Bakirli": "Bakırlı Dağ", "Bolkar": "Bolkar Dağları",
          "Geyik": "Geyik Dağları", "Kizlar": "Kızlar Sivrisi", "Oyuklu": "Oyuklu Dağ", "Sandras": "Sandras Dağ",
          "Tahtali": "Tahtalı Dağ", "Kaçkar": "Kaçkar Dağları", "Seaside": None, "Çoruh": "Çoruh valley"}
PROVINCE = {"Mugla": "Muğla", "Nigde": "Niğde", "Artvin (Çoruh)": "Artvin", "Ïzmir": "İzmir",
            "Ïsparta/Konya": "Isparta/Konya", "Unknown": None, "Apulia": "Apulia"}
G_LOCALITY = {"Egerkaya": "Bolkar Dağları, higher areas south of the line Gölkaya - Tahtakaya, mainly in the Egerkaya cirque"}
FAMILY = {8: 46}  # Poaceae filed under Cyperales, Magnoliopsida
NO_FAMILY = {  # genera without a family in the database
    "Apiaceae": "Falcaria Ferulago Laserpitium", "Asteraceae": "Artemisia Bombycilaena Carduus Chondrilla Cichorium Crupina",
    "Brassicaceae": "Cardaria", "Cistaceae": "Fumana", "Crassulaceae": "Rosularia", "Fabaceae": "Cicer Coronilla Lens Securigea",
    "Iridaceae": "Crocus", "Juncaceae": "Luzula", "Pinaceae": "Pinus",
    "Poaceae": "Aegilops Agrostis Bothriochloa Briza Nardus Taeniatherum Trisetum", "Ranunculaceae": "Thalictrum",
    "Resedaceae": "Reseda", "Rhamnaceae": "Rhamnus", "Rosaceae": "Pyrus", "Salicaceae": "Salix",
    "Scrophulariaceae": "Melampyrum Odontites", "Thymelaeaceae": "Thymelaea", "Valerianaceae": "Valerianella"}
POINT, AREA = 1000, 5000  # least uncertainty in metres for quoted coordinates and for the point of a mountain area


def rows(con, sql, args=None):
    cur = con.execute(sql, args)
    cols = [c.name for c in cur.description]
    return [dict(zip(cols, (v.strip() if isinstance(v, str) else v for v in r))) for r in cur]


def insert(con, table, items):
    items = list(items)
    if items:
        cols = list(items[0])
        with con.cursor().copy(f"COPY survey.{table} ({', '.join(chr(34) + c + chr(34) for c in cols)}) FROM STDIN") as cp:
            for i in items:
                cp.write_row([i[c] for c in cols])


# ---------------------------------------------------------------- records

def highest(covers):
    return max(covers, key=ORDER.index)


class Records:
    """Occurrences of the relevés: one per plot and taxon."""

    def __init__(self, con):
        self.con = con
        self.d = {n: review.decisions(n) for n in review.KEYS}
        self.db, self.printed = fetch()
        self.cells = match(self.db, self.printed, review.omitting(con))
        self.specimen_name = {r["o"]: (r["rn"], r["sn"]) for r in rows(con, """
            SELECT o.observation_id o, trim(r.name_excl_authors) rn, trim(t.name_excl_authors) sn
            FROM legacy.observation o JOIN legacy.specimen s ON s.specimen_id = o.specimen_fk
            JOIN legacy.taxon r ON r.taxon_id = o.taxon_fk JOIN legacy.taxon t ON t.taxon_id = s.taxon_fk
            WHERE o.taxon_fk <> s.taxon_fk""")}
        self.elsewhere = {d: t for (d, t), v in self.d["names"].items() if v["decision_other_plots"] == "thesis"}
        self.groups = {}       # (plot, name) -> {cover, records, source, others}
        self.unpublished = []

    def name(self, record, default):
        """The specimen's name wins where review/specimens.csv says so."""
        pair = self.specimen_name.get(record[0])
        if pair and self.d["specimens"][pair]["decision"] == "specimen":
            return pair[1]
        return default

    def merged(self, covers):
        covers = sorted(covers, key=ORDER.index)
        if len(covers) == 1:
            return covers[0]
        d = self.d["merges"].get(("/".join(covers),))
        return d["decision"] if d and d["decision"] != "-" else highest(covers)

    def add(self, plot, name, cover, records, source, other=None):
        g = self.groups.setdefault((plot, name), dict(cover=None, records=[], source=source, others={}))
        g["cover"] = cover if g["cover"] is None else self.merged([g["cover"], cover])
        g["records"] += records
        for _, n, _ in records:
            if n != name:
                g["others"][n] = "db"
        if other and other != name:
            g["others"][other] = "thesis"

    def by_name(self, plot, records, default):
        out = defaultdict(list)
        for r in records:
            out[self.name(r, default(r[1]))].append(r)
        return out

    def drop(self, plot, records, reason):
        self.unpublished += [("observation", str(o), plot, f"{n}: {c}", reason) for o, n, c in records]

    def build(self):
        for c in self.cells:
            source = "db" if not c.printed else "thesis" if not c.records else "both"
            if source != "both":
                name = c.thesis_name or c.records[0][1]
                if self.d["presence"][source, name]["decision"] == "drop":
                    if source == "db":
                        self.drop(c.plot, c.records, "not in the thesis table (review/presence.csv)")
                    else:
                        self.unpublished.append(("thesis", f"{c.plot} {name}", c.plot, f"{name}: {c.printed}", "not in the database (review/presence.csv)"))
                    continue
            if source == "thesis":
                self.add(c.plot, c.thesis_name, c.printed, [], source)
                continue
            if source == "db":
                for name, rs in self.by_name(c.plot, c.records, lambda n: n).items():
                    self.add(c.plot, name, self.merged([r[2] for r in rs]), rs, source)
                continue
            keep = lambda n: c.thesis_name if n == c.thesis_name or self.d["names"][n, c.thesis_name]["decision"] == "thesis" else n
            groups = self.by_name(c.plot, c.records, keep)
            cover = c.printed
            if len(c.records) == 1 and c.covers[0] != c.printed:
                cover = self.d["cover"][c.plot, c.thesis_name]["decision"]
            for name, rs in groups.items():
                whole = len(groups) == 1 or name == c.thesis_name
                self.add(c.plot, name, cover if whole else self.merged([r[2] for r in rs]), rs, source,
                         c.thesis_name if whole else None)
        for plot in sorted(self.printed.keys() - self.db.keys()):   # G plots
            for name, cover in self.printed[plot].items():
                self.add(plot, name, cover, [], "thesis")
        for plot in sorted(self.db.keys() - self.printed.keys()):   # plots outside the thesis tables
            found = [r for rs in self.db[plot].values() for r in rs]
            for name, rs in self.by_name(plot, found, lambda n: self.elsewhere.get(n, n)).items():
                self.add(plot, name, self.merged([r[2] for r in rs]), rs, "db")
        for r in rows(self.con, """SELECT o.observation_id o, l.locality_abrev p, trim(t.name_excl_authors) n
                FROM legacy.observation o JOIN legacy.locality l ON l.locality_id = o.locality_fk
                JOIN legacy.taxon t ON t.taxon_id = o.taxon_fk WHERE trim(o.cover) = %s""", [EMPTY]):
            self.drop(r["p"], [(r["o"], r["n"], EMPTY)], "'.' is an empty table cell")
        return self.groups


# ---------------------------------------------------------------- events

def events(con, plots):
    """`plots`: numbers of the relevés. Other localities become events if a specimen comes from there."""
    loc = {r["number"]: r for r in rows(con, """
        SELECT l.locality_abrev number, l.*, m.mountain, m.mountain_range, trim(v.villayet) villayet, trim(s.soil) rock,
          m.lat mlat, m.lon mlon, l.latitude_dec::text::float lat, l.longitude_dec::text::float lon,
          (SELECT min(collecting_date)::date FROM legacy.specimen WHERE locality_fk = l.locality_id) collected
        FROM legacy.locality l LEFT JOIN legacy.mountain m ON m.mountain_id = l.mountain_fk
        LEFT JOIN legacy.villayet v ON v.villayet_id = m.villayet_fk LEFT JOIN legacy.soil s ON s.soil_id = l.soil_fk""")}
    thesis = {r["plot"]: r for r in rows(con, """
        SELECT p.*, a.massif, a.description, c.community, c.variant, c.fragment
        FROM thesis.plot p JOIN thesis.community c USING (veg_table, box) JOIN thesis.area a ON a.abbreviation = p.locality""")}
    dates = defaultdict(list)
    for n, r in loc.items():
        if r["collected"]:
            dates[r["mountain_range"]].append(r["collected"])
        if n in thesis and thesis[n]["event_date"]:
            dates[r["mountain_range"]].append(thesis[n]["event_date"])
    quoted = {n: places.coordinates(places.repair(r["locality"])) for n, r in loc.items()}
    spread = defaultdict(float)  # how far quoted coordinates lie from the point of their mountain area
    for n, q in quoted.items():
        if q:
            spread[loc[n]["mountain_fk"]] = max(spread[loc[n]["mountain_fk"]], places.distance(q[:2], (loc[n]["lat"], loc[n]["lon"])))
    # thesis areas lie in one mountain area of the database; the G plots take theirs from there
    area = {}
    for n, t in thesis.items():
        if n in loc:
            area.setdefault(t["locality"], loc[n])

    for number in sorted(plots | {n for n, r in loc.items() if r["collected"]}, key=lambda n: (n[0], int(n[1:]))):
        l, t = loc.get(number), thesis.get(number, {})
        base = l or area[t["locality"]]
        e = dict(event_id=f"PonTaurus:{number}", number=number, is_releve=number in plots, agent_id=SURVEYOR[number[0]])

        seen = dates[base["mountain_range"]]
        day = t.get("event_date") or (l and l["collected"])
        e["date_start"], e["date_end"] = (day, day) if day else (min(seen), max(seen)) if seen else (None, None)
        e["date_source"] = ("thesis" if t.get("event_date") else "specimen") if day else "mountain" if seen else "year"

        abroad = base["mountain_range"] == "Brindisi"
        massif = MASSIF.get(base["mountain_range"], base["mountain_range"])
        e |= dict(massif=massif, mountain=places.repair(base["mountain"]), province=PROVINCE.get(base["villayet"], base["villayet"]),
                  country="Italy" if abroad else "Türkiye", country_code="IT" if abroad else "TR")
        if abroad:
            e["province"], e["massif"] = "Apulia", None
        verbatim = l["locality"] if l else t["description"]
        text = places.repair(verbatim) if l else G_LOCALITY[t["locality"]]
        e |= dict(locality=text, verbatim_locality=verbatim if verbatim != text else None)

        altitude = t.get("altitude") or l["altitude"]
        if l and review_header(t, l, "altitude"):
            altitude = l["altitude"]
        e["elevation_min"], e["elevation_max"] = places.elevation(altitude)
        e["verbatim_elevation"] = altitude if altitude and not altitude.isdigit() and altitude != "?" else None

        q, point = quoted.get(number), (base["lat"], base["lon"])
        if q:
            far = places.distance(q[:2], point)
            e |= dict(lat=q[0], lon=q[1], uncertainty=max(POINT, up(far)), verbatim_coordinates=q[2],
                      georeference_remarks="Coordinates quoted in the locality text, read as degrees and decimal minutes. "
                                           "The uncertainty is an estimate made in 2026.")
        elif point[0] is not None:
            e |= dict(lat=point[0], lon=point[1], uncertainty=max(AREA, up(spread[base["mountain_fk"]])), verbatim_coordinates=None,
                      georeference_remarks="Point for the mountain area, not for the plot. The uncertainty is an estimate made in 2026.")
        else:
            e |= dict(lat=None, lon=None, uncertainty=None, verbatim_coordinates=None, georeference_remarks=None)

        def header(field):
            v = t.get(field)
            if l and (review_header(t, l, field) or v in (None, "", ".", "?")):
                v = l[field]
            return v
        compass = header("exposition")
        e |= dict(aspect=places.aspect(compass), verbatim_aspect=compass if compass not in (None, "", "-", "?") else None,
                  inclination=places.number(header("inclination")))
        for f in ("cover_vegetation", "cover_stones", "cover_boulders", "size"):
            e[f] = places.number(header(f))
        rock = l and l["rock"] and l["rock"].rstrip(".").replace("Mergel", "Marl")
        e |= dict(soil=(l and l["soil"]) or None, bedrock=rock if rock != "Unknown soil" else None)

        old = l and l["phytosociety"]
        if t and not (old and review_header(t, l, "community")):
            e |= dict(community=t["community"], variant=t["variant"], is_fragment=t["fragment"], community_source="thesis")
        else:
            e |= dict(community=old or None, variant=None, is_fragment=None, community_source="db" if old else None)
        e |= dict(veg_table=t.get("veg_table"), page=t.get("page"))
        yield e


def up(metres, step=100):
    return int(-(-metres // step) * step)


def review_header(t, l, field):
    """True if review/headers.csv takes the database value for this plot."""
    return bool(t) and (t["plot"], field) in review_header.db


def load_header_decisions():
    review_header.db = {(p, f) for (f, ps), v in review.decisions("headers").items() if v["decision"] == "db" for p in ps.split()}


# ---------------------------------------------------------------- taxa

def taxa(con, used, authors):
    legacy = {}
    for r in rows(con, """SELECT trim(name_excl_authors) name, trim(authorteam) author, trim(t.chorotype) chorotype, family_fk,
                            nullif(trim(l.abbreviation), 'Unknown') life_form
                          FROM legacy.taxon t LEFT JOIN legacy.lifeform l ON l.id = t.lifeform_fk ORDER BY taxon_id DESC"""):
        legacy[r["name"]] = r
    thesis = {r["name"]: r for r in rows(con, "SELECT * FROM thesis.species")}
    families = {r["family_id"]: r for r in rows(con, "SELECT * FROM legacy.family")}
    by_family = {f["family"]: f for i, f in families.items() if i not in FAMILY}
    of_genus = {}
    for n, r in legacy.items():
        f = families.get(FAMILY.get(r["family_fk"], r["family_fk"]))
        if f and f["family"] != "unbekannt":
            of_genus.setdefault(n.split()[0], f["family"])
    for n, r in thesis.items():
        of_genus.setdefault(n.split()[0], r["family"])
    for family, genera in NO_FAMILY.items():
        for g in genera.split():
            of_genus.setdefault(g, family)

    def author(name):
        return (thesis.get(name) or {}).get("authorship") or (legacy.get(name) or {}).get("author") or authors.get(name)

    taxon, named = [], []
    for name in sorted(used):
        n, old = names.parse(name), legacy.get(name, {})
        genus, species, infra = n.parts
        family = n.scientific if n.rank == "family" else of_genus.get(genus)
        f = by_family.get(family, {})
        a = thesis.get(name, {})
        taxon.append(dict(
            name=name, scientific_name=n.scientific, rank=n.rank, formula=n.formula, remarks=n.remark,
            authorship=author(name) or author(n.scientific) if n.formula == "A" else author(n.scientific),
            genus=genus, specific_epithet=species, infraspecific_epithet=infra, family=family,
            order=f.get("orderr"), **{"class": f.get("class")}, phylum="Tracheophyta", kingdom="Plantae",
            life_form=a.get("life_form") or old.get("life_form"), chorotype=a.get("chorotype") or old.get("chorotype"),
            diagnostic=a.get("diagnostic")))
        for i, s in enumerate(n.named, 1):
            named.append(dict(name=name, position=i, scientific_name=s, rank=names.rank(s),
                              authorship=(author(name) if len(n.named) == 1 else None) or author(s)))
    return taxon, named


# ---------------------------------------------------------------- all of it

def verifier(number, name, confirmed_by):
    """Who checked the name of a specimen. The unidentified ones have a confirmer in the database too, but no name to check."""
    if number in NOT_CONFIRMED or name.startswith("noch unbestimmt"):
        return None
    return CONFIRMED.get(confirmed_by)


def sheets():
    """The specimens found with images in the online herbarium of Berlin."""
    with (ROOT / "db/bgbm-sheets.csv").open(encoding="utf-8", newline="") as f:
        return [{**r, "gbif_key": int(r["gbif_key"]), "images": r["images"].split(" | ")} for r in csv.DictReader(f)]


def determinations():
    """Later identifications on the Berlin sheets, oldest first for each specimen."""
    return listed("db/bgbm-determinations.csv")


def photos():
    """The photos of relevés in photos/, with their origin."""
    return listed("photos/photos.csv")


def photo_plots():
    """Which relevés a photo shows, how sure that is, and why."""
    return listed("photos/plots.csv")


def listed(path):
    with (ROOT / path).open(encoding="utf-8", newline="") as f:
        return [{k: v or None for k, v in r.items()} for r in csv.DictReader(f)]


def slug(name):
    return re.sub(r"[^a-z]+", "-", name.lower()).strip("-")


def build(con):
    load_header_decisions()
    records = Records(con)
    groups = records.build()
    specimens = rows(con, """
        SELECT s.specimen_id, s.field_number, s.confirmed_by, l.locality_abrev plot, trim(t.name_excl_authors) name,
          ARRAY(SELECT observation_id FROM legacy.observation o WHERE o.specimen_fk = s.specimen_id AND o.locality_fk = s.locality_fk) own
        FROM legacy.specimen s JOIN legacy.locality l ON l.locality_id = s.locality_fk
        JOIN legacy.taxon t ON t.taxon_id = s.taxon_fk ORDER BY s.specimen_id""")
    cited = {r["o"]: (r["f"], r["own"]) for r in rows(con, """
        SELECT o.observation_id o, trim(s.field_number) f, s.locality_fk = o.locality_fk own
        FROM legacy.observation o JOIN legacy.specimen s ON s.specimen_id = o.specimen_fk""")}

    of_record = {r[0]: key for key, g in groups.items() for r in g["records"]}
    linked = defaultdict(list)
    for s in specimens:
        key = next((of_record[o] for o in s["own"] if o in of_record), (s["plot"], s["name"]))
        groups.setdefault(key, dict(cover=None, records=[], source="specimen", others={}))
        linked[key].append(s)

    plots = {p for (p, _), g in groups.items() if g["source"] != "specimen"}
    occurrence, former, specimen, compared = [], [], [], []
    for (plot, name), g in sorted(groups.items()):
        own, ids = linked[plot, name], sorted(r[0] for r in g["records"])
        oid = (f"urn:catalog:BGBM:Pontaurus:{own[0]['field_number']}" if own else
               f"PonTaurus:{plot}:{ids[0] if ids else slug(name)}")
        covers = "/".join(sorted((r[2] for r in g["records"]), key=ORDER.index))
        occurrence.append(dict(occurrence_id=oid, event_id=f"PonTaurus:{plot}", name=name, cover=g["cover"],
                               source=g["source"], observations=ids, db_covers=covers if covers and covers != g["cover"] else None))
        former += [dict(occurrence_id=oid, name=n, source=s) for n, s in g["others"].items()]
        specimen += [dict(field_number=s["field_number"], specimen_id=s["specimen_id"], occurrence_id=oid, name=s["name"],
                          confirmed_by=verifier(s["field_number"], s["name"], s["confirmed_by"])) for s in own]
        compared += [dict(occurrence_id=oid, field_number=f)
                     for f in sorted({cited[i][0] for i in ids if i in cited and not cited[i][1]})]

    later = determinations()
    used = {x["name"] for x in occurrence + former + specimen + later}
    taxon, named = taxa(con, used, {d["name"]: d["authorship"] for d in later})
    con.execute((ROOT / "sql/03_survey.sql").read_text())
    insert(con, "agent", (dict(zip(("agent_id", "name", "prefix", "remarks"), a)) for a in AGENTS))
    insert(con, "taxon", taxon)
    insert(con, "named_taxon", named)
    insert(con, "event", events(con, plots))
    insert(con, "occurrence", occurrence)
    insert(con, "former_name", former)
    insert(con, "specimen", specimen)
    insert(con, "compared_specimen", compared)
    insert(con, "sheet", sheets())
    insert(con, "determination", ({k: v for k, v in d.items() if k != "authorship"} | {"position": i} for i, d in enumerate(later, 1)))
    insert(con, "photo", photos())
    insert(con, "photo_plot", photo_plots())
    empty = rows(con, """SELECT locality_abrev number, locality FROM legacy.locality
                         WHERE locality_abrev NOT IN (SELECT number FROM survey.event)""")
    records.unpublished += [("locality", r["number"], r["number"], places.repair(r["locality"]), "no species records and no specimens")
                            for r in empty]
    insert(con, "unpublished", (dict(zip(("source", "id", "plot", "value", "reason"), u)) for u in records.unpublished))


def main():
    with connect() as con:
        build(con)
        for t in ("event", "occurrence", "former_name", "specimen", "compared_specimen", "sheet", "determination", "photo", "photo_plot", "taxon", "unpublished"):
            print(f"survey.{t:18}", con.execute(f"SELECT count(*) FROM survey.{t}").fetchone()[0])


if __name__ == "__main__":
    main()
