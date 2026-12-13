#!/usr/bin/env python3

"""Protection des permissions apres migration Signalo."""

import os

import psycopg


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():

    database_url = os.environ.get("DATABASE_URL")

    require(
        bool(database_url),
        "Connexion PostgreSQL absente"
    )

    with psycopg.connect(
        database_url,
        connect_timeout=5,
        autocommit=False,
        sslmode="verify-full",
        sslrootcert="/etc/ssl/certs/rds-global-bundle.pem"
    ) as connection:

        with connection.cursor() as cursor:

            cursor.execute(
                "SET LOCAL statement_timeout = '30s'"
            )

            cursor.execute(
                "SET LOCAL lock_timeout = '10s'"
            )

            cursor.execute(
                "SELECT current_database(), current_user"
            )

            database, user = cursor.fetchone()

            require(
                database == "signalo",
                "Base PostgreSQL inattendue"
            )

            require(
                user == "signalo_migrate",
                "Identite PostgreSQL non autorisee"
            )

            print("PASS: Base et identite PostgreSQL conformes")

            cursor.execute("""
                SELECT ssl
                FROM pg_stat_ssl
                WHERE pid = pg_backend_pid()
            """)

            require(
                cursor.fetchone() == (True,),
                "Connexion PostgreSQL non chiffree"
            )

            print("PASS: Connexion PostgreSQL chiffree")

            cursor.execute("""
                SELECT EXISTS (
                    SELECT 1
                    FROM pg_roles
                    WHERE rolname = 'signalo_app'
                )
            """)

            require(
                cursor.fetchone() == (True,),
                "Role applicatif absent"
            )

            cursor.execute("""
                SELECT to_regclass(
                    'public.schema_version'
                ) IS NOT NULL
            """)

            require(
                cursor.fetchone() == (True,),
                "Table de suivi des migrations absente"
            )

            print("PASS: Role applicatif et table presents")

            cursor.execute("""
                REVOKE INSERT, UPDATE, DELETE, TRUNCATE
                ON TABLE public.schema_version
                FROM signalo_app
            """)

            cursor.execute("""
                GRANT SELECT
                ON TABLE public.schema_version
                TO signalo_app
            """)

            print("PASS: Ajustement des permissions execute")

            expected = {
                "SELECT": True,
                "INSERT": False,
                "UPDATE": False,
                "DELETE": False,
                "TRUNCATE": False,
                "TRIGGER": False,
                "REFERENCES": False,
            }

            for privilege, allowed in expected.items():

                cursor.execute("""
                    SELECT has_table_privilege(
                        'signalo_app',
                        'public.schema_version',
                        %s
                    )
                """, (privilege,))

                actual = cursor.fetchone()[0]

                require(
                    actual is allowed,
                    f"Privilege non conforme : {privilege}"
                )

                print(
                    f"PASS: {privilege} = {actual}"
                )

            for privilege in (
                "INSERT",
                "UPDATE",
                "REFERENCES"
            ):

                cursor.execute("""
                    SELECT has_any_column_privilege(
                        'signalo_app',
                        'public.schema_version',
                        %s
                    )
                """, (privilege,))

                require(
                    cursor.fetchone() == (False,),
                    f"Privilege de colonne interdit : {privilege}"
                )

                print(
                    f"PASS: Aucun droit de colonne {privilege}"
                )

    print("PASS: Transaction PostgreSQL validee")
    print("SUCCESS: Permissions post-migration conformes")


if __name__ == "__main__":

    try:
        main()

    except RuntimeError as error:
        raise SystemExit(
            f"FAIL: {error}"
        ) from None

    except Exception:
        raise SystemExit(
            "FAIL: Controle PostgreSQL non abouti"
        ) from None
