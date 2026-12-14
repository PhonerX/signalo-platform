-- D-11 : separation des privileges PostgreSQL
-- A executer sur la base signalo apres creation des roles.

BEGIN;

REVOKE ALL ON DATABASE signalo FROM PUBLIC;

GRANT CONNECT ON DATABASE signalo
TO signalo_app, signalo_migrate;

REVOKE ALL ON SCHEMA public FROM PUBLIC;

GRANT USAGE ON SCHEMA public
TO signalo_app;

GRANT USAGE, CREATE ON SCHEMA public
TO signalo_migrate;

GRANT SELECT, INSERT, UPDATE
ON ALL TABLES IN SCHEMA public
TO signalo_app;

GRANT USAGE, SELECT
ON ALL SEQUENCES IN SCHEMA public
TO signalo_app;

ALTER DEFAULT PRIVILEGES
FOR ROLE signalo_migrate
IN SCHEMA public
GRANT SELECT, INSERT, UPDATE ON TABLES
TO signalo_app;

ALTER DEFAULT PRIVILEGES
FOR ROLE signalo_migrate
IN SCHEMA public
GRANT USAGE, SELECT ON SEQUENCES
TO signalo_app;

-- Maintenir la protection du suivi des migrations
-- lors d'une nouvelle execution de ce script.

DO $$
BEGIN
    IF to_regclass('public.schema_version') IS NOT NULL THEN

        REVOKE INSERT, UPDATE, DELETE, TRUNCATE
        ON TABLE public.schema_version
        FROM signalo_app;

        GRANT SELECT
        ON TABLE public.schema_version
        TO signalo_app;

    END IF;
END
$$;

COMMIT;
