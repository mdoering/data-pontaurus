# Mapping to DwC-DP 1.0

The mapping itself is [`sql/04_dwcdp.sql`](../sql/04_dwcdp.sql), one view per table. This page explains the choices. It follows the
[Braun-Blanquet case study](https://github.com/timrobertson100/dwc-dp-survey/tree/main/braun-blanquet).

| Table | One row is | From |
|---|---|---|
| `event` | a relevé (`survey`), or another place where specimens were collected (`material collection`) | `locality`, `mountain`, `villayet`; table headers |
| `survey` | the survey data of a relevé: plot size, what was recorded | `locality.size`; table headers |
| `survey-target`, `-descriptor`, `survey-survey-target` | the one target: all vascular plants | thesis, chapter 3.1 |
| `occurrence` | a taxon in a relevé, or a specimen from elsewhere | `observation`; vegetation tables |
| `material` | a herbarium specimen | `specimen` |
| `material-identifier` | the address of a specimen in the online herbarium of Berlin | `db/bgbm-sheets.csv` |
| `media`, `material-media` | an image of a herbarium sheet, linked and not copied | `db/bgbm-sheets.csv` |
| `media`, `event-media` | a photo of 1999, and the relevés it shows or may show | `photos/photos.csv`, `photos/plots.csv` |
| `identification` | a name for an occurrence or specimen | `taxon`; vegetation tables, Appendix A |
| `identification-taxon` | the taxon behind a "cf.", "aff." or "or" | `taxon` |
| `identification-agent-role` | who checked the identification of a specimen: Scholz the grasses, Parolly the others | `specimen.confirmed_by` |
| `event-assertion` | aspect, inclination, cover of vegetation, stones and boulders, bedrock, community, variant | `locality`, `soil`; table headers |
| `occurrence-assertion` | life form, chorotype and diagnostic value of the species | `taxon`, `lifeform`, `chorotype`; Appendix A |
| `agent`, `protocol`, `bibliographic-resource`, `event-reference` | people, methods, the thesis and the relevés it prints | thesis, chapter 3 |

## Choices

- **Cover** is in `organismQuantity`, with `organismQuantityType` = `Braun-Blanquet Scale`. The scale is in the protocol `P-RELEVE`.
- **One occurrence per relevé and taxon.** Records that become the same taxon are merged as in `review/merges.csv`. The values of the
  database stay in `occurrenceRemarks` where they differ.
- **Specimens** are evidence only for the occurrence in the relevé they come from. About 1,100 records cite a specimen from another
  relevé, which was used to name the plant. That is in `identificationRemarks`.
- **Sheets in Berlin:** the online herbarium has records of the 1999 trip under all three collectors, each with their own numbers. A sheet counts as one
  of these specimens only if its label says "Herbarium Markus Döring" and number, name and date agree. That is so for 63. Three more (35, 342, 1058) agree in
  number and name but have no image to check, and are not linked. The barcode is in `otherCatalogNumbers`. `berlin_name` in the list is the name
  Berlin uses; it is not in the package.
- **Photos:** `event-media` has no field for doubt, so uncertain links look like sure ones there. The title of the photo in `media` says it instead ("Relevé M81",
  "Probably relevé M82, possibly relevé M80"), and `comments` has the certainty for each relevé with the reasons. `createDate` is the day of the relevé only
  for sure matches, otherwise 1999. Captions from the thesis are in `caption`, in German.
- **Several names:** one identification per occurrence is accepted. The other names in the sources, and the determination of a specimen where it
  differs, are identifications with `isAcceptedIdentification` = `false`.
- **Later identifications** on the sheets in Berlin are further identifications of the same specimen, with their own `identifiedBy` and
  `dateIdentified`. The last one is accepted. The one from the survey keeps its identifier and verifier and says what came later. This changes the
  name of 83 and 108 (*Gagea uliginosa* to *G. bithynica*) and 860 (*Scorzonera rigida* to *S. pygmaea*), and confirms 201 and 1231. Other records of these
  species keep their names. Life form, chorotype and diagnostic value of the renamed ones are still those of the older name, and say so.
- **Uncertain names:** `scientificName` holds what is certain, for example the genus for "Allium cf. scorodoprasum". The full text is in
  `verbatimIdentification`, the qualifier in `taxonFormula`, and the named taxon in `identification-taxon`.
- **Verifiers** are from `specimen.confirmed_by`: Scholz for the grasses, Parolly for all others. They stand for the name the specimen has in the
  database, also where the accepted name is another one. Left out are the 30 unidentified specimens, 718 and 718x72, noted as not identified by
  Scholz, and 1322 (*Stylidium*). The printed labels come from the same database, so they are no further evidence.
- ***Stylidium pilosum*** is published as "Poaceae", with the printed name in `verbatimIdentification`.
- **Specimens without a determination** get `scientificName` = `Tracheophyta`.
- **Life form, chorotype and diagnostic value** are properties of the species. DwC-DP 1.0 has no assertions for taxa, so they are repeated for each
  occurrence in a relevé.
- **Communities** keep their German names. Working names from the database that were never published are marked.
- **Surveyors** are in `event.recordedBy_fk`; there is only one per relevé, so `event-agent-role` is not used.

## Clean-up

- Damaged Turkish letters are repaired (`Þubasý` to `Şubası`); the original text is in `verbatimLocality`.
- Compass points are in English (`NO` to `NE`, `O` to `E`); the assertion remark has the original.
- Coordinates in locality texts such as `37°24´67´´` are read as decimal minutes, as "seconds" above 59 occur. Their uncertainty is at least 1 km and
  covers the point the database has. Points of mountain areas have at least 5 km.
- 35 genera without a family in the database (*Crocus*, *Agrostis* and others) got one.
- Poaceae were filed under Cyperales and Magnoliopsida for part of the names; they are now under Poales and Liliopsida.

## Identifiers

| | Form | Example |
|---|---|---|
| Event | `PonTaurus:<number>` | `PonTaurus:M90` |
| Specimen (`materialEntityID`) | `urn:catalog:BGBM:Pontaurus:<field number>` | `urn:catalog:BGBM:Pontaurus:218` |
| Occurrence with a specimen | `urn:catalog:BGBM:Pontaurus:<field number>` | `urn:catalog:BGBM:Pontaurus:218` |
| Occurrence without | `PonTaurus:<relevé>:<database id>` | `PonTaurus:D1:4603` |
| Occurrence only in the thesis | `PonTaurus:<relevé>:<name>` | `PonTaurus:G313:kobresia-humilis` |

Today's GBIF records have no `occurrenceID`. They have institution, collection and catalogue number, where the catalogue number is the field
number, and the same three as one identifier (`dcterms:identifier`), such as `urn:catalog:BGBM:Pontaurus:218`. All 1,534 specimens keep that
identifier as `materialEntityID`. `materialEntity_pk` (`SP-218`) only links the tables.

An occurrence with a specimen has the identifier of its specimen as `occurrenceID`, so the two are the same text for different things. 101
specimens share 49 occurrences, because two or three specimens of one species come from the same relevé; the occurrence then has the number of
the first. `gbif-id-mapping.csv`, written with the package, gives the specimen and the occurrence for each of today's records.

## Left out

`survey.unpublished` lists every source record that is not in the package, with the reason: empty cells (70), localities with neither
records nor specimens (43), and records that the thesis tables do not have (101).
