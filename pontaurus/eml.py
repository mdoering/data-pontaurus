"""Dataset metadata, and its EML 2.2.0 document."""
from xml.sax.saxutils import escape

METADATA = {
    "id": "https://doi.org/10.15468/igasai",
    "version": "2.0",
    "title": "PonTaurus 1999: vegetation relevés and herbarium specimens from the high mountains of the Taurus, Türkiye",
    "creators": ["Markus Döring", "Darko Tolimir", "Gerald Parolly"],
    "abstract": [
        "Vegetation survey of dwarf-shrub, grassland and thorn-cushion communities in the subalpine and alpine belts of the Taurus Mountains in southern Türkiye, "
        "made in summer 1999 by Markus Döring, Darko Tolimir and Gerald Parolly. The dataset holds {releves} Braun-Blanquet relevés with {records} species records and "
        "their cover-abundance values, the site data of the plots, the plant communities they were assigned to, and {specimens} herbarium specimens, "
        "linked to the relevé they were collected in. {places} further places have specimens only. {sheets} specimens link to images of their sheets in "
        "the herbarium of the Botanic Garden and Botanical Museum Berlin; these images have their own licence. {photos} photos of 1999 are linked to the relevés they "
        "show or may show; each says how sure the match is.",
        "The data were merged in 2026 from the project database and from the vegetation tables of Döring's diploma thesis (2001). Where the two differ, the "
        "record says so. This version replaces an earlier one that had the specimens only.",
        "Known limits: coordinates mark the mountain area and not the plot; {undated} relevés have no exact date; bryophytes and lichens were not recorded.",
    ],
    "keywords": ["vegetation", "phytosociology", "relevé", "Braun-Blanquet", "alpine", "Taurus Mountains", "Türkiye", "herbarium", "Survey", "Specimen"],
    "methods": [
        "Relevés were made with the Braun-Blanquet method and an extended cover-abundance scale between June and August 1999. The protocol table has the details.",
        "Specimens were identified in Berlin, mainly with the Flora of Turkey. Hildemar Scholz checked the grasses, and Gerald Parolly the "
        "other specimens.",
        "In 2026 the project database and the printed vegetation tables were merged by plot and taxon. Where they differ, the thesis was followed in most cases. "
        "Names not accepted are kept as further identifications.",
    ],
    "citation": "Döring M, Tolimir D, Parolly G: PonTaurus 1999: vegetation relevés and herbarium specimens from the high mountains of the Taurus, Türkiye.",
}


def person(tag, name, role=None):
    given, sur = name.rsplit(" ", 1)
    return (f"<{tag}><individualName><givenName>{escape(given)}</givenName><surName>{escape(sur)}</surName></individualName>"
            + (f"<role>{role}</role>" if role else "") + f"</{tag}>")


def document(con):
    one = lambda q: con.execute(q).fetchone()
    count = dict(zip(("releves", "places", "undated"), one(
        "SELECT count(*) FILTER (WHERE is_releve), count(*) FILTER (WHERE NOT is_releve), count(*) FILTER (WHERE is_releve AND date_source IN ('mountain', 'year')) FROM survey.event")))
    count["records"], = one("SELECT count(*) FROM survey.occurrence WHERE source <> 'specimen'")
    count["specimens"], = one("SELECT count(*) FROM survey.specimen")
    count["sheets"], = one("SELECT count(*) FROM survey.sheet")
    count["photos"], = one("SELECT count(*) FROM survey.photo")
    METADATA["abstract"] = [a.format(**{k: f"{v:,}" for k, v in count.items()}) for a in METADATA["abstract"]]
    west, east, north, south, first, last = one("SELECT min(lon), max(lon), max(lat), min(lat), min(date_start), max(date_end) FROM survey.event")
    para = lambda ps: "".join(f"<para>{escape(p)}</para>" for p in ps)
    m = METADATA
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<eml:eml xmlns:eml="https://eml.ecoinformatics.org/eml-2.2.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
  xsi:schemaLocation="https://eml.ecoinformatics.org/eml-2.2.0 https://rs.gbif.org/schema/eml-2.2.0/eml.xsd"
  packageId="{m['id']}/v{m['version']}" system="https://doi.org" xml:lang="en">
  <dataset>
    <alternateIdentifier>{m['id']}</alternateIdentifier>
    <title xml:lang="en">{escape(m['title'])}</title>
    {"".join(person("creator", n) for n in m['creators'])}
    <language>en</language>
    <abstract>{para(m['abstract'])}</abstract>
    <keywordSet>{"".join(f"<keyword>{escape(k)}</keyword>" for k in m['keywords'])}<keywordThesaurus>n/a</keywordThesaurus></keywordSet>
    <intellectualRights><para>This work is licensed under a <ulink url="https://creativecommons.org/licenses/by/4.0/legalcode"><citetitle>Creative Commons Attribution (CC-BY) 4.0 License</citetitle></ulink>.</para></intellectualRights>
    <licensed><licenseName>Creative Commons Attribution 4.0 International</licenseName><url>https://creativecommons.org/licenses/by/4.0/legalcode</url><identifier>CC-BY-4.0</identifier></licensed>
    <coverage>
      <geographicCoverage><geographicDescription>High mountains of the western and central Taurus in southern Türkiye, from Sandras Dağ to the Aladağları. A few relevés and specimens are from the Kaçkar mountains in north-eastern Türkiye, the Aegean coast and southern Italy.</geographicDescription>
        <boundingCoordinates><westBoundingCoordinate>{west}</westBoundingCoordinate><eastBoundingCoordinate>{east}</eastBoundingCoordinate><northBoundingCoordinate>{north}</northBoundingCoordinate><southBoundingCoordinate>{south}</southBoundingCoordinate></boundingCoordinates>
      </geographicCoverage>
      <temporalCoverage><rangeOfDates><beginDate><calendarDate>{first}</calendarDate></beginDate><endDate><calendarDate>{last}</calendarDate></endDate></rangeOfDates></temporalCoverage>
      <taxonomicCoverage><generalTaxonomicCoverage>Vascular plants</generalTaxonomicCoverage><taxonomicClassification><taxonRankName>phylum</taxonRankName><taxonRankValue>Tracheophyta</taxonRankValue></taxonomicClassification></taxonomicCoverage>
    </coverage>
    {person("contact", m['creators'][0])}
    <methods>{"".join(f"<methodStep><description><para>{escape(s)}</para></description></methodStep>" for s in m['methods'])}</methods>
  </dataset>
  <additionalMetadata><metadata><gbif><citation>{escape(m['citation'])}</citation></gbif></metadata></additionalMetadata>
</eml:eml>
"""
