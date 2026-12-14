#!/usr/bin/env python3
"""Tests de l'orchestrateur de publication."""

import argparse
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest

from pathlib import Path

from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]

SPEC = importlib.util.spec_from_file_location(
    "publisher",
    ROOT / "scripts/publish-release-package.py",
)

MODULE = importlib.util.module_from_spec(SPEC)

SPEC.loader.exec_module(MODULE)


class PublisherTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)

        self.args = argparse.Namespace(
            account_id="123456789012",
            ci_bucket="signalo-ci-sources-validation",
            artifact_bucket="signalo-cd-artifacts-validation",
            version="1.1.0",
            execution="123456",
            attempt="1",
            deployment_commit="a" * 40,
            tools_dir=self.root,
            output=self.root / "result.json",
            apply=False,
        )

        self.binding = {
            "metadata": {"version": "1.1.0"},
            "provenance": {"source_version_id": "v1"},
        }

        self.identity = {
            "sha256": "b" * 64,
            "size": 20,
        }

    def invoke(self, failure=None, changed=False):

        with (
            patch.object(
                MODULE, "validate_revision"
            ) as revision,
            patch.object(
                MODULE, "validate_remote_revision"
            ) as remote,
            patch.object(
                MODULE, "verify_revision_ci"
            ) as revision_ci,
            patch.object(
                MODULE, "authorize_release"
            ) as authorization,
            patch.object(
                MODULE, "store_publication"
            ) as evidence,
            patch.object(
                MODULE, "validate_identity"
            ) as identity,
            patch.object(
                MODULE, "prepare"
            ) as prepare,
            patch.object(
                MODULE, "identify_package"
            ) as identify,
            patch.object(
                MODULE, "upload_package"
            ) as upload,
            contextlib.redirect_stdout(io.StringIO()),
        ):

            self.mocks = {
                "revision": revision,
                "remote": remote,
                "revision_ci": revision_ci,
                "authorization": authorization,
                "evidence": evidence,
                "identity": identity,
                "prepare": prepare,
                "identify": identify,
                "upload": upload,
            }

            revision_ci.return_value = {
                "conclusion": "success",
                "execution": "123456",
                "attempt": "1",
            }

            authorization.return_value = {
                "authorization_sha256": "a" * 64,
            }

            evidence.return_value = {
                "version_id": "evidence-version",
            }

            prepare.return_value = (
                self.root / "package.zip",
                self.binding,
                "b" * 64,
            )

            identify.return_value = dict(self.identity)

            if changed:

                identify.return_value["sha256"] = "c" * 64

            upload.return_value = {
                "package_version_id": "version-validation"
            }

            if failure:

                self.mocks[failure].side_effect = (
                    ValueError("Echec simule")
                )

            MODULE.publish(self.args)

    def test_01_dry_run_sans_upload(self):

        self.invoke()

        self.mocks["upload"].assert_not_called()

        record = json.loads(
            self.args.output.read_text()
        )

        self.assertEqual(record["mode"], "dry-run")

        self.assertNotIn("publication", record)

    def test_02_apply_explicite(self):

        self.args.apply = True

        self.invoke()

        self.mocks["upload"].assert_called_once()

        record = json.loads(
            self.args.output.read_text()
        )

        self.assertEqual(record["mode"], "published")

        self.assertEqual(
            record["publication"]["package_version_id"],
            "version-validation",
        )

    def test_03_revision_non_autorisee(self):

        with self.assertRaises(ValueError):

            self.invoke(failure="revision")

        self.mocks["identity"].assert_not_called()

        self.mocks["upload"].assert_not_called()

    def test_04_identite_non_autorisee(self):

        with self.assertRaises(ValueError):

            self.invoke(failure="identity")

        self.mocks["prepare"].assert_not_called()

        self.mocks["upload"].assert_not_called()

    def test_05_echec_preparation(self):

        self.args.apply = True

        with self.assertRaises(ValueError):

            self.invoke(failure="prepare")

        self.mocks["upload"].assert_not_called()

        self.assertFalse(self.args.output.exists())

    def test_06_package_modifie(self):

        self.args.apply = True

        with self.assertRaisesRegex(
            ValueError,
            "Package modifie apres verification",
        ):

            self.invoke(changed=True)

        self.mocks["upload"].assert_not_called()

    def test_07_echec_publication(self):

        self.args.apply = True

        with self.assertRaises(ValueError):

            self.invoke(failure="upload")

        self.assertFalse(self.args.output.exists())

    def test_08_fichier_sortie_existant(self):

        self.args.output.write_text("original")

        with self.assertRaisesRegex(
            ValueError,
            "Fichier de sortie deja present",
        ):

            self.invoke()

        self.assertEqual(
            self.args.output.read_text(),
            "original",
        )

    def test_09_bucket_non_autorise(self):

        self.args.artifact_bucket = (
            "signalo-prod-photos-validation"
        )

        with self.assertRaisesRegex(
            ValueError,
            "Bucket artefacts invalide",
        ):

            MODULE.validate_arguments(self.args)

    def test_10_execution_ci_invalide(self):

        self.args.execution = "0"

        with self.assertRaisesRegex(
            ValueError,
            "Execution CI invalide",
        ):

            MODULE.validate_arguments(self.args)

    def test_11_sortie_privee(self):

        self.invoke()

        self.assertEqual(
            self.args.output.stat().st_mode & 0o777,
            0o600,
        )

    def test_12_role_publication_autorise(self):

        account = self.args.account_id

        with patch.object(
            MODULE,
            "aws",
            return_value={
                "Account": account,
                "Arn": (
                    f"arn:aws:sts::{account}:assumed-role/"
                    "signalo-release-publisher/validation"
                ),
            },
        ):

            MODULE.validate_identity(account, True)

    def test_13_role_publication_interdit(self):

        account = self.args.account_id

        with patch.object(
            MODULE,
            "aws",
            return_value={
                "Account": account,
                "Arn": (
                    f"arn:aws:sts::{account}:assumed-role/"
                    "signalo-github-ci/validation"
                ),
            },
        ):

            with self.assertRaisesRegex(
                ValueError,
                "Role de publication non autorise",
            ):

                MODULE.validate_identity(account, True)

    def test_14_compte_aws_incorrect(self):

        with patch.object(
            MODULE,
            "aws",
            return_value={
                "Account": "999999999999",
            },
        ):

            with self.assertRaisesRegex(
                ValueError,
                "Compte AWS non autorise",
            ):

                MODULE.validate_identity(
                    self.args.account_id,
                    False,
                )




    def test_15_revision_distante_non_autorisee(self):

        with self.assertRaises(ValueError):

            self.invoke(failure="remote")

        self.mocks["identity"].assert_not_called()

        self.mocks["prepare"].assert_not_called()

        self.mocks["upload"].assert_not_called()

    def test_16_revision_github_conforme(self):

        commit = self.args.deployment_commit

        response = (
            commit + chr(9) + "refs/heads/main" + chr(10)
        ).encode()

        with patch.object(
            MODULE.subprocess,
            "check_output",
            return_value=response,
        ) as command:

            MODULE.validate_remote_revision(commit)

            command.assert_called_once()

            self.assertIn(
                "https://github.com/PhonerX/signalo-platform.git",
                command.call_args.args[0],
            )

    def test_17_revision_github_differente(self):

        response = (
            "c" * 40 + chr(9)
            + "refs/heads/main" + chr(10)
        ).encode()

        with patch.object(
            MODULE.subprocess,
            "check_output",
            return_value=response,
        ):

            with self.assertRaisesRegex(
                ValueError,
                "Commit distant GitHub non autorise",
            ):

                MODULE.validate_remote_revision(
                    self.args.deployment_commit
                )

    def test_18_reference_github_invalide(self):

        with patch.object(
            MODULE.subprocess,
            "check_output",
            return_value=b"",
        ):

            with self.assertRaisesRegex(
                ValueError,
                "Reference distante GitHub invalide",
            ):

                MODULE.validate_remote_revision(
                    self.args.deployment_commit
                )




    def test_19_ci_plateforme_non_autorisee(self):

        self.args.apply = True

        with self.assertRaises(ValueError):

            self.invoke(failure="revision_ci")

        self.mocks["identity"].assert_not_called()

        self.mocks["prepare"].assert_not_called()

        self.mocks["upload"].assert_not_called()

        self.assertFalse(self.args.output.exists())

    def test_20_provenance_ci_plateforme_conservee(self):

        self.invoke()

        record = json.loads(
            self.args.output.read_text()
        )

        self.assertEqual(
            record["deployment_ci"]["execution"],
            "123456",
        )

        self.assertEqual(
            record["deployment_ci"]["conclusion"],
            "success",
        )




    def test_21_autorisation_obligatoire(self):

        self.args.apply = True

        with self.assertRaises(ValueError):

            self.invoke(failure="authorization")

        self.mocks["upload"].assert_not_called()

        self.mocks["evidence"].assert_not_called()

        self.assertFalse(self.args.output.exists())

    def test_22_preuve_publication_obligatoire(self):

        self.args.apply = True

        with self.assertRaises(ValueError):

            self.invoke(failure="evidence")

        self.mocks["upload"].assert_called_once()

        self.assertFalse(self.args.output.exists())

    def test_23_simulation_sans_ecriture_preuve(self):

        self.args.apply = False

        self.invoke()

        self.mocks["authorization"].assert_called_once()

        self.mocks["upload"].assert_not_called()

        self.mocks["evidence"].assert_not_called()

    def test_24_preuve_versionnee_conservee(self):

        self.args.apply = True

        self.invoke()

        self.mocks["evidence"].assert_called_once()

        record = json.loads(
            self.args.output.read_text()
        )

        self.assertEqual(
            record["publication_evidence"]["version_id"],
            "evidence-version",
        )

        self.assertIn(
            "release_authorization",
            record,
        )


if __name__ == "__main__":

    unittest.main()
