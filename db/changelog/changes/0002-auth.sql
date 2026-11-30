--liquibase formatted sql

--changeset ontology:0002-auth
create table app.roles (
    code        text primary key,
    name        text not null,
    description text not null default ''
);

create table app.users (
    id            uuid primary key default gen_random_uuid(),
    username      text not null unique,
    display_name  text not null,
    password_hash text not null,           -- bcrypt
    active        boolean not null default true,
    created_at    timestamptz not null default now()
);

create table app.user_roles (
    user_id   uuid not null references app.users(id) on delete cascade,
    role_code text not null references app.roles(code),
    primary key (user_id, role_code)
);
--rollback drop table app.user_roles; drop table app.users; drop table app.roles;
