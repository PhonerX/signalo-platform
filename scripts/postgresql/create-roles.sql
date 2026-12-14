-- D-11 : creation idempotente des roles PostgreSQL.
-- Les mots de passe sont configures separement.
-- Aucun mot de passe existant n'est modifie.

BEGIN;

DO $$
DECLARE
    role_name text;
BEGIN
    FOREACH role_name IN ARRAY ARRAY[
        'signalo_app',
        'signalo_migrate'
    ]
    LOOP

        IF NOT EXISTS (
            SELECT 1
            FROM pg_catalog.pg_roles
            WHERE rolname = role_name
        ) THEN

            EXECUTE format(
                'CREATE ROLE %I WITH LOGIN NOSUPERUSER
                 NOCREATEDB NOCREATEROLE NOREPLICATION
                 NOBYPASSRLS',
                role_name
            );

            RAISE NOTICE 'Role cree : %', role_name;

        ELSE

            IF EXISTS (
                SELECT 1
                FROM pg_catalog.pg_roles
                WHERE rolname = role_name
                AND (
                    rolsuper
                    OR rolcreatedb
                    OR rolcreaterole
                    OR rolreplication
                    OR rolbypassrls
                    OR NOT rolcanlogin
                )
            ) THEN

                RAISE EXCEPTION
                    'Attributs non conformes : %',
                    role_name;

            END IF;

            RAISE NOTICE
                'Role existant conforme : %',
                role_name;

        END IF;

        IF EXISTS (
            SELECT 1
            FROM pg_catalog.pg_auth_members membership
            JOIN pg_catalog.pg_roles member
                ON member.oid = membership.member
            WHERE member.rolname = role_name
        ) THEN

            RAISE EXCEPTION
                'Appartenance a un autre role interdite : %',
                role_name;

        END IF;

    END LOOP;
END
$$;

COMMIT;
