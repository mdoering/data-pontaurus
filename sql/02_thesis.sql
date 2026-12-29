-- What the printed thesis says, value by value, with the page it comes from.
SET client_min_messages = warning;
DROP SCHEMA IF EXISTS thesis CASCADE;
CREATE SCHEMA thesis;
SET search_path = thesis;

CREATE TABLE cover_scale (           -- Tab. 3-1
  symbol text PRIMARY KEY, cover text, individuals text, mean_cover numeric, ordinal int);
INSERT INTO cover_scale VALUES
  ('r','<5%','1',0,1), ('+','<5%','2-50',0.5,2), ('1','<5%','6-50',2.5,3), ('1m','<5%','>50',2.5,4),
  ('2a','5-15%','any',10,5), ('2b','15-25%','any',20,6), ('3','25-50%','any',37.5,7),
  ('4','50-75%','any',62.5,8), ('5','>75%','any',87.5,9);

CREATE TABLE area (                  -- Tab. 3-2 and 3-5
  abbreviation text PRIMARY KEY, massif text NOT NULL, description text NOT NULL);
INSERT INTO area VALUES
  ('Kara Göl','Bolkar Dağları','Der Kara Göl mit seiner umliegenden Vegetation'),
  ('Egerkaya','Bolkar Dağları','"Höherliegende Gebiete" südlich der Luftlinie Gölkaya – Tahtakaya, insbesondere im Egerkaya Kar'),
  ('Kara','Bolkar Dağları','Nördlich des Kara Göls bis hinab zur Bauruine des Maden Hotel'),
  ('Maden','Bolkar Dağları','Nördlich des Maden Deresı, vom Hotel Maden abwärts bis 2080m'),
  ('Schwarz','Aladağları','Schwarze Aladağları'),
  ('Kayacik','Aladağları','Kayacık Deresı'),
  ('Yalak','Aladağları','Yalak Deresı'),
  ('Emli','Aladağları','Emli Boğazı'),
  ('Narpiz','Aladağları','Narpiz Deresı');   -- not in Tab. 3-5; used for M114 in table 4-6

CREATE TABLE syntaxon (              -- Appendix C
  name text PRIMARY KEY, authorship text, rank text NOT NULL, parent text, page int NOT NULL);

CREATE TABLE species (               -- Appendix A
  name text PRIMARY KEY, authorship text, family text NOT NULL, chorotype text, life_form text,
  diagnostic text, verbatim text NOT NULL, page int NOT NULL);

CREATE TABLE community (             -- table captions and variant boxes
  veg_table text NOT NULL, box int NOT NULL, community text NOT NULL, variant text,
  fragment boolean NOT NULL DEFAULT false, PRIMARY KEY (veg_table, box));
INSERT INTO community VALUES
  ('4-1',0,'Kobresia humilis-Gesellschaft','Deschampsia caespitosa-Variante',false),
  ('4-1',1,'Kobresia humilis-Gesellschaft','Differentialartenlose Variante',false),
  ('4-1',2,'Kobresia humilis-Gesellschaft','Silene pharnaceifolia-Variante',false),
  ('4-1',3,'Kobresia humilis-Gesellschaft','Silene odontopetala-Variante',false),
  ('4-2',0,'Sesleria phleoides-Basalgesellschaft [Drabo-Androsacetalia]',NULL,false),
  ('4-3',0,'Marrubium heterodon-Gesellschaft',NULL,false),
  ('4-4',0,'Marrubium cephalanthum-Gesellschaft',NULL,false),
  ('4-4',-1,'Marrubium cephalanthum-Gesellschaft',NULL,true),
  ('4-5',0,'Hyperico kotschyani-Erodietum cedrori Quézel 1973',NULL,false),
  ('4-5',-1,'Hyperico kotschyani-Erodietum cedrori Quézel 1973',NULL,true),
  ('4-6',0,'Hypericum crenulatum-Sideritis phlomoides-Gesellschaft',NULL,true),
  ('4-6',1,'Hypericum crenulatum-Sideritis phlomoides-Gesellschaft','Differentialartenlose Untergesellschaft',false),
  ('4-6',2,'Hypericum crenulatum-Sideritis phlomoides-Gesellschaft','Silene caryophylloides subsp. stentoria-Untergesellschaft',false),
  ('4-6',3,'Hypericum crenulatum-Sideritis phlomoides-Gesellschaft',NULL,true);

CREATE TABLE plot (                  -- table headers, verbatim
  plot text PRIMARY KEY, veg_table text NOT NULL, box int NOT NULL, position int NOT NULL, page int NOT NULL,
  locality text REFERENCES area, date text, altitude text, exposition text, inclination text,
  cover_vegetation text, cover_stones text, cover_boulders text, size text, species_count text,
  event_date date, FOREIGN KEY (veg_table, box) REFERENCES community);

CREATE TABLE plot_species (
  plot text NOT NULL REFERENCES plot, name text NOT NULL, cover text NOT NULL REFERENCES cover_scale,
  printed text NOT NULL,             -- as printed; one value is in brackets
  transgressive boolean NOT NULL, block text NOT NULL, veg_table text NOT NULL, page int NOT NULL,
  PRIMARY KEY (plot, name));
