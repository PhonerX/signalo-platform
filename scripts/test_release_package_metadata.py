#!/usr/bin/env python3
"""Tests du contrat de livraison de production."""

import copy
import json
import tempfile
import unittest

from pathlib import Path

from release_package_metadata import (
    canonical_metadata,
    from_ci_descriptor,
    read_metadata,
    validate_metadata,
)


class ReleaseMetadataTests(unittest.TestCase):

    def setUp(self):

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
            "c" * 40,
        )

    def reject(self, field, value):

        data = copy.deepcopy(self.metadata)

        data[field] = value

        with self.assertRaises(ValueError):

            validate_metadata(data)

    def test_metadonnees_valides(self):

        self.assertEqual(
            validate_metadata(self.metadata),
            self.metadata,
        )

    def test_commits_distincts(self):

        self.assertNotEqual(
            self.metadata["application_commit"],
            self.metadata["deployment_commit"],
        )

    def test_conversion_descripteur(self):

        self.assertEqual(
            self.metadata["image_digest"],
            self.descriptor["digest"],
        )

    def test_mode_formation_interdit(self):

        self.reject("delivery_mode", "training")

    def test_application_inconnue(self):

        self.reject("application", "other")

    def test_region_non_autorisee(self):

        self.reject("region", "eu-west-1")

    def test_depot_github_non_autorise(self):

        self.reject("repository", "other/signalo")

    def test_registre_non_autorise(self):

        self.reject("ecr_repository", "other")

    def test_version_invalide(self):

        self.reject("version", "latest")

    def test_commit_application_invalide(self):

        self.reject("application_commit", "abcdef")

    def test_commit_deploiement_invalide(self):

        self.reject("deployment_commit", "main")

    def test_execution_ci_invalide(self):

        self.reject("ci_execution", "0")

    def test_tentative_ci_invalide(self):

        self.reject("ci_attempt", "-1")

    def test_digest_invalide(self):

        self.reject("image_digest", "sha256:abcd")

    def test_digest_majuscule(self):

        self.reject("image_digest", "sha256:" + "B" * 64)

    def test_tag_incoherent(self):

        self.reject("image_tag", "1.1.0-latest")

    def test_schema_invalide(self):

        self.reject("schema_version", 2)

    def test_schema_booleen_interdit(self):

        self.reject("schema_version", True)

    def test_champ_supplementaire(self):

        self.reject("production_eligible", True)

    def test_champ_absent(self):

        data = dict(self.metadata)

        del data["image_digest"]

        with self.assertRaises(ValueError):

            validate_metadata(data)

    def test_descripteur_training_refuse(self):

        data = dict(self.descriptor)

        data["production_eligible"] = False

        with self.assertRaises(ValueError):

            from_ci_descriptor(data, "c" * 40)

    def test_serialisation_deterministe(self):

        first = canonical_metadata(self.metadata)

        second = canonical_metadata(
            dict(reversed(list(self.metadata.items())))
        )

        self.assertEqual(first, second)

    def test_lecture_fichier(self):

        with tempfile.TemporaryDirectory() as directory:

            path = Path(directory) / "release.json"

            path.write_bytes(
                canonical_metadata(self.metadata)
            )

            self.assertEqual(
                read_metadata(path),
                self.metadata,
            )

    def test_json_duplique_refuse(self):

        with tempfile.TemporaryDirectory() as directory:

            path = Path(directory) / "release.json"

            path.write_text(
                '{"schema_version":1,"schema_version":1}'
            )

            with self.assertRaises(ValueError):

                read_metadata(path)

    def test_fichier_trop_volumineux(self):

        with tempfile.TemporaryDirectory() as directory:

            path = Path(directory) / "release.json"

            path.write_bytes(b"x" * 16385)

            with self.assertRaises(ValueError):

                read_metadata(path)


if __name__ == "__main__":
    unittest.main()
