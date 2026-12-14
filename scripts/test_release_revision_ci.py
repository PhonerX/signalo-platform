#!/usr/bin/env python3
"""Tests de validation CI du commit de deploiement."""

import copy
import unittest

from release_revision_ci import (
    REPOSITORY,
    WORKFLOW,
    verify_revision_ci,
    verify_deployment_ci,
)


class RevisionCITests(unittest.TestCase):

    def setUp(self):

        self.commit = "a" * 40

        self.run = {
            "id": 123456,
            "run_attempt": 1,
            "head_sha": self.commit,
            "head_branch": "main",
            "path": WORKFLOW,
            "event": "push",
            "status": "completed",
            "conclusion": "success",
            "repository": {
                "full_name": REPOSITORY,
            },
            "head_repository": {
                "full_name": REPOSITORY,
            },
        }

        self.listing = {
            "total_count": 1,
            "workflow_runs": [
                copy.deepcopy(self.run),
            ],
        }

        self.calls = []

    def client(self, path):

        self.calls.append(path)

        if path.startswith("actions/workflows/"):

            return copy.deepcopy(self.listing)

        if path.startswith("actions/runs/"):

            return copy.deepcopy(self.run)

        raise AssertionError(path)

    def invoke(self):

        return verify_revision_ci(
            self.commit,
            self.client,
        )

    def reject(self, field, value, message):

        self.run[field] = value

        with self.assertRaisesRegex(
            ValueError, message
        ):

            self.invoke()

    def test_01_revision_conforme(self):

        record = self.invoke()

        self.assertEqual(
            record["deployment_commit"],
            self.commit,
        )

        self.assertEqual(
            record["execution"], "123456"
        )

        self.assertEqual(
            record["attempt"], "1"
        )

        self.assertEqual(len(self.calls), 2)

    def test_02_commit_invalide(self):

        self.commit = "invalid"

        with self.assertRaisesRegex(
            ValueError, "Commit plateforme invalide"
        ):

            self.invoke()

        self.assertEqual(self.calls, [])

    def test_03_commit_different(self):

        self.reject(
            "head_sha",
            "b" * 40,
            "Commit CI plateforme incoherent",
        )

    def test_04_branche_interdite(self):

        self.reject(
            "head_branch",
            "development",
            "Branche CI plateforme interdite",
        )

    def test_05_workflow_incorrect(self):

        self.reject(
            "path",
            ".github/workflows/ci-application.yml",
            "Workflow plateforme incoherent",
        )

    def test_06_evenement_interdit(self):

        self.reject(
            "event",
            "pull_request",
            "Evenement CI plateforme interdit",
        )

    def test_07_execution_en_cours(self):

        self.reject(
            "status",
            "in_progress",
            "CI plateforme non terminee",
        )

    def test_08_execution_echouee(self):

        self.reject(
            "conclusion",
            "failure",
            "CI plateforme non reussie",
        )

    def test_09_execution_annulee(self):

        self.reject(
            "conclusion",
            "cancelled",
            "CI plateforme non reussie",
        )

    def test_10_depot_externe(self):

        self.reject(
            "repository",
            {"full_name": "other/repository"},
            "Depot CI plateforme incoherent",
        )

    def test_11_fork_interdit(self):

        self.reject(
            "head_repository",
            {"full_name": "other/repository"},
            "Depot CI plateforme incoherent",
        )

    def test_12_execution_absente(self):

        self.listing = {
            "total_count": 0,
            "workflow_runs": [],
        }

        with self.assertRaisesRegex(
            ValueError,
            "Execution CI plateforme absente",
        ):

            self.invoke()

    def test_13_liste_incomplete(self):

        self.listing["total_count"] = 101

        with self.assertRaisesRegex(
            ValueError,
            "Liste CI plateforme incomplete",
        ):

            self.invoke()

    def test_14_identifiant_different(self):

        self.reject(
            "id",
            999999,
            "Identifiant execution GitHub incoherent",
        )

    def test_15_tentative_modifiee(self):

        self.reject(
            "run_attempt",
            2,
            "Tentative CI plateforme modifiee",
        )

    def test_16_tentative_invalide(self):

        self.listing["workflow_runs"][0][
            "run_attempt"
        ] = 0

        self.reject(
            "run_attempt",
            0,
            "Identifiant CI invalide",
        )

    def test_17_execution_recente_prioritaire(self):

        previous = copy.deepcopy(self.run)

        previous["id"] = 111111

        self.listing["workflow_runs"].append(
            previous
        )

        self.listing["total_count"] = 2

        self.run["conclusion"] = "failure"

        with self.assertRaisesRegex(
            ValueError,
            "CI plateforme non reussie",
        ):

            self.invoke()

        self.assertEqual(
            self.calls[-1],
            "actions/runs/123456",
        )

    def test_18_identifiant_booleen_interdit(self):

        self.listing["workflow_runs"][0]["id"] = True

        with self.assertRaisesRegex(
            ValueError,
            "Liste des executions CI invalide",
        ):

            self.invoke()




    def test_19_deux_workflows_obligatoires(self):

        admission = copy.deepcopy(self.run)

        admission["id"] = 222222

        admission["path"] = (
            ".github/workflows/ci-admission.yml"
        )

        def client(path):

            if "ci-admission.yml/runs?" in path:

                return {
                    "total_count": 1,
                    "workflow_runs": [admission],
                }

            if path == "actions/runs/222222":

                return admission

            return self.client(path)

        result = verify_deployment_ci(
            self.commit,
            client,
        )

        self.assertEqual(
            result["platform"]["execution"],
            "123456",
        )

        self.assertEqual(
            result["admission"]["execution"],
            "222222",
        )

    def test_20_admission_absente(self):

        def client(path):

            if "ci-admission.yml/runs?" in path:

                return {
                    "total_count": 0,
                    "workflow_runs": [],
                }

            return self.client(path)

        with self.assertRaises(ValueError):

            verify_deployment_ci(
                self.commit,
                client,
            )

    def test_21_admission_echouee(self):

        admission = copy.deepcopy(self.run)

        admission["id"] = 222222

        admission["path"] = (
            ".github/workflows/ci-admission.yml"
        )

        admission["conclusion"] = "failure"

        def client(path):

            if "ci-admission.yml/runs?" in path:

                return {
                    "total_count": 1,
                    "workflow_runs": [admission],
                }

            if path == "actions/runs/222222":

                return admission

            return self.client(path)

        with self.assertRaises(ValueError):

            verify_deployment_ci(
                self.commit,
                client,
            )


if __name__ == "__main__":

    unittest.main()
