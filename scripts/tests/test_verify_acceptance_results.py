#!/usr/bin/env python3

import contextlib
import importlib.util
import io
import sys
import unittest

from pathlib import Path


sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[2]

SPEC = importlib.util.spec_from_file_location(
    "acceptance_results",
    ROOT / "scripts/acceptance/verify-results.py"
)

MODULE = importlib.util.module_from_spec(SPEC)

SPEC.loader.exec_module(MODULE)


class TestResultatsRecette(unittest.TestCase):

    def setUp(self):

        self.lines = [
            f"PASS: {identifier} {message}"
            for identifier, message
            in MODULE.EXPECTED.items()
        ]

        self.lines.insert(
            4,
            "Reference: SIG-ABC123"
        )

        self.lines.append(MODULE.SUCCESS)

    def verify(self, lines=None, result="complete"):

        output = io.StringIO()

        with contextlib.redirect_stdout(output):

            MODULE.verify(
                self.lines if lines is None else lines,
                result
            )

        return output.getvalue()

    def reject(self, lines=None, result="complete"):

        with self.assertRaises(SystemExit):

            self.verify(lines, result)

    def test_01_resultats_valides(self):

        output = self.verify()

        self.assertIn(
            "SUCCESS: Resultats des 14 controles confirmes",
            output
        )

    def test_02_controle_manquant(self):

        self.lines.pop(0)

        self.reject()

    def test_03_controle_duplique(self):

        self.lines.insert(
            1,
            self.lines[0]
        )

        self.reject()

    def test_04_ordre_incorrect(self):

        self.lines[0], self.lines[1] = (
            self.lines[1],
            self.lines[0]
        )

        self.reject()

    def test_05_identifiant_inattendu(self):

        self.lines[0] = (
            "PASS: R99 Controle inconnu"
        )

        self.reject()

    def test_06_message_incorrect(self):

        self.lines[0] = (
            "PASS: R01 Message incorrect"
        )

        self.reject()

    def test_07_confirmation_absente(self):

        self.lines.pop()

        self.reject()

    def test_08_confirmation_dupliquee(self):

        self.lines.append(MODULE.SUCCESS)

        self.reject()

    def test_09_confirmation_prematuree(self):

        self.lines.insert(
            0,
            self.lines.pop()
        )

        self.reject()

    def test_10_job_echoue(self):

        self.reject(result="failed")

    def test_11_echec_fonctionnel(self):

        self.lines.insert(
            0,
            "FAIL: Dependance indisponible"
        )

        self.reject()

    def test_12_reference_absente(self):

        self.lines = [
            line for line in self.lines
            if not line.startswith("Reference:")
        ]

        self.reject()

    def test_13_reference_dupliquee(self):

        self.lines.insert(
            0,
            "Reference: SIG-XYZ789"
        )

        self.reject()

    def test_14_filtrage_sortie_inattendue(self):

        self.lines.insert(
            0,
            "MESSAGE-SIMULE-A-NE-PAS-PUBLIER"
        )

        output = self.verify()

        self.assertNotIn(
            "MESSAGE-SIMULE-A-NE-PAS-PUBLIER",
            output
        )

    def test_15_reference_invalide(self):

        self.lines[4] = "Reference: ../prod"

        self.reject()


if __name__ == "__main__":

    unittest.main(verbosity=2)
