--liquibase formatted sql

--changeset ontology:0004-documents
create table docs.ingest_runs (
    id          uuid primary key default gen_random_uuid(),
    case_id     uuid not null references app.cases(id) on delete cascade,
    status      text not null default 'RUNNING' check (status in ('RUNNING','DONE','FAILED')),
    mailboxes   text[] not null default '{}',
    max_messages integer not null default 0,
    messages    integer not null default 0,
    entities    integer not null default 0,
    embedded    integer not null default 0,
    stage       text not null default 'parse',
    error       text,
    started_by  text not null,
    started_at  timestamptz not null default now(),
    finished_at timestamptz
);

create table docs.messages (
    case_id     uuid not null references app.cases(id) on delete cascade,
    id          text not null,                -- sha256 of the raw file
    mailbox     text not null,
    folder      text not null,
    path        text not null,
    message_id  text,
    sent_at     timestamptz,
    subject     text not null default '',
    from_email  text,
    from_name   text,
    to_emails   text[] not null default '{}',
    cc_emails   text[] not null default '{}',
    bcc_emails  text[] not null default '{}',
    body        text not null default '',
    tsv         tsvector generated always as (
                  setweight(to_tsvector('english', coalesce(subject, '')), 'A') ||
                  setweight(to_tsvector('english', left(body, 200000)), 'B')) stored,
    primary key (case_id, id)
);
create index messages_tsv_idx on docs.messages using gin (tsv);
create index messages_from_idx on docs.messages (case_id, from_email);
create index messages_sent_idx on docs.messages (case_id, sent_at);

create table docs.entities (
    case_id  uuid not null references app.cases(id) on delete cascade,
    id       text not null,                   -- '<kind>:<normalised name>'
    kind     text not null,                   -- PERSON | ORG | GPE | MONEY | PRODUCT | EVENT | LAW
    name     text not null,
    mentions integer not null default 0,
    primary key (case_id, id)
);
create index entities_name_trgm_idx on docs.entities using gin (name gin_trgm_ops);

create table docs.message_entities (
    case_id    uuid not null,
    message_id text not null,
    entity_id  text not null,
    mentions   integer not null default 1,
    primary key (case_id, message_id, entity_id),
    foreign key (case_id, message_id) references docs.messages (case_id, id) on delete cascade,
    foreign key (case_id, entity_id) references docs.entities (case_id, id) on delete cascade
);

-- One chunk per message part; EMBED_DIM in .env must match vector(768).
create table docs.chunks (
    case_id    uuid not null,
    message_id text not null,
    seq        integer not null,
    text       text not null,
    embedding  vector(768),
    primary key (case_id, message_id, seq),
    foreign key (case_id, message_id) references docs.messages (case_id, id) on delete cascade
);
create index chunks_embedding_idx on docs.chunks using hnsw (embedding vector_cosine_ops);
--rollback drop table docs.chunks; drop table docs.message_entities; drop table docs.entities; drop table docs.messages; drop table docs.ingest_runs;
