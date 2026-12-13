#!/usr/bin/env python3

import copy
import importlib.util
import sys
import unittest

from pathlib import Path


sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[2]

spec = importlib.util.spec_from_file_location(
    "training",
    ROOT / "scripts/verify-signalo-training-ci.py"
)

training = importlib.util.module_from_spec(spec)

spec.loader.exec_module(training)

delivery = training.delivery


class TestLivraisonTraining(unittest.TestCase):

    def setUp(self):

        self.record = {
            "schema_version": 1,
            "application": "signalo",
            "version": "1.0.0",
            "region": "eu-west-3",
            "ecr_repository": "signalo",
            "github_repository":
                "PhonerX/signalo-platform",
            "commit": "a" * 40,
            "execution": "12345",
            "attempt": "1",
            "tag":
                "1.0.0-training-aaaaaaaaaaaa-12345-1",
            "digest": "sha256:" + "b" * 64,
            "mode": "training",
            "cluster": "signalo-eks",
            "namespace": "test",
            "scan_status": 42,
            "security_status": "non_conforme",
            "production_eligible": False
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
            "Generer le descripteur training",
            "Stocker le descripteur training dans S3",
            "Enregistrer la tracabilite de la livraison",
            "Nettoyer les sources temporaires"
        ]

        self.jobs = {
            "total_count": 1,
            "jobs": [{
                "name":
                    "Validation et construction Signalo",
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
                        "conclusion": (
                            "skipped"
                            if index in (11, 12)
                            else "success"
                        )
                    }
                    for index, name in enumerate(
                        names, start=1
                    )
                ]
            }]
        }

    def check_record(self):

        training.verify_record(
            self.record,
            "1.0.0",
            "12345",
            "1"
        )

    def check_jobs(self):

        delivery.verify_jobs(
            self.jobs,
            self.record,
            mode="training"
        )

    def test_01_training_non_conforme(self):

        self.check_record()

    def test_02_training_conforme(self):

        self.record["scan_status"] = 0

        self.record["security_status"] = "conforme"

        self.check_record()

    def test_03_production_interdite(self):

        self.record["namespace"] = "prod"

        with self.assertRaises(SystemExit):
            self.check_record()

    def test_04_promotion_interdite(self):

        self.record["production_eligible"] = True

        with self.assertRaises(SystemExit):
            self.check_record()

    def test_05_statut_scanner_invalide(self):

        self.record["scan_status"] = 1

        with self.assertRaises(SystemExit):
            self.check_record()

    def test_06_statut_securite_incoherent(self):

        self.record["security_status"] = "conforme"

        with self.assertRaises(SystemExit):
            self.check_record()

    def test_07_tag_standard_interdit(self):

        self.record["tag"] = (
            "1.0.0-aaaaaaaaaaaa-12345-1"
        )

        with self.assertRaises(SystemExit):
            self.check_record()

    def test_08_execution_incoherente(self):

        self.record["execution"] = "99999"

        with self.assertRaises(SystemExit):
            self.check_record()

    def test_09_training_refuse_en_standard(self):

        with self.assertRaises(SystemExit):

            delivery.verify_record(
                self.record,
                "1.0.0",
                "12345",
                "1"
            )

    def test_10_etapes_training_valides(self):

        self.check_jobs()

    def test_11_execution_training_refusee_en_standard(self):

        with self.assertRaises(SystemExit):

            delivery.verify_jobs(
                self.jobs,
                self.record
            )

    def test_12_etape_standard_executee(self):

        self.jobs["jobs"][0]["steps"][10][
            "conclusion"
        ] = "success"

        with self.assertRaises(SystemExit):
            self.check_jobs()

    def test_13_stockage_training_ignore(self):

        self.jobs["jobs"][0]["steps"][13][
            "conclusion"
        ] = "skipped"

        with self.assertRaises(SystemExit):
            self.check_jobs()

    def test_14_analyse_trivy_ignoree(self):

        self.jobs["jobs"][0]["steps"][8][
            "conclusion"
        ] = "skipped"

        with self.assertRaises(SystemExit):
            self.check_jobs()

    def test_15_execution_standard_valide(self):

        jobs = copy.deepcopy(self.jobs)

        steps = jobs["jobs"][0]["steps"]

        for index in (10, 11):

            steps[index]["conclusion"] = "success"

        for index in (12, 13):

            steps[index]["conclusion"] = "skipped"

        delivery.verify_jobs(
            jobs,
            self.record,
            mode="standard"
        )

    def test_16_tentative_incoherente(self):

        self.jobs["jobs"][0]["run_attempt"] = 2

        with self.assertRaises(SystemExit):
            self.check_jobs()


if __name__ == "__main__":
    unittest.main(verbosity=2)
