--liquibase formatted sql

--changeset ontology:0005-seed-roles
insert into app.roles (code, name, description) values
  ('ADMIN',        'Administrator', 'Manages users and roles; can do everything'),
  ('CASE_MANAGER', 'Case manager',  'Creates cases, approves legal basis, confirms collection, closes and archives'),
  ('COUNSEL',      'Counsel',       'Signs off review'),
  ('REVIEWER',     'Reviewer',      'Searches and explores the graph'),
  ('VIEWER',       'Viewer',        'Read only');
--rollback delete from app.roles;

--changeset ontology:0005-seed-users context:dev
-- Local demo users. Password for all: Passw0rd!  (bcrypt cost 10). Skipped when Liquibase runs without the dev context.
insert into app.users (username, display_name, password_hash) values
  ('admin',    'Ada Admin',      '$2b$10$qNihNy1Jasg2RhP.LU4Ft.o6l5KZRbQXcm3gFeAKIgQfHtaRwx9LO'),
  ('manager',  'Maya Manager',   '$2b$10$qNihNy1Jasg2RhP.LU4Ft.o6l5KZRbQXcm3gFeAKIgQfHtaRwx9LO'),
  ('counsel',  'Cole Counsel',   '$2b$10$qNihNy1Jasg2RhP.LU4Ft.o6l5KZRbQXcm3gFeAKIgQfHtaRwx9LO'),
  ('reviewer', 'Riya Reviewer',  '$2b$10$qNihNy1Jasg2RhP.LU4Ft.o6l5KZRbQXcm3gFeAKIgQfHtaRwx9LO');
insert into app.user_roles (user_id, role_code)
select u.id, r.code from app.users u join (values
  ('admin','ADMIN'), ('admin','CASE_MANAGER'), ('admin','COUNSEL'),
  ('manager','CASE_MANAGER'), ('counsel','COUNSEL'), ('reviewer','REVIEWER')) as m(username, code)
  on m.username = u.username join app.roles r on r.code = m.code;
--rollback delete from app.users where username in ('admin','manager','counsel','reviewer');
