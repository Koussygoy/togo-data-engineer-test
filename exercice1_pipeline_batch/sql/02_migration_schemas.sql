BEGIN;

CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS core;
CREATE SCHEMA IF NOT EXISTS quarantaine;

ALTER TABLE public.imports
SET SCHEMA staging;

ALTER TABLE public.raw_releves
SET SCHEMA staging;

ALTER TABLE public.price_observations
SET SCHEMA core;

ALTER TABLE public.quarantine_records
SET SCHEMA quarantaine;

COMMIT;