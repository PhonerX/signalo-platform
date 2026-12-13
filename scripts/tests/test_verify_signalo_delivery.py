#!/usr/bin/env python3

"""Tests de verification des livraisons Signalo."""

import copy
import importlib.util
import unittest

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

SPEC = importlib.util.spec_from_file_location(
    "verify_delivery",
    ROOT / "scripts/verify-signalo-delivery.py"
)

MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class TestLivraison(unittest.TestCase):

    def setUp(self):

        self.account = "123456789012"

        self.record = {
            "schema_version": 1,
            "application": "signalo",
            "version": "1.0.0",
            "repository": "PhonerX/signalo-platform",
            "commit": "a" * 40,
            "execution": "12345",
            "attempt": "1",
            "region": "eu-west-3",
            "ecr_repository": "signalo",
            "tag": "1.0.0-aaaaaaaaaaaa-12345-1",
            "digest": "sha256:" + "b" * 64
        }

        self.run = {
            "id": 12345,
            "run_attempt": 1,
            "head_sha": "a" * 40,
            "head_branch": "main",
            "event": "workflow_dispatch",
            "path": ".github/workflows/ci-application.yml",
            "status": "completed",
            "conclusion": "success",
            "repository": {
                "full_name": "PhonerX/signalo-platform"
            },
            "head_repository": {
                "full_name": "PhonerX/signalo-platform"
            }
        }

        names = [
            "Recuperer le depot",
            "Analyser les secrets avec Gitleaks",
            "Authentification AWS par OIDC",
            "Recuperer et verifier les sources",
            "Extraire les sources applicatives",
            "Executer les tests unitaires",
            "Construire l'image Docker",
            "Verifier les caracteristiques de l'image",
            "Analyser les vulnerabilites de l'image",
            "Publier l'image applicative dans ECR",
            "Generer le descripteur de livraison",
            "Stocker le descripteur de livraison dans S3",
            "Enregistrer la tracabilite de la livraison",
            "Nettoyer les sources temporaires"
        ]

        self.jobs = {
            "total_count": 1,
            "jobs": [{
                "name": "Validation et construction Signalo",
                "status": "completed",
                "conclusion": "success",
                "run_id": 12345,
                "run_attempt": 1,
                "head_sha": "a" * 40,
                "steps": [
                    {
                        "name": name,
                        "number": index,
                        "status": "completed",
                        "conclusion": "success"
                    }
                    for index, name in enumerate(names, 1)
                ]
            }]
        }

        self.ecr = {
            "imageDetails": [{
                "registryId": self.account,
                "repositoryName": "signalo",
                "imageTags": [self.record["tag"]],
                "imageDigest": self.record["digest"]
            }]
        }

    def check_record(self):
        MODULE.verify_record(
            self.record, "1.0.0", "12345", "1"
        )

    def check_run(self):
        MODULE.verify_run(self.run, self.record)

    def check_jobs(self):
        MODULE.verify_jobs(self.jobs, self.record)

    def check_ecr(self):
        MODULE.verify_ecr(
            self.ecr, self.record, self.account
        )

    def test_01_livraison_valide(self):
        self.check_record()
        self.check_run()
        self.check_jobs()
        self.check_ecr()

    def test_02_version_incoherente(self):
        self.record["version"] = "1.1.0"
        with self.assertRaises(SystemExit):
            self.check_record()

    def test_03_digest_invalide(self):
        self.record["digest"] = "latest"
        with self.assertRaises(SystemExit):
            self.check_record()

    def test_04_tag_formation(self):
        self.record["tag"] = "1.0.0-training"
        with self.assertRaises(SystemExit):
            self.check_record()

    def test_05_commit_invalide(self):
        self.record["commit"] = "abc"
        with self.assertRaises(SystemExit):
            self.check_record()

    def test_06_execution_echouee(self):
        self.run["conclusion"] = "failure"
        with self.assertRaises(SystemExit):
            self.check_run()

    def test_07_execution_en_cours(self):
        self.run["status"] = "in_progress"
        with self.assertRaises(SystemExit):
            self.check_run()

    def test_08_branche_incorrecte(self):
        self.run["head_branch"] = "develop"
        with self.assertRaises(SystemExit):
            self.check_run()

    def test_09_workflow_incorrect(self):
        self.run["path"] = ".github/workflows/ci-platform.yml"
        with self.assertRaises(SystemExit):
            self.check_run()

    def test_10_tentative_incorrecte(self):
        self.run["run_attempt"] = 2
        with self.assertRaises(SystemExit):
            self.check_run()

    def test_11_commit_different(self):
        self.run["head_sha"] = "c" * 40
        with self.assertRaises(SystemExit):
            self.check_run()

    def test_12_depot_externe(self):
        self.run["head_repository"]["full_name"] = "autre/depot"
        with self.assertRaises(SystemExit):
            self.check_run()

    def test_13_gitleaks_absent(self):
        steps = self.jobs["jobs"][0]["steps"]
        steps.pop(1)
        with self.assertRaises(SystemExit):
            self.check_jobs()

    def test_14_trivy_echoue(self):
        self.jobs["jobs"][0]["steps"][8][
            "conclusion"
        ] = "failure"
        with self.assertRaises(SystemExit):
            self.check_jobs()

    def test_15_publication_ignoree(self):
        self.jobs["jobs"][0]["steps"][9][
            "conclusion"
        ] = "skipped"
        with self.assertRaises(SystemExit):
            self.check_jobs()

    def test_16_stockage_ignore(self):
        self.jobs["jobs"][0]["steps"][11][
            "conclusion"
        ] = "skipped"
        with self.assertRaises(SystemExit):
            self.check_jobs()

    def test_17_ordre_incorrect(self):
        self.jobs["jobs"][0]["steps"][1][
            "number"
        ] = 20
        with self.assertRaises(SystemExit):
            self.check_jobs()

    def test_18_digest_ecr_different(self):
        self.ecr["imageDetails"][0][
            "imageDigest"
        ] = "sha256:" + "c" * 64
        with self.assertRaises(SystemExit):
            self.check_ecr()

    def test_19_image_ecr_absente(self):
        self.ecr["imageDetails"] = []
        with self.assertRaises(SystemExit):
            self.check_ecr()

    def test_20_compte_ecr_incorrect(self):
        self.ecr["imageDetails"][0][
            "registryId"
        ] = "999999999999"
        with self.assertRaises(SystemExit):
            self.check_ecr()

    def test_21_tag_ecr_absent(self):
        self.ecr["imageDetails"][0][
            "imageTags"
        ] = ["1.0.0-training"]
        with self.assertRaises(SystemExit):
            self.check_ecr()

    def test_22_descripteur_incomplet(self):
        del self.record["commit"]
        with self.assertRaises(SystemExit):
            self.check_record()

    def test_23_champ_supplementaire(self):
        self.record["autorisation"] = True
        with self.assertRaises(SystemExit):
            self.check_record()

    def test_24_etape_ci_dupliquee(self):
        steps = self.jobs["jobs"][0]["steps"]
        steps.append(copy.deepcopy(steps[1]))
        with self.assertRaises(SystemExit):
            self.check_jobs()


    def test_25_tentative_job_incorrecte(self):
        self.jobs["jobs"][0]["run_attempt"] = 2
        with self.assertRaises(SystemExit):
            self.check_jobs()


    def test_26_tentative_job_absente(self):
        del self.jobs["jobs"][0]["run_attempt"]
        with self.assertRaises(SystemExit):
            self.check_jobs()


if __name__ == "__main__":
    unittest.main(verbosity=2)
