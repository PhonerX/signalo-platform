-- D-11 : protection du suivi des migrations
-- A executer apres chaque migration reussie.

BEGIN;

REVOKE INSERT, UPDATE, DELETE, TRUNCATE
ON TABLE public.schema_version
FROM signalo_app;

GRANT SELECT
ON TABLE public.schema_version
TO signalo_app;

COMMIT;
