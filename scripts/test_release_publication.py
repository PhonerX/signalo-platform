#!/usr/bin/env python3
"""Tests du contrat de publication S3."""

import base64
import unittest

from release_package_metadata import from_ci_descriptor

from release_publication import (
    checksum_base64,
    package_key,
    publication_record,
)


class PublicationTests(unittest.TestCase):

    def setUp(self):

        self.metadata = from_ci_descriptor({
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
        }, "c" * 40)

        self.sha = "d" * 64

        self.bucket = "signalo-cd-artifacts-validation"

        self.response = {
            "ServerSideEncryption": "AES256",
            "VersionId": "version-publication",
            "ChecksumSHA256": checksum_base64(self.sha),
        }

    def invoke(self, **overrides):

        arguments = {
            "metadata": self.metadata,
            "bucket": self.bucket,
            "sha256": self.sha,
            "size": 60440771,
            "response": self.response,
        }

        arguments.update(overrides)

        return publication_record(**arguments)

    def test_01_publication_conforme(self):

        result = self.invoke()

        self.assertEqual(
            result["package_sha256"], self.sha
        )

    def test_02_cle_deterministe(self):

        expected = (
            "releases/1.1.0/123456-1/"
            + "c" * 40
            + "/"
            + self.sha
            + ".zip"
        )

        self.assertEqual(
            package_key(self.metadata, self.sha),
            expected,
        )

    def test_03_empreinte_base64(self):

        expected = base64.b64encode(
            bytes.fromhex(self.sha)
        ).decode()

        self.assertEqual(
            checksum_base64(self.sha),
            expected,
        )

    def test_04_version_s3_conservee(self):

        self.assertEqual(
            self.invoke()["package_version_id"],
            self.response["VersionId"],
        )

    def test_05_digest_image_conserve(self):

        self.assertEqual(
            self.invoke()["image_digest"],
            self.metadata["image_digest"],
        )

    def test_06_bucket_ci_interdit(self):

        with self.assertRaisesRegex(
            ValueError, "Bucket artefacts invalide"
        ):

            self.invoke(
                bucket="signalo-ci-sources-validation"
            )

    def test_07_bucket_photos_interdit(self):

        with self.assertRaisesRegex(
            ValueError, "Bucket artefacts invalide"
        ):

            self.invoke(
                bucket="signalo-prod-photos-validation"
            )

    def test_08_hash_invalide(self):

        with self.assertRaisesRegex(
            ValueError, "Empreinte package invalide"
        ):

            self.invoke(sha256="invalid")

    def test_09_package_vide(self):

        with self.assertRaisesRegex(
            ValueError, "Taille package invalide"
        ):

            self.invoke(size=0)

    def test_10_package_trop_volumineux(self):

        with self.assertRaisesRegex(
            ValueError, "Taille package invalide"
        ):

            self.invoke(size=81 * 1024 * 1024)

    def test_11_chiffrement_absent(self):

        del self.response["ServerSideEncryption"]

        with self.assertRaisesRegex(
            ValueError, "Chiffrement publication non conforme"
        ):

            self.invoke()

    def test_12_version_absente(self):

        del self.response["VersionId"]

        with self.assertRaisesRegex(
            ValueError, "Version publication S3 invalide"
        ):

            self.invoke()

    def test_13_version_null(self):

        self.response["VersionId"] = "null"

        with self.assertRaisesRegex(
            ValueError, "Version publication S3 invalide"
        ):

            self.invoke()

    def test_14_checksum_distant_incorrect(self):

        self.response["ChecksumSHA256"] = (
            checksum_base64("e" * 64)
        )

        with self.assertRaisesRegex(
            ValueError, "Empreinte distante S3 incoherente"
        ):

            self.invoke()

    def test_15_absence_autorisation_production(self):

        result = self.invoke()

        self.assertNotIn(
            "production_eligible", result
        )

        self.assertNotIn("approved", result)


if __name__ == "__main__":

    unittest.main()
