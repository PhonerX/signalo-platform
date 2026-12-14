#!/usr/bin/env python3
"""Tests de liaison du package avec la provenance CI."""

import hashlib
import json
import tempfile
import unittest

from pathlib import Path

from release_package_binding import bind

from release_package_metadata import from_ci_descriptor


class BindingTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)

        self.descriptor_path = self.root / "descriptor.json"

        self.provenance_path = self.root / "provenance.json"

        self.account = "123456789012"

        self.bucket = "signalo-ci-sources-validation"

        self.commit = "c" * 40

        self.descriptor = {
            "schema_version": 1,
            "application": "signalo",
            "version": "1.1.0",
            "repository": "PhonerX/signalo-platform",
            "commit": "a" * 40,
            "execution": "123456",
            "attempt": "1",
            "region": "eu-west-3",
            "ecr_repository": "signalo",
            "tag": "1.1.0-aaaaaaaaaaaa-123456-1",
            "digest": "sha256:" + "b" * 64,
        }

        self.metadata = from_ci_descriptor(
            self.descriptor,
            self.commit,
        )

        self.descriptor_path.write_text(
            json.dumps(self.descriptor)
        )

        self.provenance = {
            "schema_version": 1,
            "delivery_mode": "standard",
            "source_bucket": self.bucket,
            "source_key":
                "validated-deliveries/1.1.0/123456-1.json",
            "source_version_id": "version-validation",
            "descriptor_sha256": hashlib.sha256(
                self.descriptor_path.read_bytes()
            ).hexdigest(),
            "version": "1.1.0",
            "application_commit": "a" * 40,
            "ci_execution": "123456",
            "ci_attempt": "1",
            "image_digest": "sha256:" + "b" * 64,
            "image_reference": (
                f"{self.account}.dkr.ecr.eu-west-3."
                "amazonaws.com/signalo@sha256:"
                + "b" * 64
            ),
        }

        self.write_provenance()

    def write_provenance(self):

        self.provenance_path.write_text(
            json.dumps(self.provenance)
        )

    def invoke(self, **overrides):

        arguments = {
            "descriptor_path": self.descriptor_path,
            "provenance_path": self.provenance_path,
            "package_metadata": self.metadata,
            "expected_account": self.account,
            "expected_bucket": self.bucket,
            "expected_commit": self.commit,
        }

        arguments.update(overrides)

        return bind(**arguments)

    def reject_provenance(self, field, value, message):

        self.provenance[field] = value

        self.write_provenance()

        with self.assertRaisesRegex(ValueError, message):

            self.invoke()

    def test_01_liaison_conforme(self):

        result = self.invoke()

        self.assertEqual(
            result["metadata"],
            self.metadata,
        )

        self.assertEqual(
            result["provenance"],
            self.provenance,
        )

    def test_02_compte_invalide(self):

        with self.assertRaisesRegex(
            ValueError, "Compte AWS attendu invalide"
        ):

            self.invoke(expected_account="invalid")

    def test_03_compte_different(self):

        with self.assertRaisesRegex(
            ValueError, "Reference ECR provenance incoherente"
        ):

            self.invoke(
                expected_account="999999999999"
            )

    def test_04_bucket_attendu_invalide(self):

        with self.assertRaisesRegex(
            ValueError, "Bucket CI attendu invalide"
        ):

            self.invoke(expected_bucket="other")

    def test_05_bucket_provenance_different(self):

        self.reject_provenance(
            "source_bucket",
            "signalo-ci-sources-other",
            "Bucket provenance incoherent",
        )

    def test_06_schema_invalide(self):

        self.reject_provenance(
            "schema_version", 2,
            "Schema provenance invalide",
        )

    def test_07_schema_booleen(self):

        self.reject_provenance(
            "schema_version", True,
            "Schema provenance invalide",
        )

    def test_08_mode_training(self):

        self.reject_provenance(
            "delivery_mode", "training",
            "Mode provenance interdit",
        )

    def test_09_version_s3_nulle(self):

        self.reject_provenance(
            "source_version_id", "null",
            "Version S3 provenance invalide",
        )

    def test_10_version_s3_vide(self):

        self.reject_provenance(
            "source_version_id", "",
            "Version S3 provenance invalide",
        )

    def test_11_version_s3_type_invalide(self):

        self.reject_provenance(
            "source_version_id", 123,
            "Version S3 provenance invalide",
        )

    def test_12_empreinte_descripteur_incorrecte(self):

        self.reject_provenance(
            "descriptor_sha256", "0" * 64,
            "Empreinte du descripteur incoherente",
        )

    def test_13_descripteur_modifie(self):

        with self.descriptor_path.open("ab") as file:

            file.write(b" ")

        with self.assertRaisesRegex(
            ValueError, "Empreinte du descripteur incoherente"
        ):

            self.invoke()

    def test_14_version_differente(self):

        self.reject_provenance(
            "version", "1.2.0",
            "Provenance incoherente: version",
        )

    def test_15_commit_application_different(self):

        self.reject_provenance(
            "application_commit", "d" * 40,
            "Provenance incoherente: application_commit",
        )

    def test_16_execution_ci_differente(self):

        self.reject_provenance(
            "ci_execution", "999999",
            "Provenance incoherente: ci_execution",
        )

    def test_17_tentative_ci_differente(self):

        self.reject_provenance(
            "ci_attempt", "2",
            "Provenance incoherente: ci_attempt",
        )

    def test_18_digest_different(self):

        self.reject_provenance(
            "image_digest", "sha256:" + "d" * 64,
            "Provenance incoherente: image_digest",
        )

    def test_19_cle_training_interdite(self):

        self.reject_provenance(
            "source_key",
            "training-deliveries/1.1.0/123456-1.json",
            "Cle S3 provenance incoherente",
        )

    def test_20_reference_ecr_externe(self):

        self.reject_provenance(
            "image_reference",
            "registry.invalid/signalo:latest",
            "Reference ECR provenance incoherente",
        )

    def test_21_package_digest_different(self):

        self.metadata["image_digest"] = (
            "sha256:" + "d" * 64
        )

        with self.assertRaisesRegex(
            ValueError, "Metadonnees package incoherentes"
        ):

            self.invoke()

    def test_22_package_commit_different(self):

        with self.assertRaisesRegex(
            ValueError, "Metadonnees package incoherentes"
        ):

            self.invoke(expected_commit="e" * 40)

    def test_23_champ_provenance_absent(self):

        del self.provenance["source_version_id"]

        self.write_provenance()

        with self.assertRaisesRegex(
            ValueError, "Inventaire provenance non conforme"
        ):

            self.invoke()

    def test_24_champ_provenance_supplementaire(self):

        self.provenance["production_eligible"] = True

        self.write_provenance()

        with self.assertRaisesRegex(
            ValueError, "Inventaire provenance non conforme"
        ):

            self.invoke()

    def test_25_json_duplique_interdit(self):

        self.provenance_path.write_text(
            '{"schema_version":1,"schema_version":1}'
        )

        with self.assertRaisesRegex(
            ValueError, "Champ JSON duplique"
        ):

            self.invoke()


if __name__ == "__main__":

    unittest.main()
