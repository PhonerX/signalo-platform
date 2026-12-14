#!/usr/bin/env python3
"""Validation de l'export de provenance CI."""

import contextlib
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest

from pathlib import Path

from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]

SPEC = importlib.util.spec_from_file_location(
    "delivery_verifier",
    ROOT / "scripts/verify-signalo-delivery.py",
)

MODULE = importlib.util.module_from_spec(SPEC)

SPEC.loader.exec_module(MODULE)


class CIProvenanceTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)

        self.reference = self.root / "reference.txt"

        self.descriptor = self.root / "descriptor.json"

        self.provenance = self.root / "provenance.json"

        self.account = "123456789012"

        self.bucket = "signalo-ci-sources-validation"

        self.record = {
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

        self.raw = (
            json.dumps(self.record, indent=4) + "\n"
        ).encode()

        self.s3 = {
            "ServerSideEncryption": "AES256",
            "VersionId": "version-validation",
            "ContentType": "application/json",
        }

        self.calls = []

    def aws(self, *args):

        self.calls.append(args)

        operation = args[:2]

        if operation == ("sts", "get-caller-identity"):

            return {"Account": self.account}

        if operation == ("s3api", "get-object"):

            Path(args[-1]).write_bytes(self.raw)

            return dict(self.s3)

        if operation == ("ecr", "describe-repositories"):

            return {
                "repositories": [
                    {"imageTagMutability": "IMMUTABLE"}
                ]
            }

        if operation == ("ecr", "describe-images"):

            return {}

        raise AssertionError(args)

    def invoke(
        self,
        extra=True,
        fail_ci=False,
        arguments=None,
    ):

        args = [
            "verify-signalo-delivery.py",
            "--bucket", self.bucket,
            "--version", "1.1.0",
            "--execution", "123456",
            "--attempt", "1",
            "--output", str(self.reference),
        ]

        if extra:

            args.extend([
                "--descriptor-output",
                str(self.descriptor),
                "--provenance-output",
                str(self.provenance),
            ])

        if arguments is not None:

            args.extend(arguments)

        with (
            patch.object(sys, "argv", args),
            patch.object(MODULE, "aws", self.aws),
            patch.object(
                MODULE, "github", return_value={}
            ),
            patch.object(MODULE, "verify_run") as run,
            patch.object(MODULE, "verify_jobs"),
            patch.object(MODULE, "verify_ecr"),
            contextlib.redirect_stdout(io.StringIO()),
        ):

            if fail_ci:

                run.side_effect = SystemExit(
                    "FAIL: Execution CI invalide"
                )

            MODULE.main()

    def test_01_interface_historique(self):

        self.invoke(extra=False)

        self.assertTrue(self.reference.is_file())

        self.assertFalse(self.descriptor.exists())

        self.assertFalse(self.provenance.exists())

    def test_02_export_complet(self):

        self.invoke()

        self.assertTrue(self.reference.is_file())

        self.assertTrue(self.descriptor.is_file())

        self.assertTrue(self.provenance.is_file())

    def test_03_octets_originaux_preserves(self):

        self.invoke()

        self.assertEqual(
            self.descriptor.read_bytes(),
            self.raw,
        )

    def test_04_empreinte_descripteur(self):

        self.invoke()

        data = json.loads(self.provenance.read_text())

        self.assertEqual(
            data["descriptor_sha256"],
            hashlib.sha256(self.raw).hexdigest(),
        )

    def test_05_version_s3(self):

        self.invoke()

        data = json.loads(self.provenance.read_text())

        self.assertEqual(
            data["source_version_id"],
            self.s3["VersionId"],
        )

    def test_06_cle_s3(self):

        self.invoke()

        data = json.loads(self.provenance.read_text())

        self.assertEqual(
            data["source_key"],
            "validated-deliveries/1.1.0/123456-1.json",
        )

    def test_07_digest_identique(self):

        self.invoke()

        data = json.loads(self.provenance.read_text())

        self.assertEqual(
            data["image_digest"],
            self.record["digest"],
        )

        self.assertEqual(
            data["image_reference"],
            self.reference.read_text().strip(),
        )

    def test_08_lecture_s3_unique(self):

        self.invoke()

        calls = [
            call for call in self.calls
            if call[:2] == ("s3api", "get-object")
        ]

        self.assertEqual(len(calls), 1)

    def test_09_permissions_privees(self):

        self.invoke()

        for path in (
            self.reference,
            self.descriptor,
            self.provenance,
        ):

            self.assertEqual(
                path.stat().st_mode & 0o777,
                0o600,
            )

    def test_10_echec_ci_sans_export(self):

        with self.assertRaises(SystemExit):

            self.invoke(fail_ci=True)

        for path in (
            self.reference,
            self.descriptor,
            self.provenance,
        ):

            self.assertFalse(path.exists())

    def test_11_version_s3_absente(self):

        self.s3.pop("VersionId")

        with self.assertRaises(SystemExit):

            self.invoke()

        self.assertFalse(self.provenance.exists())

    def test_12_json_duplique_refuse(self):

        self.raw = self.raw.replace(
            b'"schema_version": 1,',
            b'"schema_version": 1, "schema_version": 1,',
        )

        with self.assertRaises(SystemExit):

            self.invoke()

        self.assertFalse(self.descriptor.exists())

    def test_13_arguments_incomplets(self):

        with self.assertRaises(SystemExit):

            self.invoke(
                extra=False,
                arguments=[
                    "--descriptor-output",
                    str(self.descriptor),
                ],
            )

        self.assertEqual(self.calls, [])

    def test_14_destination_existante(self):

        self.descriptor.write_bytes(b"original")

        with self.assertRaises(SystemExit):

            self.invoke()

        self.assertEqual(
            self.descriptor.read_bytes(),
            b"original",
        )

        self.assertEqual(self.calls, [])

    def test_15_destinations_identiques(self):

        with self.assertRaises(SystemExit):

            self.invoke(
                extra=False,
                arguments=[
                    "--descriptor-output",
                    str(self.reference),
                    "--provenance-output",
                    str(self.provenance),
                ],
            )

        self.assertEqual(self.calls, [])


if __name__ == "__main__":

    unittest.main()
