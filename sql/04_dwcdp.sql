-- The mapping to DwC-DP 1.0: one view per table, columns named after its fields.
-- pontaurus.export writes the views as CSV files; "_" in a view name is "-" in the table name.
DROP SCHEMA IF EXISTS dwcdp CASCADE;
CREATE SCHEMA dwcdp;
SET search_path = dwcdp, survey;

CREATE FUNCTION chorotype(code text) RETURNS text LANGUAGE sql STABLE AS $$
  SELECT string_agg(CASE trim(c.chorotype) WHEN 'Kosmopolitan' THEN 'Cosmopolitan' WHEN 'Irano Turanian' THEN 'Irano-Turanian'
                    ELSE trim(c.chorotype) END, ' / ' ORDER BY p.n)
  FROM regexp_split_to_table(code, '\s*/\s*') WITH ORDINALITY p(part, n)
  JOIN legacy.chorotype c ON trim(c.abbreviation) = p.part WHERE p.part NOT IN ('Unknown', 'spec')
$$;

CREATE FUNCTION diagnostic(german text) RETURNS text LANGUAGE sql IMMUTABLE AS $$
  SELECT CASE
    WHEN german = 'Begleiter' THEN 'companion species'
    WHEN german ~ 'zeiger$' AND german !~ ',' THEN CASE german WHEN 'Feinerdezeiger' THEN 'indicator of fine soil'
      WHEN 'Feuchtezeiger' THEN 'indicator of moisture' ELSE 'indicator of fine soil and moisture' END
    WHEN german ~ '^geogr' THEN 'geographical diagnostic species of the Cilician Taurus'
    ELSE 'diagnostic species of ' || regexp_replace(regexp_replace(replace(replace(replace(german, 'Kennart der ', 'the '),
      ', Feinerde- & Feuchtezeiger', '; indicator of fine soil and moisture'), ', transgr.', ' (transgressive)'),
      'Unterges\.$', 'subcommunity'), 'Ges\.$', 'community')
  END
$$;

CREATE VIEW agent AS
SELECT agent_id AS agent_pk, 'person' AS "agentType", name AS "preferredAgentName", remarks AS "agentRemarks" FROM survey.agent;

CREATE VIEW bibliographic_resource AS
SELECT 'REF-DOERING-2001' AS reference_pk,
  'https://archive.org/details/VegetationskundlicheUntersuchungenInDerHochgebirgsregionDerBolkar' AS "referenceID",
  'thesis' AS "referenceType",
  'Döring, M. (2001): Vegetationskundliche Untersuchungen an Zwerggesträuchen, Gras- und Dornpolsterformationen. In der Hochgebirgsregion der Bolkar Dağları und Aladağları, Taurusgebirge, Türkei. Diplomarbeit, Botanischer Garten und Botanisches Museum, Freie Universität Berlin.' AS "bibliographicCitation",
  'Vegetationskundliche Untersuchungen an Zwerggesträuchen, Gras- und Dornpolsterformationen. In der Hochgebirgsregion der Bolkar Dağları und Aladağları, Taurusgebirge, Türkei' AS title,
  'Markus Döring' AS author, 'AG-DOERING' AS author_fk, '2001' AS issued;

CREATE VIEW protocol AS
SELECT * FROM (VALUES
  ('P-RELEVE', 'sampling', 'Braun-Blanquet relevé with an extended cover-abundance scale',
   'Plots were chosen in the field by physiognomy, in stands as uniform in species composition as possible, so their size varies; it is usually given as 50 to 100 m², and 25 to 100 m² in the data. Mobile scree was kept out of the plots in young grassland. All vascular plants of a plot were recorded with a value that combines abundance and cover: r = 1 individual, cover below 5%; + = 2-50 individuals, below 5%; 1 = 6-50 individuals, below 5%; 1m = more than 50 individuals, below 5%; 2a = cover 5-15%; 2b = 15-25%; 3 = 25-50%; 4 = 50-75%; 5 = more than 75%, any number of individuals. No vegetation layers were told apart, and bryophytes were not recorded, as they are rare in these communities. Plants were collected, numbered, dried and identified in Berlin, mainly with the Flora of Turkey. Header data: elevation (barometric altimeter), aspect (magnetic compass), inclination, cover of the vegetation, of stones (up to 200 mm, gravel included) and of boulders (above 200 mm), and plot size.',
   'Braun-Blanquet, J. (1964). Pflanzensoziologie, 3rd ed. | Barkman, J. J., Doing, H. & Segal, S. (1964). Acta Botanica Neerlandica 13: 394-419. | van der Maarel, E. (1979). Vegetatio 39: 97-114. | Döring, M. (2001), chapter 3.1.'),
  ('P-COLLECTING', 'collecting', 'Plant collecting outside the relevés',
   'Herbarium specimens collected at a place where no relevé was made. Not a complete list of the plants of that place.', NULL),
  ('P-SYNTAXON', 'classification', 'Assignment of the relevés to plant communities',
   'Made after the fieldwork by table work, checked with numerical classification. The units are rankless communities ("Gesellschaft") or existing syntaxa named after the Code of Phytosociological Nomenclature. Fragments are relevés without diagnostic species of the community, placed by their whole species composition.',
   'Döring, M. (2001), chapters 3.3, 3.4 and 4.'),
  ('P-SPECIES-TRAITS', 'literature review', 'Life form, chorotype and diagnostic value of the species',
   'Given per species in Appendix A of the thesis, or in the project database for species that are not listed there; not measured on the plants of the plot. Life forms after Raunkiaer: Ch = chamaephyte, G = geophyte, H = hemicryptophyte, NP = nanophanerophyte, P = phanerophyte, T = therophyte; acanth = thorny, bulb = with bulbs, caesp = tufted, frut = shrubby, herb = herbaceous, pulv = cushion-forming, rep and rept = creeping, rhiz = with rhizomes, ros = with a rosette, sapr = saprophytic or parasitic, scand = climbing, scap = with an upright shaft, sem = stem leafy throughout, succ = succulent, suffr = half-shrubby. Chorotypes are from the literature. The diagnostic value is that of the species within the communities of the Astragalo-Brometea.',
   'Döring, M. (2001), chapters 3.3 and 3.6 and Appendix A.')
) v(protocol_pk, "protocolType", "protocolName", "protocolDescription", "protocolReferences");

CREATE VIEW event AS
SELECT e.event_id AS event_pk, e.event_id AS "eventID",
  CASE WHEN is_releve THEN 'P-RELEVE' ELSE 'P-COLLECTING' END AS "eventProtocol_fk",
  CASE WHEN is_releve THEN 'Relevé ' ELSE 'Collecting place ' END || number AS "preferredEventName",
  CASE WHEN is_releve THEN 'survey' ELSE 'material collection' END AS "eventCategory",
  CASE WHEN is_releve THEN 'relevé' ELSE 'plant collecting' END AS "eventType",
  'PonTaurus' AS "datasetName", number AS "fieldNumber", agent_id AS "recordedBy_fk",
  CASE WHEN date_source = 'year' THEN '1999' WHEN date_start = date_end THEN date_start::text
       ELSE date_start || '/' || date_end END AS "eventDate",
  verbatim_locality AS "verbatimLocality", verbatim_elevation AS "verbatimElevation", verbatim_coordinates AS "verbatimCoordinates",
  CASE WHEN is_releve THEN true END AS "isVegetationCoverReported",
  CASE WHEN veg_table IS NOT NULL THEN 'Döring, M. (2001), vegetation table ' || veg_table END AS "eventReferences",
  nullif(concat_ws(' ',
    CASE date_source WHEN 'mountain' THEN 'The date of this relevé is not recorded. The interval covers the dated fieldwork on the same massif.'
                     WHEN 'year' THEN 'Only the year is known.' END), '') AS "eventRemarks",
  CASE country_code WHEN 'IT' THEN 'Europe' ELSE 'Asia' END AS continent, country, country_code AS "countryCode", province AS "stateProvince", locality, massif AS "namedPlace",
  elevation_min AS "minimumElevationInMeters", elevation_max AS "maximumElevationInMeters",
  lat AS "decimalLatitude", lon AS "decimalLongitude", uncertainty AS "coordinateUncertaintyInMeters",
  concat(georeference_remarks, CASE WHEN lat IS NOT NULL THEN ' The geodetic datum is not known.' END) AS "georeferenceRemarks"
FROM survey.event e;

CREATE VIEW event_reference AS
SELECT 'REF-DOERING-2001' AS reference_fk, event_id AS event_fk, 'published in' AS "relationshipType"
FROM survey.event WHERE veg_table IS NOT NULL;

CREATE VIEW survey AS
SELECT event_id || ':survey' AS survey_pk, event_id || ':survey' AS "surveyID", event_id AS event_fk, 'arealPlot' AS "surveySiteType",
  1 AS "siteCount", CASE WHEN size IS NOT NULL THEN 'm²' END AS "totalAreaSampledUnit", size AS "totalAreaSampledValue",
  false AS "isAbsenceReported", false AS "hasNonTargetTaxa", 'restrictedSearch' AS "inventoryTypes",
  true AS "isAbundanceReported", false AS "isAbundanceCapReported",
  EXISTS (SELECT 1 FROM specimen JOIN survey.occurrence o USING (occurrence_id) WHERE o.event_id = e.event_id) AS "hasVouchers",
  CASE WHEN EXISTS (SELECT 1 FROM specimen JOIN survey.occurrence o USING (occurrence_id) WHERE o.event_id = e.event_id) THEN 'BGBM' END AS "voucherInstitutions",
  'P-RELEVE' AS "samplingProtocol_fk", size AS "sampleSizeValue", CASE WHEN size IS NOT NULL THEN 'square metre' END AS "sampleSizeUnit",
  agent_id AS "samplingPerformedBy_fk", false AS "isSamplingEffortReported"
FROM survey.event e WHERE is_releve;

CREATE VIEW survey_target AS
SELECT 'ST-VASCULAR-PLANTS' AS "surveyTarget_pk", 'All vascular plants of the plot' AS "surveyTargetDescription",
  true AS "isSurveyTargetFullyReported", 'Bryophytes and lichens were not recorded.' AS "surveyTargetRemarks";

CREATE VIEW survey_target_descriptor AS
SELECT 'ST-VASCULAR-PLANTS' AS "surveyTarget_fk", 'taxon' AS "surveyTargetType", 'Tracheophyta' AS "surveyTargetValue", 'include' AS "includeOrExclude";

CREATE VIEW survey_survey_target AS
SELECT survey_pk AS survey_fk, 'ST-VASCULAR-PLANTS' AS "surveyTarget_fk" FROM dwcdp.survey;

CREATE VIEW occurrence AS
SELECT occurrence_id AS occurrence_pk, occurrence_id AS "occurrenceID", o.event_id AS event_fk,
  CASE WHEN e.is_releve THEN 'P-RELEVE' ELSE 'P-COLLECTING' END AS "occurrenceProtocol_fk",
  CASE WHEN o.source <> 'specimen' THEN 'ST-VASCULAR-PLANTS' END AS "surveyTarget_fk",
  nullif(cover, 'a') AS "organismQuantity", CASE WHEN cover <> 'a' THEN 'Braun-Blanquet Scale' END AS "organismQuantityType",
  'detected' AS "occurrenceStatus",
  nullif(concat_ws(' ',
    CASE WHEN cover = 'a' THEN 'Recorded with the code "a", whose meaning is no longer known, so no cover value is given.' END,
    CASE WHEN e.is_releve AND o.source = 'specimen' THEN 'Collected on the plot, but ' || coalesce(
      (SELECT 'left out of the relevé in the thesis. Value in the project database: ' || string_agg(split_part(u.value, ': ', 2), ' and ' ORDER BY u.id) || '.'
       FROM unpublished u WHERE u.source = 'observation' AND u.plot = e.number AND split_part(u.value, ': ', 1) = o.name AND u.reason LIKE 'not in the thesis%'),
      'not listed in the relevé.') END,
    CASE WHEN o.source = 'db' AND e.veg_table IS NOT NULL THEN 'In the project database, but not in vegetation table ' || e.veg_table || ' of the thesis.' END,
    CASE WHEN o.source = 'thesis' AND left(e.number, 1) <> 'G' THEN 'In vegetation table ' || e.veg_table || ' of the thesis, but not in the project database.' END,
    CASE WHEN db_covers IS NOT NULL THEN 'Value in the project database: ' || replace(db_covers, '/', ' and ') || '.' END), '') AS "occurrenceRemarks"
FROM survey.occurrence o JOIN survey.event e USING (event_id);

-- materialEntityID is the identifier the specimen already has on GBIF
CREATE VIEW material AS
SELECT 'SP-' || field_number AS "materialEntity_pk", 'urn:catalog:BGBM:Pontaurus:' || field_number AS "materialEntityID", o.event_id AS "collectionEvent_fk", occurrence_id AS "evidenceForOccurrence_fk",
  'preserved' AS "materialEntityCategory", 'herbarium specimen' AS "materialEntityType",
  'BGBM' AS "institutionCode", 'Pontaurus' AS "collectionCode", field_number AS "catalogNumber", sheet.barcode AS "otherCatalogNumbers", field_number AS "collectorNumber",
  'AG-DOERING' AS "collectedBy_fk", 'dried' AS preparations
FROM specimen JOIN survey.occurrence o USING (occurrence_id) LEFT JOIN sheet USING (field_number);

-- The same specimens in the online herbarium of Berlin; the address is also their occurrenceID in that dataset on GBIF.
CREATE VIEW material_identifier AS
SELECT 'SP-' || field_number AS "materialEntity_fk", url AS identifier, 'CETAF stable identifier' AS "identifierType" FROM sheet;

-- How sure a photo is matched with a relevé has no field of its own, so it is in the title and in the comments.
CREATE VIEW photo_match AS
WITH level AS (
  SELECT photo, certainty, array_position(ARRAY['high', 'medium', 'low'], certainty) AS n,
    string_agg(plot, ', ' ORDER BY left(plot, 1), substring(plot FROM 2)::int) AS plots, count(*) AS many
  FROM photo_plot GROUP BY photo, certainty),
named AS (
  SELECT photo, n, CASE certainty WHEN 'high' THEN 'relevé' WHEN 'medium' THEN 'probably relevé' ELSE 'possibly relevé' END
    || CASE WHEN many > 1 THEN 's ' ELSE ' ' END || plots AS label FROM level),
reason AS (SELECT DISTINCT photo, evidence FROM photo_plot)
SELECT photo, (SELECT upper(left(l, 1)) || substring(l FROM 2) FROM (SELECT string_agg(label, ', ' ORDER BY n) AS l FROM named WHERE named.photo = p.photo) t) AS title,
  'Certainty of the match: ' || (SELECT string_agg(plot || ' ' || certainty, ', ' ORDER BY array_position(ARRAY['high', 'medium', 'low'], certainty), left(plot, 1), substring(plot FROM 2)::int)
    FROM photo_plot x WHERE x.photo = p.photo) || '. ' || (SELECT string_agg(evidence, ' ' ORDER BY evidence) FROM reason WHERE reason.photo = p.photo) AS comments
FROM photo p;

CREATE VIEW media AS
SELECT 'IMG-' || replace(barcode, ' ', '') || '-' || n AS media_pk, image AS "mediaID", 'StillImage' AS "mediaType",
  'Herbarium sheet ' || barcode || CASE WHEN cardinality(images) > 1 THEN ', image ' || n || ' of ' || cardinality(images) ELSE '' END AS title,
  NULL AS caption, NULL AS "createDate", NULL AS "resourceCreationTechnique",
  image AS "accessURI", 'image/jpeg' AS format, NULL::int AS "pixelXDimension", NULL::int AS "pixelYDimension", NULL AS "hashFunction", NULL AS "hashValue", url AS "furtherInformationURL",
  'Botanic Garden and Botanical Museum Berlin' AS owner, 'https://creativecommons.org/licenses/by-nc-sa/4.0/' AS license,
  'The Botanic Garden and Botanical Museum Berlin states CC BY-NC-SA 4.0 in its image manifests and CC BY-SA 3.0 on GBIF. The stricter licence is given here.' AS comments
FROM sheet, unnest(images) WITH ORDINALITY i(image, n)
UNION ALL
SELECT 'PHOTO-' || photo, address, 'StillImage', m.title,
  CASE WHEN thesis_photo = 'cover' THEN 'Cover photo of the thesis: ' ELSE 'Photo ' || thesis_photo || ' of the thesis: ' END || thesis_caption, taken,
  CASE WHEN original_file IS NULL THEN 'Taken from the PDF of the thesis' ELSE 'Colour slide, scanned and reduced to 2,000 pixels' END,
  address, 'image/jpeg', width, height, 'SHA-256', sha256, 'https://github.com/mdoering/data-pontaurus/tree/main/photos',
  'Markus Döring', license, m.comments
FROM photo JOIN photo_match m USING (photo), LATERAL (SELECT 'https://raw.githubusercontent.com/mdoering/data-pontaurus/main/photos/' || file AS address) a;

CREATE VIEW event_media AS
SELECT 'PHOTO-' || photo AS media_fk, event_id AS event_fk FROM photo_plot JOIN survey.event ON number = plot;

CREATE VIEW material_media AS
SELECT m.media_pk AS media_fk, 'SP-' || field_number AS "materialEntity_fk" FROM sheet JOIN dwcdp.media m ON m."furtherInformationURL" = sheet.url;

-- The last identification on the sheet of a specimen, and how it relates to the name in the survey.
CREATE VIEW latest AS
SELECT DISTINCT ON (field_number) field_number, d.name, o.occurrence_id, o.name AS former, d.name <> o.name AS renamed,
  CASE WHEN d.name <> o.name THEN 'Later redetermined as ' || d.name || '.' ELSE 'Later confirmed.' END AS remark
FROM determination d JOIN specimen s USING (field_number) JOIN survey.occurrence o USING (occurrence_id) ORDER BY field_number, position DESC;

-- One accepted name per occurrence; other names of the sources and of the specimens are kept as not accepted.
-- Later identifications come on top: the last one is accepted, and the name of the survey stays as the older one.
CREATE VIEW names AS
WITH own AS (SELECT *, row_number() OVER (PARTITION BY occurrence_id ORDER BY specimen_id) AS n FROM specimen),
compared AS (SELECT c.occurrence_id, string_agg(field_number || CASE WHEN renamed THEN ' (later redetermined as ' || l.name || ')' ELSE '' END, ', ' ORDER BY field_number) AS numbers
  FROM compared_specimen c LEFT JOIN latest l USING (field_number) GROUP BY 1)
SELECT o.occurrence_id || ':id' AS id, o.occurrence_id, own.field_number, o.name, l.field_number IS NULL AS accepted, e.agent_id AS by, NULL AS by_name, NULL AS date,
  CASE WHEN own.name = o.name THEN own.confirmed_by END AS confirmed_by,
  nullif(concat_ws(' ', CASE WHEN numbers IS NOT NULL THEN 'Identified with the help of specimen ' || numbers || ', collected elsewhere during the survey.' END, l.remark), '') AS remark
FROM survey.occurrence o JOIN survey.event e USING (event_id)
LEFT JOIN own ON own.occurrence_id = o.occurrence_id AND own.n = 1 LEFT JOIN compared c ON c.occurrence_id = o.occurrence_id
LEFT JOIN latest l ON l.field_number = own.field_number
UNION ALL
SELECT 'SP-' || field_number || ':id', NULL, field_number, o.name, l.field_number IS NULL, 'AG-DOERING', NULL, NULL, CASE WHEN own.name = o.name THEN confirmed_by END, l.remark
FROM own JOIN survey.occurrence o USING (occurrence_id) LEFT JOIN latest l USING (field_number) WHERE n > 1
UNION ALL
SELECT 'SP-' || field_number || ':id:later-' || row_number() OVER w, CASE WHEN n = 1 THEN occurrence_id END, field_number, d.name,
  row_number() OVER w = count(*) OVER (PARTITION BY field_number), NULL, identified_by, date, NULL, remarks
FROM determination d JOIN own USING (field_number) WINDOW w AS (PARTITION BY field_number ORDER BY position)
UNION ALL
SELECT occurrence_id || ':id:' || row_number() OVER (PARTITION BY occurrence_id ORDER BY f.name), occurrence_id, NULL, f.name, false, e.agent_id, NULL, NULL, NULL,
  CASE f.source WHEN 'db' THEN 'Name in the project database.' ELSE 'Name in the thesis.' END
FROM former_name f JOIN survey.occurrence USING (occurrence_id) JOIN survey.event e USING (event_id)
UNION ALL
SELECT 'SP-' || s.field_number || ':id:db', NULL, s.field_number, s.name, false, 'AG-DOERING', NULL, NULL, confirmed_by, 'Name of the specimen in the project database.'
FROM specimen s JOIN survey.occurrence o USING (occurrence_id) WHERE s.name <> o.name AND s.name !~ '^noch unbestimmt';

CREATE VIEW identification AS
SELECT id AS identification_pk, CASE WHEN field_number IS NOT NULL THEN 'SP-' || field_number END AS "materialEntity_fk",
  occurrence_id AS occurrence_fk, n.name AS "verbatimIdentification", accepted AS "isAcceptedIdentification", formula AS "taxonFormula",
  by_name AS "identifiedBy", by AS "identifiedBy_fk", date AS "dateIdentified", nullif(concat_ws(' ', upper(left(t.remarks, 1)) || substr(t.remarks, 2) || '.', remark), '') AS "identificationRemarks",
  scientific_name AS "scientificName", authorship AS "scientificNameAuthorship", rank AS "taxonRank",
  kingdom, phylum, class, "order", family, genus, specific_epithet AS "specificEpithet", infraspecific_epithet AS "infraspecificEpithet",
  'ICN' AS "nomenclaturalCode"
FROM names n JOIN taxon t ON t.name = n.name;

CREATE VIEW identification_taxon AS
SELECT id AS identification_fk, position AS "taxonSortOrder", t.scientific_name AS "scientificName",
  t.authorship AS "scientificNameAuthorship", t.rank AS "taxonRank"
FROM names n JOIN named_taxon t ON t.name = n.name;

CREATE VIEW identification_agent_role AS
SELECT id AS identification_fk, confirmed_by AS agent_fk, 'verifier' AS "agentRole", 1 AS "agentRoleOrder" FROM names WHERE confirmed_by IS NOT NULL;

CREATE VIEW event_assertion AS
SELECT event_id || ':' || key AS "assertionID", event_id AS event_fk, type AS "assertionType", 'http://rs.gbif.org/terms/1.0/' || term AS "assertionTypeIRI",
  value AS "assertionValue", unit AS "assertionUnit", a.by AS "assertionBy_fk", protocol AS "assertionProtocol_fk", reference AS "assertionReferences", remark AS "assertionRemarks"
FROM survey.event e, LATERAL (VALUES
  ('aspect', 'aspect', 'aspect', aspect, NULL, agent_id, 'P-RELEVE', NULL,
    CASE WHEN aspect <> verbatim_aspect THEN 'Written as ' || verbatim_aspect || ' in the source.' END),
  ('inclination', 'inclination', 'inclinationInDegrees', inclination, 'degrees', agent_id, 'P-RELEVE', NULL, NULL),
  ('cover', 'total cover', 'coverTotalInPercentage', cover_vegetation, '%', agent_id, 'P-RELEVE', NULL, NULL),
  ('stones', 'cover of stones', NULL, cover_stones, '%', agent_id, 'P-RELEVE', NULL, NULL),
  ('boulders', 'cover of boulders', NULL, cover_boulders, '%', agent_id, 'P-RELEVE', NULL, NULL),
  ('bedrock', 'bedrock', NULL, bedrock, NULL, agent_id, NULL, NULL, 'Field note: ' || soil),
  ('syntaxon', 'syntaxon', 'syntaxonName', community, NULL, 'AG-DOERING', 'P-SYNTAXON',
    CASE WHEN community_source = 'thesis' THEN 'Döring, M. (2001), vegetation table ' || veg_table END,
    CASE WHEN community_source = 'db' THEN 'Working name in the project database, not published.' WHEN is_fragment THEN 'Fragment of the community.' END),
  ('variant', 'variant or subcommunity', NULL, variant, NULL, 'AG-DOERING', 'P-SYNTAXON', 'Döring, M. (2001), vegetation table ' || veg_table, NULL)
) a(key, type, term, value, unit, by, protocol, reference, remark)
WHERE value IS NOT NULL;

CREATE VIEW occurrence_assertion AS
SELECT o.occurrence_id || ':' || key AS "assertionID", o.occurrence_id AS occurrence_fk, type AS "assertionType", value AS "assertionValue",
  'AG-DOERING' AS "assertionBy_fk", 'P-SPECIES-TRAITS' AS "assertionProtocol_fk", CASE WHEN s.name IS NOT NULL THEN 'Döring, M. (2001), Appendix A' END AS "assertionReferences",
  nullif(concat_ws(' ', a.remark, 'Given for ' || l.former || ', the name before the redetermination.'), '') AS "assertionRemarks"
FROM survey.occurrence o JOIN survey.event e USING (event_id) JOIN taxon t USING (name) LEFT JOIN thesis.species s ON s.name = t.name
LEFT JOIN latest l ON l.occurrence_id = o.occurrence_id AND l.renamed, LATERAL (VALUES
  ('life-form', 'life form', t.life_form, NULL),
  ('chorotype', 'chorotype', chorotype(t.chorotype), 'Written as ' || t.chorotype || ' in the source.'),
  ('diagnostic', 'diagnostic value', CASE WHEN veg_table IS NOT NULL THEN diagnostic(t.diagnostic) END, 'Written as ' || t.diagnostic || ' in the source.')
) a(key, type, value, remark)
WHERE e.is_releve AND value IS NOT NULL;
