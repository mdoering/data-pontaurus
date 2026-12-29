-- The reconciled data: database and thesis merged with the decisions in review/. Filled by pontaurus.survey
DROP SCHEMA IF EXISTS survey CASCADE;
CREATE SCHEMA survey;
SET search_path = survey;

CREATE TABLE agent (
  agent_id text PRIMARY KEY,
  name     text NOT NULL,
  prefix   text UNIQUE,              -- of the plot numbers
  remarks  text
);

CREATE TABLE taxon (                 -- one row per name as used
  name                 text PRIMARY KEY,
  scientific_name      text NOT NULL,  -- without authorship and qualifier
  authorship           text,
  rank                 text NOT NULL,
  formula              text NOT NULL,
  remarks              text,
  genus                text,
  specific_epithet     text,
  infraspecific_epithet text,
  family text, "order" text, class text, phylum text, kingdom text,
  life_form text, chorotype text,      -- thesis, appendix A; otherwise database
  diagnostic text                      -- thesis, appendix A
);

CREATE TABLE named_taxon (           -- the taxa of cf., aff. and "or" names
  name text REFERENCES taxon, position int, scientific_name text NOT NULL, authorship text, rank text NOT NULL,
  PRIMARY KEY (name, position)
);

CREATE TABLE event (                 -- relevés, and other places where specimens were collected
  event_id     text PRIMARY KEY,
  number       text NOT NULL UNIQUE,
  is_releve    boolean NOT NULL,
  agent_id     text NOT NULL REFERENCES agent,
  date_start   date, date_end date,
  date_source  text NOT NULL,          -- thesis, specimen, mountain, year
  massif       text, mountain text, province text, country text, country_code text,
  locality     text, verbatim_locality text,
  elevation_min int, elevation_max int, verbatim_elevation text,
  lat numeric, lon numeric, uncertainty int, verbatim_coordinates text, georeference_remarks text,
  aspect text, verbatim_aspect text, inclination text,
  cover_vegetation text, cover_stones text, cover_boulders text, size text,
  bedrock text, soil text,             -- soil is the field note, in German
  community text, variant text, is_fragment boolean, community_source text,
  veg_table text, page int             -- where the thesis prints the plot
);

CREATE TABLE occurrence (
  occurrence_id text PRIMARY KEY,
  event_id      text NOT NULL REFERENCES event,
  name          text NOT NULL REFERENCES taxon,
  cover         text,
  source        text NOT NULL,         -- both, db, thesis, specimen
  observations  int[] NOT NULL,        -- legacy.observation
  db_covers     text,                  -- where they differ from cover
  UNIQUE (event_id, name)
);

CREATE TABLE former_name (             -- other names the sources use for an occurrence
  occurrence_id text REFERENCES occurrence, name text REFERENCES taxon, source text NOT NULL,
  PRIMARY KEY (occurrence_id, name)
);

CREATE TABLE specimen (
  field_number  text PRIMARY KEY,
  specimen_id   int NOT NULL UNIQUE,
  occurrence_id text NOT NULL REFERENCES occurrence,
  name          text NOT NULL REFERENCES taxon,   -- determination in the database
  confirmed_by  text REFERENCES agent
);

CREATE TABLE compared_specimen (       -- specimens from elsewhere that a record was identified with
  occurrence_id text REFERENCES occurrence, field_number text REFERENCES specimen,
  PRIMARY KEY (occurrence_id, field_number)
);

CREATE TABLE sheet (                   -- specimens found in the online herbarium of Berlin, from db/bgbm-sheets.csv
  field_number  text PRIMARY KEY REFERENCES specimen,
  barcode       text NOT NULL UNIQUE,
  berlin_number text,                  -- the collector's number as entered in Berlin
  berlin_name   text NOT NULL,
  gbif_key      bigint NOT NULL UNIQUE,
  url           text NOT NULL UNIQUE,
  images        text[] NOT NULL
);

CREATE TABLE determination (           -- later identifications on these sheets, from db/bgbm-determinations.csv
  position      int PRIMARY KEY,       -- the last one of a specimen is accepted
  field_number  text NOT NULL REFERENCES sheet,
  name          text NOT NULL REFERENCES taxon,
  identified_by text NOT NULL,
  date          text,                  -- as precise as on the sheet
  remarks       text
);

CREATE TABLE photo (                   -- photos of the relevés, from photos/photos.csv
  photo            text PRIMARY KEY,
  file             text NOT NULL UNIQUE,
  source           text NOT NULL,
  original_file    text,
  album            text,               -- slide box, as an album of the photo library
  place_in_library text,               -- place and date in the library are estimates made when scanning
  date_in_library  text,
  taken            text NOT NULL,      -- the day only where the match is sure
  photographer     text,
  license          text NOT NULL,
  width            int NOT NULL,
  height           int NOT NULL,
  sha256           text NOT NULL,
  thesis_photo     text,
  thesis_page      text,
  thesis_caption   text
);

CREATE TABLE photo_plot (              -- which relevé a photo shows, from photos/plots.csv
  photo     text REFERENCES photo,
  plot      text REFERENCES event (number),
  certainty text NOT NULL CHECK (certainty IN ('high', 'medium', 'low')),
  film      text,                      -- picture numbers of the relevé in the project database
  picture   text,
  evidence  text NOT NULL,
  PRIMARY KEY (photo, plot)
);

CREATE TABLE unpublished (             -- source records left out, and why
  source text NOT NULL, id text NOT NULL, plot text, value text, reason text NOT NULL,
  PRIMARY KEY (source, id)
);
