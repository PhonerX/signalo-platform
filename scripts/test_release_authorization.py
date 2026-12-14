#!/usr/bin/env python3
"""Tests cryptographiques des autorisations de livraison."""

import hashlib
import json
import subprocess
import tempfile
import unittest

from datetime import datetime, timezone
from pathlib import Path

from release_authorization import verify_authorization


class AuthorizationTests(unittest.TestCase):

    def setUp(self):

        self.temporary = tempfile.TemporaryDirectory()

        self.addCleanup(self.temporary.cleanup)

        self.directory = Path(self.temporary.name)

        self.private = self.directory / "private.pem"

        self.public = self.directory / "public.pem"

        self.authorization = (
            self.directory / "authorization.json"
        )

        self.signature = (
            self.directory / "authorization.sig"
        )

        self.lock = self.directory / "tools.lock"

        self.lock.write_bytes(b"approved-tools-lock")

        self.command(
            "genpkey",
            "-algorithm", "ED25519",
            "-out", str(self.private),
        )

        self.command(
            "pkey",
            "-in", str(self.private),
            "-pubout",
            "-out", str(self.public),
        )

        self.fingerprint = hashlib.sha256(
            self.public.read_bytes()
        ).hexdigest()

        self.now = datetime(
            2026, 12, 14, 12, 0,
            tzinfo=timezone.utc,
        )

        self.expected = {
            "version": "1.1.0",
            "application_commit": "a" * 40,
            "deployment_commit": "b" * 40,
            "ci_execution": "123456",
            "ci_attempt": "1",
            "image_digest": "sha256:" + "c" * 64,
            "package_sha256": "a" * 64,
            "account_id": "123456789012",
            "artifact_bucket":
                "signalo-cd-artifacts-validation",
        }

        self.document = {
            **self.expected,
            "schema_version": 1,
            "repository": "PhonerX/signalo-platform",
            "delivery_mode": "standard",
            "tools_lock_sha256": hashlib.sha256(
                self.lock.read_bytes()
            ).hexdigest(),
            "issued_at": "2026-12-14T11:00:00Z",
            "expires_at": "2026-12-14T13:00:00Z",
        }

        self.sign()

    def command(self, *arguments):

        subprocess.run(
            ["openssl", *arguments],
            check=True,
            capture_output=True,
            timeout=15,
        )

    def sign_raw(self, content):

        self.authorization.write_bytes(content)

        self.command(
            "pkeyutl",
            "-sign", "-rawin",
            "-inkey", str(self.private),
            "-in", str(self.authorization),
            "-out", str(self.signature),
        )

    def sign(self):

        self.sign_raw(
            json.dumps(self.document).encode()
        )

    def verify(self):

        return verify_authorization(
            self.authorization,
            self.signature,
            self.public,
            self.fingerprint,
            self.expected,
            self.lock,
            now=self.now,
        )

    def test_01_signature_conforme(self):

        result = self.verify()

        self.assertEqual(
            result["authorization"],
            self.document,
        )

    def test_02_document_modifie(self):

        self.authorization.write_bytes(
            self.authorization.read_bytes() + b" "
        )

        with self.assertRaises(ValueError):

            self.verify()

    def test_03_empreinte_non_autorisee(self):

        self.fingerprint = "d" * 64

        with self.assertRaises(ValueError):

            self.verify()

    def test_04_signature_modifiee(self):

        data = bytearray(self.signature.read_bytes())

        data[0] ^= 1

        self.signature.write_bytes(data)

        with self.assertRaises(ValueError):

            self.verify()

    def test_05_autorisation_expiree(self):

        self.document["expires_at"] = (
            "2026-12-14T11:30:00Z"
        )

        self.sign()

        with self.assertRaises(ValueError):

            self.verify()

    def test_06_autorisation_prematuree(self):

        self.document["issued_at"] = (
            "2026-12-14T12:30:00Z"
        )

        self.sign()

        with self.assertRaises(ValueError):

            self.verify()

    def test_07_duree_excessive(self):

        self.document["expires_at"] = (
            "2026-12-16T13:00:00Z"
        )

        self.sign()

        with self.assertRaises(ValueError):

            self.verify()

    def test_08_training_interdit(self):

        self.document["delivery_mode"] = "training"

        self.sign()

        with self.assertRaises(ValueError):

            self.verify()

    def test_09_dependances_modifiees(self):

        self.lock.write_bytes(b"modified-tools")

        with self.assertRaises(ValueError):

            self.verify()

    def test_10_champ_manquant(self):

        del self.document["image_digest"]

        self.sign()

        with self.assertRaises(ValueError):

            self.verify()

    def test_11_champ_supplementaire(self):

        self.document["override"] = True

        self.sign()

        with self.assertRaises(ValueError):

            self.verify()

    def test_12_champ_duplique(self):

        content = json.dumps(self.document)

        content = (
            content[:-1]
            + ', "schema_version": 1}'
        )

        self.sign_raw(content.encode())

        with self.assertRaises(ValueError):

            self.verify()

    def test_13_depot_externe(self):

        self.document["repository"] = "other/repo"

        self.sign()

        with self.assertRaises(ValueError):

            self.verify()

    def test_14_contexte_incomplet(self):

        del self.expected["deployment_commit"]

        with self.assertRaises(ValueError):

            self.verify()

    def test_15_commits_et_destination(self):

        changes = {
            "version": "1.2.0",
            "application_commit": "d" * 40,
            "deployment_commit": "e" * 40,
            "ci_execution": "999999",
            "ci_attempt": "2",
            "image_digest": "sha256:" + "f" * 64,
            "package_sha256": "e" * 64,
            "account_id": "999999999999",
            "artifact_bucket":
                "signalo-cd-artifacts-other",
        }

        original = self.document.copy()

        for field, value in changes.items():

            with self.subTest(field=field):

                self.document = original.copy()

                self.document[field] = value

                self.sign()

                with self.assertRaises(ValueError):

                    self.verify()

    def test_16_lien_symbolique_interdit(self):

        link = self.directory / "linked-lock"

        link.symlink_to(self.lock)

        self.lock = link

        with self.assertRaises(ValueError):

            self.verify()

    def test_17_schema_booleen_interdit(self):

        self.document["schema_version"] = True

        self.sign()

        with self.assertRaises(ValueError):

            self.verify()




    def test_18_package_modifie(self):

        self.expected["package_sha256"] = "f" * 64

        with self.assertRaisesRegex(
            ValueError,
            "Livraison non autorisee: package_sha256",
        ):

            self.verify()


if __name__ == "__main__":

    unittest.main()
