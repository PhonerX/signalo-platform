"""Tests hors ligne de l'adaptateur Secrets Manager."""

import json
import unittest

from types import SimpleNamespace
from unittest.mock import Mock

from credential_generation import generate_password
from credential_secrets import ProductionSecrets


ACCOUNT = "123456789012"
COMPONENT = "postgres-application"

SECRET_NAME = f"signalo/prod/{COMPONENT}"

SECRET_ARN = (
    f"arn:aws:secretsmanager:eu-west-3:"
    f"{ACCOUNT}:secret:{SECRET_NAME}-ABC123"
)


class ProductionSecretsTests(unittest.TestCase):

    def setUp(self):

        self.client = Mock()

        self.client.meta.region_name = "eu-west-3"

        self.adapter = ProductionSecrets(
            self.client,
            ACCOUNT,
        )

        self.payload = {
            "username": "signalo_app",
            "password": generate_password(),
            "host": "signalo-prod-postgres.example",
            "port": 5432,
            "dbname": "signalo",
        }

        self.metadata = {
            "Name": SECRET_NAME,
            "ARN": SECRET_ARN,
            "VersionIdsToStages": {},
        }

        self.client.describe_secret.return_value = (
            self.metadata
        )

    def configure_existing(self):

        self.metadata["VersionIdsToStages"] = {
            "version-1": ["AWSCURRENT"]
        }

        self.client.get_secret_value.return_value = {
            "ARN": SECRET_ARN,
            "VersionId": "version-1",
            "VersionStages": ["AWSCURRENT"],
            "SecretString": json.dumps(self.payload),
        }

    def configure_publication(self):

        def publish(**kwargs):

            token = kwargs["ClientRequestToken"]

            self.metadata["VersionIdsToStages"] = {
                token: ["AWSCURRENT"]
            }

            self.client.get_secret_value.return_value = {
                "ARN": SECRET_ARN,
                "VersionId": token,
                "VersionStages": ["AWSCURRENT"],
                "SecretString": kwargs["SecretString"],
            }

            return {
                "ARN": SECRET_ARN,
                "VersionId": token,
                "VersionStages": ["AWSCURRENT"],
            }

        self.client.put_secret_value.side_effect = publish

    def test_secret_vide(self):

        self.assertIsNone(
            self.adapter.read(COMPONENT)
        )

        self.client.get_secret_value.assert_not_called()
        self.client.put_secret_value.assert_not_called()

    def test_lecture_secret_existant(self):

        self.configure_existing()

        self.assertTrue(
            self.adapter.read(COMPONENT) == self.payload
        )

        self.client.get_secret_value.assert_called_once_with(
            SecretId=SECRET_ARN,
            VersionId="version-1",
            VersionStage="AWSCURRENT",
        )

        self.client.put_secret_value.assert_not_called()

    def test_initialisation(self):

        self.configure_publication()

        self.assertTrue(
            self.adapter.initialize(
                COMPONENT,
                self.payload,
            )
        )

        self.client.put_secret_value.assert_called_once()

    def test_initialisation_repetee(self):

        self.configure_publication()

        self.adapter.initialize(
            COMPONENT,
            self.payload,
        )

        with self.assertRaises(ValueError):

            self.adapter.initialize(
                COMPONENT,
                self.payload,
            )

        self.client.put_secret_value.assert_called_once()

    def test_remplacement_interdit(self):

        self.configure_existing()

        with self.assertRaises(ValueError):

            self.adapter.initialize(
                COMPONENT,
                self.payload,
            )

        self.client.put_secret_value.assert_not_called()

    def test_region_interdite(self):

        self.client.meta.region_name = "us-east-1"

        with self.assertRaises(ValueError):

            ProductionSecrets(
                self.client,
                ACCOUNT,
            )

    def test_compte_invalide(self):

        for value in (None, 123, "", "123", "A" * 12):

            with self.subTest():

                with self.assertRaises(ValueError):

                    ProductionSecrets(
                        self.client,
                        value,
                    )

    def test_composant_inconnu(self):

        for component in ("test", "master", "", None):

            with self.subTest():

                with self.assertRaises(ValueError):

                    self.adapter.read(component)

        self.client.describe_secret.assert_not_called()

    def test_redis_non_modifiable(self):

        with self.assertRaises(ValueError):

            self.adapter.initialize(
                "redis",
                {"auth_token": generate_password()},
            )

        self.client.put_secret_value.assert_not_called()

    def test_secret_recette_interdit(self):

        self.metadata["Name"] = (
            "signalo/test/postgres-application"
        )

        with self.assertRaises(ValueError):

            self.adapter.read(COMPONENT)

        self.client.get_secret_value.assert_not_called()

    def test_arn_autre_compte(self):

        self.metadata["ARN"] = SECRET_ARN.replace(
            ACCOUNT,
            "999999999999",
        )

        with self.assertRaises(ValueError):

            self.adapter.read(COMPONENT)

    def test_erreur_aws_non_assimilee_secret_vide(self):

        self.client.describe_secret.side_effect = (
            RuntimeError("AccessDenied")
        )

        with self.assertRaises(RuntimeError):

            self.adapter.read(COMPONENT)

        self.client.put_secret_value.assert_not_called()

    def test_erreur_lecture(self):

        self.configure_existing()

        self.client.get_secret_value.side_effect = (
            RuntimeError("AccessDenied")
        )

        with self.assertRaises(RuntimeError):

            self.adapter.read(COMPONENT)

    def test_version_incoherente(self):

        self.configure_existing()

        self.client.get_secret_value.return_value[
            "VersionId"
        ] = "autre-version"

        with self.assertRaises(ValueError):

            self.adapter.read(COMPONENT)

    def test_version_non_courante(self):

        self.configure_existing()

        self.client.get_secret_value.return_value[
            "VersionStages"
        ] = ["AWSPREVIOUS"]

        with self.assertRaises(ValueError):

            self.adapter.read(COMPONENT)

    def test_arn_reponse_incoherent(self):

        self.configure_existing()

        self.client.get_secret_value.return_value[
            "ARN"
        ] = "arn-invalide"

        with self.assertRaises(ValueError):

            self.adapter.read(COMPONENT)

    def test_payload_invalide(self):

        self.configure_existing()

        self.client.get_secret_value.return_value[
            "SecretString"
        ] = "JSON invalide"

        with self.assertRaises(ValueError):

            self.adapter.read(COMPONENT)

    def test_mot_de_passe_initial_invalide(self):

        self.payload["password"] = "invalide"

        with self.assertRaises(ValueError):

            self.adapter.initialize(
                COMPONENT,
                self.payload,
            )

        self.client.put_secret_value.assert_not_called()

    def test_champ_supplementaire_interdit(self):

        self.payload["extra"] = "invalide"

        with self.assertRaises(ValueError):

            self.adapter.initialize(
                COMPONENT,
                self.payload,
            )

        self.client.put_secret_value.assert_not_called()

    def test_publication_non_confirmee(self):

        self.client.put_secret_value.return_value = {
            "ARN": SECRET_ARN,
            "VersionId": "inattendue",
        }

        with self.assertRaises(RuntimeError):

            self.adapter.initialize(
                COMPONENT,
                self.payload,
            )

    def test_rotation_active(self):

        self.metadata["RotationEnabled"] = True

        with self.assertRaises(ValueError):

            self.adapter.read(COMPONENT)

    def test_suppression_programmee(self):

        self.metadata["DeletedDate"] = "2026-12-14"

        with self.assertRaises(ValueError):

            self.adapter.read(COMPONENT)

    def test_version_en_attente(self):

        self.metadata["VersionIdsToStages"] = {
            "version-1": ["AWSPENDING"],
        }

        with self.assertRaises(ValueError):

            self.adapter.read(COMPONENT)

    def test_erreur_publication(self):

        self.client.put_secret_value.side_effect = (
            RuntimeError("ServiceUnavailable")
        )

        with self.assertRaises(RuntimeError):

            self.adapter.initialize(
                COMPONENT,
                self.payload,
            )

        self.client.put_secret_value.assert_called_once()


if __name__ == "__main__":
    unittest.main()
