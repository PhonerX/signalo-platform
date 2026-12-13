#!/usr/bin/env python3

import json
import subprocess
import sys
import tempfile
import unittest

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

SCRIPT = ROOT / "scripts/check-trivy-report.py"


class TestRapportTrivy(unittest.TestCase):

    def setUp(self):

        self.report = {

            "SchemaVersion": 2,

            "ArtifactType": "container_image",

            "Results": [{

                "Target": "signalo:1.0.0 (debian)",

                "Class": "os-pkgs",

                "Type": "debian",

                "Vulnerabilities": []
            }]
        }

    def vulnerability(self, severity):

        return {

            "VulnerabilityID": "CVE-SIMULATION",

            "Severity": severity
        }

    def execute(self, content=None):

        with tempfile.TemporaryDirectory() as folder:

            path = Path(folder) / "report.json"

            path.write_text(

                json.dumps(self.report)
                if content is None
                else content,

                encoding="utf-8"
            )

            return subprocess.run(

                [sys.executable, str(SCRIPT), str(path)],

                capture_output=True,

                text=True,

                timeout=10
            )

    def check_code(self, expected, content=None):

        result = self.execute(content)

        self.assertEqual(
            result.returncode,
            expected,
            result.stdout + result.stderr
        )

        return result.stdout

    def test_01_rapport_conforme(self):

        output = self.check_code(0)

        self.assertIn(
            "PASS: Politique de securite respectee",
            output
        )

    def test_02_vulnerabilite_high(self):

        self.report["Results"][0]["Vulnerabilities"] = [
            self.vulnerability("HIGH")
        ]

        self.check_code(42)

    def test_03_vulnerabilite_critical(self):

        self.report["Results"][0]["Vulnerabilities"] = [
            self.vulnerability("CRITICAL")
        ]

        self.check_code(42)

    def test_04_vulnerabilite_medium(self):

        self.report["Results"][0]["Vulnerabilities"] = [
            self.vulnerability("MEDIUM")
        ]

        self.check_code(0)

    def test_05_json_invalide(self):

        self.check_code(1, "{invalid")

    def test_06_resultats_absents(self):

        del self.report["Results"]

        self.check_code(1)

    def test_07_resultats_vides(self):

        self.report["Results"] = []

        self.check_code(1)

    def test_08_schema_invalide(self):

        self.report["SchemaVersion"] = 999

        self.check_code(1)

    def test_09_type_artifact_invalide(self):

        self.report["ArtifactType"] = "filesystem"

        self.check_code(1)

    def test_10_analyse_systeme_absente(self):

        self.report["Results"][0]["Class"] = "lang-pkgs"

        self.check_code(1)

    def test_11_severite_invalide(self):

        self.report["Results"][0]["Vulnerabilities"] = [
            self.vulnerability("INVALID")
        ]

        self.check_code(1)

    def test_12_identifiant_absent(self):

        self.report["Results"][0]["Vulnerabilities"] = [
            {"Severity": "HIGH"}
        ]

        self.check_code(1)

    def test_13_structure_invalide(self):

        self.report["Results"][0]["Vulnerabilities"] = (
            "invalid"
        )

        self.check_code(1)

    def test_14_rapport_partiellement_invalide(self):

        self.report["Results"][0]["Vulnerabilities"] = [
            self.vulnerability("HIGH")
        ]

        self.report["Results"].append("invalid")

        self.check_code(1)

    def test_15_vulnerabilites_nulles(self):

        self.report["Results"][0]["Vulnerabilities"] = None

        self.check_code(0)


if __name__ == "__main__":

    unittest.main(verbosity=2)
