"""Tests d'integration PostgreSQL sur instance locale jetable."""

import os
import unittest

import psycopg

from psycopg import sql

from credential_generation import generate_password

from credential_postgres import (
    AUTHORIZED_ROLES,
    validate_role_name,
    initialization_lock,
    inspect_role,
    create_role,
    verify_authentication,
)

@unittest.skipUnless(
    os.environ.get("SIGNALO_LOCAL_POSTGRES_TEST") == "1",
    "Instance PostgreSQL locale jetable requise",
)
class PostgresIntegrationTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.admin = psycopg.connect(
            host="127.0.0.1",
            port=5432,
            dbname="signalo",
            user="postgres",
            password="validation-locale-uniquement",
            autocommit=True,
            connect_timeout=5,
            sslmode="disable",
        )

    @classmethod
    def tearDownClass(cls):

        cls.admin.close()

    def setUp(self):

        for role in AUTHORIZED_ROLES:

            self.admin.execute(
                sql.SQL(
                    "DROP ROLE IF EXISTS {}"
                ).format(sql.Identifier(role))
            )

        self.admin.execute(
            "DROP ROLE IF EXISTS validation_groupe"
        )

    def connector(self, role, password):

        return psycopg.connect(
            host="127.0.0.1",
            port=5432,
            dbname="signalo",
            user=role,
            password=password,
            connect_timeout=5,
            sslmode="disable",
        )

    def test_creation_et_authentification(self):

        for role in AUTHORIZED_ROLES:

            password = generate_password()

            self.assertFalse(
                inspect_role(self.admin, role)
            )

            self.assertTrue(
                create_role(self.admin, role, password)
            )

            self.assertTrue(
                inspect_role(self.admin, role)
            )

            self.assertTrue(
                verify_authentication(
                    self.connector,
                    role,
                    password,
                )
            )

    def test_conservation_mot_de_passe(self):

        role = "signalo_app"

        initial = generate_password()
        replacement = generate_password()

        create_role(self.admin, role, initial)

        with self.assertRaises(ValueError):

            create_role(
                self.admin,
                role,
                replacement,
            )

        self.assertTrue(
            verify_authentication(
                self.connector,
                role,
                initial,
            )
        )

        with self.assertRaises(psycopg.OperationalError):

            verify_authentication(
                self.connector,
                role,
                replacement,
            )

    def test_verificateur_scram(self):

        role = "signalo_app"

        create_role(
            self.admin,
            role,
            generate_password(),
        )

        valid = self.admin.execute(
            """
            SELECT rolpassword LIKE 'SCRAM-SHA-256$%%'
            FROM pg_catalog.pg_authid
            WHERE rolname = %s
            """,
            (role,),
        ).fetchone()[0]

        self.assertTrue(valid)

    def test_role_non_autorise(self):

        for role in (
            "postgres",
            "signalo_admin",
            "autre_compte",
            "",
            None,
        ):

            with self.subTest(role=role):

                with self.assertRaises(ValueError):

                    validate_role_name(role)

                with self.assertRaises(ValueError):

                    create_role(
                        self.admin,
                        role,
                        generate_password(),
                    )

    def test_mot_de_passe_invalide(self):

        with self.assertRaises(ValueError):

            create_role(
                self.admin,
                "signalo_app",
                "invalide",
            )

        self.assertFalse(
            inspect_role(
                self.admin,
                "signalo_app",
            )
        )

    def test_privileges_excessifs(self):

        for role in AUTHORIZED_ROLES:

            create_role(
                self.admin,
                role,
                generate_password(),
            )

            for privilege in (
                "SUPERUSER",
                "CREATEDB",
                "CREATEROLE",
                "REPLICATION",
                "BYPASSRLS",
            ):

                with self.subTest(
                    role=role,
                    privilege=privilege,
                ):

                    self.admin.execute(
                        sql.SQL("ALTER ROLE {} {}").format(
                            sql.Identifier(role),
                            sql.SQL(privilege),
                        )
                    )

                    try:

                        with self.assertRaises(ValueError):

                            inspect_role(self.admin, role)

                    finally:

                        self.admin.execute(
                            sql.SQL(
                                "ALTER ROLE {} {}"
                            ).format(
                                sql.Identifier(role),
                                sql.SQL("NO" + privilege),
                            )
                        )

    def test_appartenance_non_autorisee(self):

        create_role(
            self.admin,
            "signalo_app",
            generate_password(),
        )

        self.admin.execute(
            "CREATE ROLE validation_groupe NOLOGIN"
        )

        self.admin.execute(
            "GRANT validation_groupe TO signalo_app"
        )

        with self.assertRaises(ValueError):

            inspect_role(self.admin, "signalo_app")

    def test_compte_nologin(self):

        create_role(
            self.admin,
            "signalo_app",
            generate_password(),
        )

        self.admin.execute(
            "ALTER ROLE signalo_app NOLOGIN"
        )

        with self.assertRaises(ValueError):

            inspect_role(self.admin, "signalo_app")

    def test_verrou_concurrent(self):

        with psycopg.connect(
            host="127.0.0.1",
            port=5432,
            dbname="signalo",
            user="postgres",
            password="validation-locale-uniquement",
            autocommit=True,
            sslmode="disable",
        ) as second:

            with initialization_lock(self.admin):

                with self.assertRaises(RuntimeError):

                    with initialization_lock(second):

                        self.fail(
                            "Verrou concurrent accepte"
                        )

            with initialization_lock(second):

                self.assertTrue(True)

    def test_liberation_verrou_apres_erreur(self):

        with self.assertRaises(ValueError):

            with initialization_lock(self.admin):

                raise ValueError(
                    "Interruption controlee"
                )

        with initialization_lock(self.admin):

            self.assertTrue(True)

    def test_annulation_transaction(self):

        with self.assertRaises(RuntimeError):

            with self.admin.transaction():

                create_role(
                    self.admin,
                    "signalo_app",
                    generate_password(),
                )

                raise RuntimeError(
                    "Interruption controlee"
                )

        self.assertFalse(
            inspect_role(
                self.admin,
                "signalo_app",
            )
        )

if __name__ == "__main__":
    unittest.main()
