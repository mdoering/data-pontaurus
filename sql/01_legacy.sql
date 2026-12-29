-- The 2009 dump exactly as it is, in its own schema.
\set ON_ERROR_STOP on
SET client_min_messages = warning;
DROP SCHEMA IF EXISTS legacy CASCADE;
CREATE SCHEMA legacy;
SET search_path = legacy;
\i db/pontaurus_pg.sql
