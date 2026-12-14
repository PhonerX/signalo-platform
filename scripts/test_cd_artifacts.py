#!/usr/bin/env python3
"""Validation du stockage prive des artefacts CD."""

import unittest

from pathlib import Path

import hcl2


ROOT = Path(__file__).resolve().parents[1]

FILE = ROOT / "infra/shared/cd-artifacts.tf"


class ArtifactStorageTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.source = FILE.read_text()

        with FILE.open() as handle:

            cls.document = hcl2.load(handle)

    def resource(self, kind):

        matches = [
            entry[kind]["cd_artifacts"]
            for entry in self.document["resource"]
            if kind in entry
            and "cd_artifacts" in entry[kind]
        ]

        self.assertEqual(len(matches), 1)

        return matches[0]

    def lifecycle_rule(self, identifier):

        resource = self.resource(
            "aws_s3_bucket_lifecycle_configuration"
        )

        matches = [
            rule for rule in resource["rule"]
            if rule["id"] == identifier
        ]

        self.assertEqual(len(matches), 1)

        return matches[0]

    def test_inventaire_ressources(self):

        self.assertEqual(
            len(self.document["resource"]),
            7,
        )

    def test_bucket_dedie(self):

        bucket = self.resource("aws_s3_bucket")

        self.assertEqual(
            bucket["bucket_prefix"],
            "signalo-cd-artifacts-",
        )

    def test_absence_destruction_forcee(self):

        bucket = self.resource("aws_s3_bucket")

        self.assertIs(
            bucket["force_destroy"],
            False,
        )

    def test_protection_destruction(self):

        bucket = self.resource("aws_s3_bucket")

        self.assertIs(
            bucket["lifecycle"][0]["prevent_destroy"],
            True,
        )

    def test_stockage_persistant(self):

        for resource in self.document["resource"]:

            for instances in resource.values():

                for configuration in instances.values():

                    self.assertNotIn(
                        "count",
                        configuration,
                    )

                    self.assertNotIn(
                        "for_each",
                        configuration,
                    )

    def test_versioning(self):

        resource = self.resource(
            "aws_s3_bucket_versioning"
        )

        self.assertEqual(
            resource["versioning_configuration"][0]["status"],
            "Enabled",
        )

    def test_chiffrement(self):

        resource = self.resource(
            "aws_s3_bucket_server_side_encryption_configuration"
        )

        encryption = (
            resource["rule"][0]
            ["apply_server_side_encryption_by_default"][0]
        )

        self.assertEqual(
            encryption["sse_algorithm"],
            "AES256",
        )

    def test_blocage_public(self):

        resource = self.resource(
            "aws_s3_bucket_public_access_block"
        )

        for field in (
            "block_public_acls",
            "block_public_policy",
            "ignore_public_acls",
            "restrict_public_buckets",
        ):

            with self.subTest(field=field):

                self.assertIs(
                    resource[field],
                    True,
                )

    def test_propriete_objets(self):

        resource = self.resource(
            "aws_s3_bucket_ownership_controls"
        )

        self.assertEqual(
            resource["rule"][0]["object_ownership"],
            "BucketOwnerEnforced",
        )

    def test_transport_securise(self):

        self.assertIn(
            'Sid       = "DenyInsecureTransport"',
            self.source,
        )

        self.assertIn(
            '"aws:SecureTransport" = "false"',
            self.source,
        )

        self.assertIn(
            'Action    = "s3:*"',
            self.source,
        )

    def test_ecritures_conditionnelles(self):

        self.assertIn(
            'Sid       = "DenyUnconditionalReleaseWrites"',
            self.source,
        )

        self.assertIn(
            '"s3:if-none-match" = "*"',
            self.source,
        )

        self.assertIn(
            "${aws_s3_bucket.cd_artifacts.arn}/releases/*",
            self.source,
        )

    def test_absence_autorisation_publique(self):

        self.assertNotIn(
            'Effect    = "Allow"',
            self.source,
        )

    def test_retention_artefacts_pipeline(self):

        rule = self.lifecycle_rule(
            "expire-pipeline-artifacts"
        )

        self.assertEqual(
            rule["filter"][0]["prefix"],
            "pipeline/",
        )

        self.assertEqual(
            rule["expiration"][0]["days"],
            30,
        )

    def test_retention_preuves(self):

        rule = self.lifecycle_rule(
            "expire-deployment-evidence"
        )

        self.assertEqual(
            rule["filter"][0]["prefix"],
            "evidence/",
        )

        self.assertEqual(
            rule["expiration"][0]["days"],
            90,
        )

    def test_retention_versions_anciennes(self):

        for identifier in (
            "expire-pipeline-artifacts",
            "expire-deployment-evidence",
        ):

            rule = self.lifecycle_rule(identifier)

            self.assertEqual(
                rule["noncurrent_version_expiration"][0]
                ["noncurrent_days"],
                7,
            )

    def test_conservation_packages_livraison(self):

        resource = self.resource(
            "aws_s3_bucket_lifecycle_configuration"
        )

        for rule in resource["rule"]:

            if "expiration" in rule:

                prefix = rule["filter"][0].get(
                    "prefix",
                    "",
                )

                self.assertTrue(prefix)

                self.assertFalse(
                    "releases/".startswith(prefix)
                )

    def test_abandon_transferts_incomplets(self):

        rule = self.lifecycle_rule(
            "abort-incomplete-uploads"
        )

        self.assertEqual(
            rule["abort_incomplete_multipart_upload"][0]
            ["days_after_initiation"],
            7,
        )

    def test_exports_terraform(self):

        outputs = {
            key
            for entry in self.document["output"]
            for key in entry
        }

        self.assertEqual(
            outputs,
            {
                "cd_artifacts_bucket_name",
                "cd_artifacts_bucket_arn",
            },
        )




    def test_publication_principal_autorise(self):

        self.assertRegex(
            self.source,
            r'Sid\s*=\s*"DenyUnauthorizedReleaseWrites"'
            r'\s+Effect\s*=\s*"Deny"',
        )

        self.assertIn(
            '"aws:PrincipalArn"',
            self.source,
        )

        self.assertIn(
            ':role/signalo-release-publisher',
            self.source,
        )

        self.assertIn(
            "ArnNotEquals",
            self.source,
        )

    def test_interdiction_suppression_releases(self):

        self.assertRegex(
            self.source,
            r'Sid\s*=\s*"DenyReleaseObjectDeletion"'
            r'\s+Effect\s*=\s*"Deny"',
        )

        self.assertIn(
            '"s3:DeleteObject"',
            self.source,
        )

        self.assertIn(
            '"s3:DeleteObjectVersion"',
            self.source,
        )

    def test_chiffrement_explicite_releases(self):

        self.assertRegex(
            self.source,
            r'Sid\s*=\s*"DenyUnencryptedReleaseWrites"'
            r'\s+Effect\s*=\s*"Deny"',
        )

        self.assertRegex(
            self.source,
            r'"s3:x-amz-server-side-encryption"'
            r'\s*=\s*"AES256"',
        )

    def test_compte_publication_dynamique(self):

        self.assertIn(
            'data "aws_caller_identity" "cd_artifacts"',
            self.source,
        )

        self.assertIn(
            "data.aws_caller_identity.cd_artifacts.account_id",
            self.source,
        )


if __name__ == "__main__":
    unittest.main()
