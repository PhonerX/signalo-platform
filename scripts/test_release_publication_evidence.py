#!/usr/bin/env python3
"""Tests de conservation des preuves de publication."""

import hashlib
import json
import unittest

from pathlib import Path

from release_publication_evidence import store_publication


class EvidenceTests(unittest.TestCase):

    def setUp(self):

        self.account = "123456789012"

        self.sha = "a" * 64

        self.bucket = "signalo-cd-artifacts-validation"

        self.key = (
            "releases/1.1.0/123456-1/"
            + "b" * 40
            + "/" + self.sha + ".zip"
        )

        self.record = {
            "mode": "published",
            "publication": {
                "package_bucket": self.bucket,
                "package_key": self.key,
                "package_sha256": self.sha,
                "package_size": 1024,
                "package_version_id": "package-version",
            },
        }

        self.calls = []

        self.failure = None

    def client(self, *args):

        self.calls.append(args)

        def value(name):

            return args[args.index(name) + 1]

        if args[:2] == ("s3api", "put-object"):

            self.content = Path(
                value("--body")
            ).read_bytes()

            self.checksum = value(
                "--checksum-sha256"
            )

            response = {
                "VersionId": "evidence-version",
                "ServerSideEncryption": "AES256",
                "ChecksumSHA256": self.checksum,
            }

            if self.failure == "version":

                response["VersionId"] = "null"

            elif self.failure == "checksum":

                response["ChecksumSHA256"] = "invalid"

            elif self.failure == "encryption":

                response["ServerSideEncryption"] = (
                    "aws:kms"
                )

            return response

        if args[:2] == ("s3api", "get-object"):

            content = self.content

            if self.failure == "content":

                content += b"modified"

            Path(args[-1]).write_bytes(content)

            response = {
                "VersionId": "evidence-version",
                "ServerSideEncryption": "AES256",
                "ContentType": "application/json",
                "ContentLength": len(self.content),
                "ChecksumSHA256": self.checksum,
            }

            if self.failure == "remote-version":

                response["VersionId"] = "other"

            elif self.failure == "remote-type":

                response["ContentType"] = "text/plain"

            elif self.failure == "remote-size":

                response["ContentLength"] += 1

            return response

        raise AssertionError(args)

    def invoke(self):

        return store_publication(
            self.record,
            self.account,
            self.client,
        )

    def test_01_preuve_conforme(self):

        result = self.invoke()

        self.assertEqual(
            result["key"],
            self.key[:-4] + ".publication.json",
        )

        self.assertEqual(
            result["version_id"],
            "evidence-version",
        )

        self.assertEqual(
            result["sha256"],
            hashlib.sha256(
                self.content
            ).hexdigest(),
        )

        self.assertEqual(
            json.loads(self.content),
            self.record,
        )

    def test_02_ecriture_conditionnelle(self):

        self.invoke()

        request = self.calls[0]

        self.assertEqual(
            request[
                request.index("--if-none-match") + 1
            ],
            "*",
        )

        self.assertEqual(
            request[
                request.index(
                    "--server-side-encryption"
                ) + 1
            ],
            "AES256",
        )

    def test_03_lecture_version_exacte(self):

        self.invoke()

        request = self.calls[1]

        self.assertEqual(
            request[
                request.index("--version-id") + 1
            ],
            "evidence-version",
        )

    def test_04_simulation_non_publiee(self):

        self.record["mode"] = "dry-run"

        with self.assertRaises(ValueError):

            self.invoke()

        self.assertEqual(self.calls, [])

    def test_05_version_absente(self):

        self.failure = "version"

        with self.assertRaises(ValueError):

            self.invoke()

        self.assertEqual(len(self.calls), 1)

    def test_06_checksum_incorrect(self):

        self.failure = "checksum"

        with self.assertRaises(ValueError):

            self.invoke()

    def test_07_chiffrement_incorrect(self):

        self.failure = "encryption"

        with self.assertRaises(ValueError):

            self.invoke()

    def test_08_contenu_modifie(self):

        self.failure = "content"

        with self.assertRaises(ValueError):

            self.invoke()

    def test_09_version_distante_incorrecte(self):

        self.failure = "remote-version"

        with self.assertRaises(ValueError):

            self.invoke()

    def test_10_type_distant_incorrect(self):

        self.failure = "remote-type"

        with self.assertRaises(ValueError):

            self.invoke()

    def test_11_taille_distante_incorrecte(self):

        self.failure = "remote-size"

        with self.assertRaises(ValueError):

            self.invoke()

    def test_12_destination_interdite(self):

        self.record["publication"][
            "package_bucket"
        ] = "other-bucket"

        with self.assertRaises(ValueError):

            self.invoke()

        self.assertEqual(self.calls, [])


if __name__ == "__main__":

    unittest.main()
