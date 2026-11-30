--liquibase formatted sql

--changeset ontology:0006-ingest-progress
-- Progress for the UI bar: files found by the parser, files processed, 0-100, and what is happening now.
alter table docs.ingest_runs
    add column total     integer not null default 0,
    add column processed integer not null default 0,
    add column progress  integer not null default 0 check (progress between 0 and 100),
    add column detail    text not null default '';
--rollback alter table docs.ingest_runs drop column total, drop column processed, drop column progress, drop column detail;
