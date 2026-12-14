"""Tests des decisions d'initialisation."""

import unittest

from credential_initialization import (
    InitializationAction,
    determine_postgres_action,
    determine_agent_action,
    current_version,
)

class PostgresInitializationTests(unittest.TestCase):

    def test_initialisation(self):

        self.assertEqual(
            determine_postgres_action(False, False),
            InitializationAction.INITIALIZE,
        )

    def test_reprise_apres_interruption(self):

        self.assertEqual(
            determine_postgres_action(True, False),
            InitializationAction.RESUME,
        )

    def test_conservation(self):

        self.assertEqual(
            determine_postgres_action(True, True, True),
            InitializationAction.PRESERVE,
        )

    def test_authentification_invalide(self):

        with self.assertRaises(ValueError):

            determine_postgres_action(True, True, False)

    def test_authentification_non_verifiee(self):

        with self.assertRaises(ValueError):

            determine_postgres_action(True, True)

    def test_compte_sans_secret(self):

        with self.assertRaises(ValueError):

            determine_postgres_action(False, True)

    def test_etat_secret_inconnu(self):

        for value in (None, 0, 1, "false", []):

            with self.subTest():

                with self.assertRaises(ValueError):

                    determine_postgres_action(
                        value, False
                    )

    def test_etat_compte_inconnu(self):

        for value in (None, 0, 1, "true", []):

            with self.subTest():

                with self.assertRaises(ValueError):

                    determine_postgres_action(
                        False, value
                    )

    def test_etat_authentification_invalide(self):

        for value in (0, 1, "true", []):

            with self.subTest():

                with self.assertRaises(ValueError):

                    determine_postgres_action(
                        True, True, value
                    )

    def test_authentification_incoherente(self):

        for secret_exists in (False, True):

            for authentication in (False, True):

                with self.subTest():

                    with self.assertRaises(ValueError):

                        determine_postgres_action(
                            secret_exists,
                            False,
                            authentication,
                        )

class AgentInitializationTests(unittest.TestCase):

    def test_initialisation(self):

        self.assertEqual(
            determine_agent_action(False),
            InitializationAction.INITIALIZE,
        )

    def test_conservation(self):

        self.assertEqual(
            determine_agent_action(True),
            InitializationAction.PRESERVE,
        )

    def test_etat_invalide(self):

        for value in (None, 0, 1, "false"):

            with self.subTest():

                with self.assertRaises(ValueError):

                    determine_agent_action(value)

class SecretVersionTests(unittest.TestCase):

    def test_secret_vide(self):

        self.assertIsNone(
            current_version({
                "VersionIdsToStages": {},
            })
        )

    def test_secret_sans_versions(self):

        self.assertIsNone(current_version({}))

    def test_version_courante(self):

        self.assertEqual(
            current_version({
                "VersionIdsToStages": {
                    "version-1": ["AWSCURRENT"],
                },
            }),
            "version-1",
        )

    def test_version_precedente(self):

        self.assertEqual(
            current_version({
                "VersionIdsToStages": {
                    "ancienne": ["AWSPREVIOUS"],
                    "courante": ["AWSCURRENT"],
                },
            }),
            "courante",
        )

    def test_version_courante_absente(self):

        with self.assertRaises(ValueError):

            current_version({
                "VersionIdsToStages": {
                    "ancienne": ["AWSPREVIOUS"],
                },
            })

    def test_versions_courantes_multiples(self):

        with self.assertRaises(ValueError):

            current_version({
                "VersionIdsToStages": {
                    "version-1": ["AWSCURRENT"],
                    "version-2": ["AWSCURRENT"],
                },
            })

    def test_suppression_programmee(self):

        with self.assertRaises(ValueError):

            current_version({
                "DeletedDate": "2026-12-14",
            })

    def test_rotation_active(self):

        with self.assertRaises(ValueError):

            current_version({
                "RotationEnabled": True,
            })

    def test_version_en_attente(self):

        with self.assertRaises(ValueError):

            current_version({
                "VersionIdsToStages": {
                    "version-1": ["AWSCURRENT"],
                    "version-2": ["AWSPENDING"],
                },
            })

    def test_metadonnees_invalides(self):

        for metadata in (None, [], "secret", 123):

            with self.subTest():

                with self.assertRaises(ValueError):

                    current_version(metadata)

    def test_versions_invalides(self):

        for value in (None, [], "version", 123):

            with self.subTest():

                with self.assertRaises(ValueError):

                    current_version({
                        "VersionIdsToStages": value,
                    })

    def test_etiquettes_invalides(self):

        for value in (None, "AWSCURRENT", [123]):

            with self.subTest():

                with self.assertRaises(ValueError):

                    current_version({
                        "VersionIdsToStages": {
                            "version-1": value,
                        },
                    })

    def test_identifiant_vide(self):

        with self.assertRaises(ValueError):

            current_version({
                "VersionIdsToStages": {
                    "": ["AWSCURRENT"],
                },
            })

if __name__ == "__main__":
    unittest.main()
