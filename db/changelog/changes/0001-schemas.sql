--liquibase formatted sql

--changeset ontology:0001-schemas
-- app: users, roles, cases. docs: parsed mail, entities, vectors. flowable: owned by the Flowable engine.
create schema if not exists app;
create schema if not exists docs;
create schema if not exists flowable;
create extension if not exists vector;
create extension if not exists pg_trgm;
--rollback drop schema flowable cascade; drop schema docs cascade; drop schema app cascade;
