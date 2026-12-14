#!/usr/bin/env python3
"""Tests du transport S3 des packages."""

import contextlib
import hashlib
import io
import subprocess
import tempfile
import unittest

from pathlib import Path

from release_package_metadata import from_ci_descriptor

from release_publication import checksum_base64

from release_s3_transport import (
    identify_package,
    upload_package,
)


class TransportTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)

        self.package = self.root / "package.zip"

        self.content = b"package-fictif-validation"

        self.package.write_bytes(self.content)

        self.sha = hashlib.sha256(
            self.content
        ).hexdigest()

        self.account = "123456789012"

        self.bucket = "signalo-cd-artifacts-validation"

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

        self.caller = {
            "Account": self.account,
        }

        self.response = {
            "ServerSideEncryption": "AES256",
            "VersionId": "version-validation",
            "ChecksumSHA256": checksum_base64(self.sha),
        }

        self.remote = {
            **self.response,
            "ContentLength": len(self.content),
            "ContentType": "application/zip",
        }

        self.remote_content = self.content

        self.calls = []

        self.fail_upload = False

        self.fail_download = False

    def client(self, *arguments):

        self.calls.append(arguments)

        operation = arguments[:2]

        if operation == ("sts", "get-caller-identity"):

            return dict(self.caller)

        if operation == ("s3api", "put-object"):

            if self.fail_upload:

                raise subprocess.CalledProcessError(
                    1, ["aws", "s3api", "put-object"]
                )

            return dict(self.response)

        if operation == ("s3api", "get-object"):

            if self.fail_download:

                raise subprocess.CalledProcessError(
                    1, ["aws", "s3api", "get-object"]
                )

            Path(arguments[-1]).write_bytes(
                self.remote_content
            )

            return dict(self.remote)

        raise AssertionError(arguments)

    def invoke(self, **overrides):

        arguments = {
            "package": self.package,
            "metadata": self.metadata,
            "bucket": self.bucket,
            "account": self.account,
            "expected_sha256": self.sha,
            "client": self.client,
        }

        arguments.update(overrides)

        with contextlib.redirect_stdout(io.StringIO()):

            return upload_package(**arguments)

    def upload_call(self):

        return next(
            call for call in self.calls
            if call[:2] == ("s3api", "put-object")
        )

    def download_call(self):

        return next(
            call for call in self.calls
            if call[:2] == ("s3api", "get-object")
        )

    def argument(self, call, name):

        return call[call.index(name) + 1]

    def test_01_publication_conforme(self):

        result = self.invoke()

        self.assertEqual(
            result["package_sha256"], self.sha
        )

        self.assertEqual(len(self.calls), 3)

    def test_02_ecriture_conditionnelle(self):

        self.invoke()

        self.assertEqual(
            self.argument(
                self.upload_call(),
                "--if-none-match",
            ),
            "*",
        )

    def test_03_proprietaire_bucket(self):

        self.invoke()

        for call in (
            self.upload_call(),
            self.download_call(),
        ):

            self.assertEqual(
                self.argument(
                    call,
                    "--expected-bucket-owner",
                ),
                self.account,
            )

    def test_04_chiffrement_explicite(self):

        self.invoke()

        self.assertEqual(
            self.argument(
                self.upload_call(),
                "--server-side-encryption",
            ),
            "AES256",
        )

    def test_05_checksum_explicite(self):

        self.invoke()

        self.assertEqual(
            self.argument(
                self.upload_call(),
                "--checksum-sha256",
            ),
            checksum_base64(self.sha),
        )

    def test_06_relecture_version_exacte(self):

        self.invoke()

        self.assertEqual(
            self.argument(
                self.download_call(),
                "--version-id",
            ),
            self.response["VersionId"],
        )

    def test_07_compte_incorrect(self):

        self.caller["Account"] = "999999999999"

        with self.assertRaisesRegex(
            ValueError,
            "Compte AWS de publication incoherent",
        ):

            self.invoke()

        self.assertEqual(len(self.calls), 1)

    def test_08_package_modifie(self):

        self.package.write_bytes(b"modifie")

        with self.assertRaisesRegex(
            ValueError,
            "Package modifie avant publication",
        ):

            self.invoke()

        self.assertEqual(self.calls, [])

    def test_09_bucket_interdit(self):

        with self.assertRaisesRegex(
            ValueError,
            "Bucket artefacts invalide",
        ):

            self.invoke(bucket="signalo-tfstate-validation")

        self.assertEqual(self.calls, [])

    def test_10_echec_upload(self):

        self.fail_upload = True

        with self.assertRaises(
            subprocess.CalledProcessError
        ):

            self.invoke()

        self.assertEqual(len(self.calls), 2)

    def test_11_echec_relecture(self):

        self.fail_download = True

        with self.assertRaises(
            subprocess.CalledProcessError
        ):

            self.invoke()

        self.assertEqual(len(self.calls), 3)

    def test_12_version_upload_absente(self):

        self.response.pop("VersionId")

        with self.assertRaisesRegex(
            ValueError,
            "Version publication S3 invalide",
        ):

            self.invoke()

        self.assertEqual(len(self.calls), 2)

    def test_13_version_distante_differente(self):

        self.remote["VersionId"] = "autre-version"

        with self.assertRaisesRegex(
            ValueError,
            "Version distante S3 incoherente",
        ):

            self.invoke()

    def test_14_chiffrement_distant_incorrect(self):

        self.remote["ServerSideEncryption"] = "aws:kms"

        with self.assertRaisesRegex(
            ValueError,
            "Chiffrement distant non conforme",
        ):

            self.invoke()

    def test_15_type_distant_incorrect(self):

        self.remote["ContentType"] = "text/plain"

        with self.assertRaisesRegex(
            ValueError,
            "Type distant non conforme",
        ):

            self.invoke()

    def test_16_taille_distante_incorrecte(self):

        self.remote["ContentLength"] += 1

        with self.assertRaisesRegex(
            ValueError,
            "Taille distante incoherente",
        ):

            self.invoke()

    def test_17_checksum_distant_incorrect(self):

        self.remote["ChecksumSHA256"] = (
            checksum_base64("f" * 64)
        )

        with self.assertRaisesRegex(
            ValueError,
            "Checksum distant incoherent",
        ):

            self.invoke()

    def test_18_contenu_relu_modifie(self):

        self.remote_content = b"x" * len(self.content)

        with self.assertRaisesRegex(
            ValueError,
            "Empreinte du package relu incoherente",
        ):

            self.invoke()

    def test_19_taille_reelle_relue_incorrecte(self):

        self.remote_content += b"x"

        with self.assertRaisesRegex(
            ValueError,
            "Taille du package relu incoherente",
        ):

            self.invoke()

    def test_20_identification_sans_reseau(self):

        result = identify_package(
            self.package,
            self.metadata,
            self.bucket,
            self.account,
        )

        self.assertEqual(result["sha256"], self.sha)

        self.assertEqual(self.calls, [])

    def test_21_package_symbolique_interdit(self):

        target = self.root / "target.zip"

        self.package.rename(target)

        self.package.symlink_to(target)

        with self.assertRaisesRegex(
            ValueError,
            "Package local invalide",
        ):

            self.invoke()

        self.assertEqual(self.calls, [])

    def test_22_absence_autorisation_production(self):

        record = self.invoke()

        self.assertNotIn("approved", record)

        self.assertNotIn("production_eligible", record)


if __name__ == "__main__":

    unittest.main()
