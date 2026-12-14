#!/usr/bin/env python3
"""Controles IAM du role de publication Signalo."""

import unittest

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

SOURCE = (
    ROOT / "infra/shared/iam-release-publisher.tf"
).read_text()


class PublisherIAMTests(unittest.TestCase):

    def test_01_role_dedie(self):
        self.assertIn(
            'name                 = "signalo-release-publisher"',
            SOURCE,
        )

    def test_02_activation_par_defaut_interdite(self):
        self.assertRegex(
            SOURCE,
            r"default\s*=\s*false",
        )

    def test_03_operateur_explicite(self):
        self.assertIn(
            "var.release_publisher_operator_arn",
            SOURCE,
        )

    def test_04_compte_operateur_controle(self):
        self.assertIn(
            "L'operateur doit appartenir au compte AWS courant.",
            SOURCE,
        )

    def test_05_session_limitee(self):
        self.assertRegex(
            SOURCE,
            r"max_session_duration\s*=\s*3600",
        )

    def test_06_autorisation_assume_role(self):
        self.assertIn(
            '"sts:AssumeRole"',
            SOURCE,
        )

    def test_07_lecture_descripteurs_standard(self):
        self.assertIn(
            "/validated-deliveries/*/*.json",
            SOURCE,
        )

    def test_08_lecture_versions_s3(self):
        self.assertIn(
            '"s3:GetObjectVersion"',
            SOURCE,
        )

    def test_09_publication_packages(self):
        self.assertIn(
            '"s3:PutObject"',
            SOURCE,
        )

    def test_10_ecriture_conditionnelle(self):
        self.assertRegex(
            SOURCE,
            r'"s3:if-none-match"\s*=\s*"\*"',
        )

    def test_11_chiffrement_obligatoire(self):
        self.assertRegex(
            SOURCE,
            r'"s3:x-amz-server-side-encryption"\s*=\s*"AES256"',
        )

    def test_12_registre_ecr_limite(self):
        self.assertIn(
            "aws_ecr_repository.signalo.arn",
            SOURCE,
        )

    def test_13_description_registre(self):
        self.assertIn(
            '"ecr:DescribeRepositories"',
            SOURCE,
        )

    def test_14_description_images(self):
        self.assertIn(
            '"ecr:DescribeImages"',
            SOURCE,
        )

    def test_15_training_explicitement_interdit(self):
        self.assertRegex(
            SOURCE,
            r'Sid\s*=\s*"DenyTrainingDeliveries"\s+'
            r'Effect\s*=\s*"Deny"',
        )

    def test_16_suppression_explicitement_interdite(self):
        self.assertRegex(
            SOURCE,
            r'Sid\s*=\s*"DenyReleaseDeletion"\s+'
            r'Effect\s*=\s*"Deny"',
        )

        self.assertIn(
            '"s3:DeleteObjectVersion"',
            SOURCE,
        )

    def test_17_aucune_permission_codebuild(self):
        self.assertNotIn('"codebuild:', SOURCE)

    def test_18_aucune_permission_codepipeline(self):
        self.assertNotIn('"codepipeline:', SOURCE)

    def test_19_aucune_permission_eks(self):
        self.assertNotIn('"eks:', SOURCE)

    def test_20_aucune_permission_secrets(self):
        self.assertNotIn('"secretsmanager:', SOURCE)

    def test_21_aucune_permission_iam(self):
        self.assertNotIn('"iam:', SOURCE)

    def test_22_aucune_publication_ecr(self):
        for action in (
            "ecr:PutImage",
            "ecr:InitiateLayerUpload",
            "ecr:BatchDeleteImage",
            "ecr:GetAuthorizationToken",
        ):
            self.assertNotIn(
                f'"{action}"',
                SOURCE,
            )

    def test_23_aucun_acces_terraform_state(self):
        self.assertNotIn("tfstate", SOURCE)

    def test_24_aucun_acces_buckets_photos(self):
        self.assertNotIn("photos", SOURCE)

    def test_25_aucune_action_globale(self):
        for action in (
            '"*"',
            '"s3:*"',
            '"ecr:*"',
            '"iam:*"',
        ):
            if action != '"*"':
                self.assertNotIn(action, SOURCE)

        self.assertNotRegex(
            SOURCE,
            r'Action\s*=\s*"\*"',
        )

    def test_26_aucune_ressource_globale(self):
        self.assertNotRegex(
            SOURCE,
            r'Resource\s*=\s*"\*"',
        )

    def test_27_aucun_principal_global(self):
        self.assertNotRegex(
            SOURCE,
            r'Principal\s*=\s*"\*"',
        )

        self.assertNotRegex(
            SOURCE,
            r'AWS\s*=\s*"\*"',
        )

    def test_28_activation_conditionnelle(self):
        self.assertEqual(
            SOURCE.count(
                "count = var.enable_release_publisher ? 1 : 0"
            ),
            3,
        )


if __name__ == "__main__":
    unittest.main()
