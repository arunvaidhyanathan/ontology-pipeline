--liquibase formatted sql

--changeset ontology:0003-cases
create table app.cases (
    id              uuid primary key default gen_random_uuid(),
    name            text not null,
    description     text not null default '',
    legal_basis_ref text not null,
    status          text not null default 'DRAFT'
                    check (status in ('DRAFT','OPEN','COLLECTING','REVIEW','CLOSED','ARCHIVED')),
    process_id      text,
    created_by      text not null,
    created_at      timestamptz not null default now(),
    updated_at      timestamptz not null default now()
);

-- Every workflow step, written by case-service in the same transaction as the state change.
create table app.case_events (
    id         bigserial primary key,
    case_id    uuid not null references app.cases(id) on delete cascade,
    event_key  text not null unique,         -- idempotency key
    type       text not null,                -- STATE_CHANGED | TASK_COMPLETED | SIGNAL
    state      text,
    task_key   text,
    outcome    text,
    reason     text,
    actor      text not null,
    at         timestamptz not null default now()
);
create index case_events_case_idx on app.case_events (case_id, at);
--rollback drop table app.case_events; drop table app.cases;
