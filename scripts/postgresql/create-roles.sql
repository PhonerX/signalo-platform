-- D-11 : creation des roles PostgreSQL
-- Initialisation d'une nouvelle base Signalo.
-- Les mots de passe sont configures separement.

BEGIN;

CREATE ROLE signalo_app
WITH LOGIN
NOSUPERUSER
NOCREATEDB
NOCREATEROLE
NOREPLICATION
NOBYPASSRLS;

CREATE ROLE signalo_migrate
WITH LOGIN
NOSUPERUSER
NOCREATEDB
NOCREATEROLE
NOREPLICATION
NOBYPASSRLS;

COMMIT;
