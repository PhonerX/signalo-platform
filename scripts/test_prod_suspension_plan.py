"""Tests hors ligne du controle de suspension production."""

import importlib.util
import copy
import unittest
from pathlib import Path


SPEC = importlib.util.spec_from_file_location(
    "suspension",
    Path(__file__).with_name(
        "check-prod-suspension-plan.py"
    ),
)

suspension = importlib.util.module_from_spec(SPEC)

SPEC.loader.exec_module(suspension)


RDS = "module.data.aws_db_instance.postgres"

REDIS = (
    "module.data.aws_elasticache_replication_group.redis"
)


class SuspensionPlanTests(unittest.TestCase):

    def setUp(self):

        self.plan = {
            "format_version": "1.2",
            "errored": False,
            "complete": True,
            "applyable": True,
            "resource_changes": [],
        }

        for address in sorted(
            suspension.PERSISTENT |
            suspension.TEMPORARY |
            suspension.OPTIONAL_TEMPORARY
        ):

            persistent = address in suspension.PERSISTENT

            before = {"id": address}

            if address == RDS:

                before.update({
                    "identifier": "signalo-prod-postgres",
                    "deletion_protection": False,
                    "storage_encrypted": True,
                    "skip_final_snapshot": False,
                    "delete_automated_backups": False,
                    "final_snapshot_identifier":
                        "signalo-prod-postgres-final-20261214-120000",
                })

            if address == REDIS:

                before.update({
                    "replication_group_id":
                        "signalo-prod-redis",
                    "at_rest_encryption_enabled": True,
                    "final_snapshot_identifier":
                        "signalo-prod-redis-final-20261214-120000",
                })

            self.plan["resource_changes"].append({
                "address": address,
                "mode": "managed",
                "change": {
                    "actions": (
                        ["no-op"] if persistent
                        else ["delete"]
                    ),
                    "before": before,
                    "after": (
                        before.copy() if persistent
                        else None
                    ),
                },
            })

        self.rebuild_inventory()

    def rebuild_inventory(self):

        initial = []
        planned = []

        for item in self.plan["resource_changes"]:

            resource = {
                "address": item["address"],
                "mode": "managed",
                "values": copy.deepcopy(
                    item["change"]["before"]
                ),
            }

            initial.append(resource)

            if item["address"] in suspension.PERSISTENT:

                planned.append(
                    copy.deepcopy(resource)
                )

        self.plan["prior_state"] = {
            "values": {
                "root_module": {
                    "resources": initial
                }
            }
        }

        self.plan["planned_values"] = {
            "root_module": {
                "resources": planned
            }
        }

    def resource(self, address):

        return next(
            item
            for item in self.plan["resource_changes"]
            if item["address"] == address
        )

    def reject(self):

        with self.assertRaises(ValueError):

            suspension.validate_plan(self.plan)

    def test_plan_conforme(self):

        retained, deleted = suspension.validate_plan(
            self.plan
        )

        self.assertEqual(len(retained), 16)

        self.assertEqual(
            deleted,
            suspension.TEMPORARY |
            suspension.OPTIONAL_TEMPORARY,
        )

    def test_ressources_facultatives_absentes(self):

        self.plan["resource_changes"] = [
            item
            for item in self.plan["resource_changes"]
            if item["address"]
            not in suspension.OPTIONAL_TEMPORARY
        ]

        self.rebuild_inventory()

        suspension.validate_plan(self.plan)

    def test_suppression_ressources_persistantes(self):

        for address in sorted(suspension.PERSISTENT):

            with self.subTest(address=address):

                resource = self.resource(address)

                resource["change"]["actions"] = ["delete"]

                self.reject()

                resource["change"]["actions"] = ["no-op"]

    def test_modification_ressource_persistante(self):

        self.resource(
            'module.data.aws_s3_bucket.photos_prod[0]'
        )["change"]["actions"] = ["update"]

        self.reject()

    def test_remplacement_ressource(self):

        self.resource(RDS)["change"]["actions"] = [
            "delete", "create"
        ]

        self.reject()

    def test_creation_ressource(self):

        self.resource(RDS)["change"]["actions"] = [
            "create"
        ]

        self.reject()

    def test_modification_ressource_temporaire(self):

        self.resource(RDS)["change"]["actions"] = [
            "update"
        ]

        self.reject()

    def test_ressource_inconnue(self):

        self.resource(RDS)["address"] = (
            "module.data.aws_db_instance.inconnue"
        )

        self.reject()

    def test_persistant_hors_modifications(self):

        self.plan["complete"] = False

        address = (
            "module.data.aws_secretsmanager_secret.redis"
        )

        self.plan["resource_changes"].remove(
            self.resource(address)
        )

        retained, deleted = suspension.validate_plan(
            self.plan
        )

        self.assertIn(address, retained)

        self.assertNotIn(address, deleted)

        self.assertEqual(
            retained,
            suspension.PERSISTENT,
        )

    def test_ressource_temporaire_absente(self):

        self.plan["resource_changes"].remove(
            self.resource(REDIS)
        )

        self.reject()

    def test_protection_rds_active(self):

        self.resource(RDS)["change"]["before"][
            "deletion_protection"
        ] = True

        self.reject()

    def test_snapshot_rds_ignore(self):

        self.resource(RDS)["change"]["before"][
            "skip_final_snapshot"
        ] = True

        self.reject()

    def test_snapshot_rds_invalide(self):

        self.resource(RDS)["change"]["before"][
            "final_snapshot_identifier"
        ] = None

        self.reject()

    def test_snapshot_redis_invalide(self):

        self.resource(REDIS)["change"]["before"][
            "final_snapshot_identifier"
        ] = None

        self.reject()

    def test_instance_recette(self):

        self.resource(RDS)["change"]["before"][
            "identifier"
        ] = "signalo-test-postgres"

        self.reject()

    def test_redis_recette(self):

        self.resource(REDIS)["change"]["before"][
            "replication_group_id"
        ] = "signalo-test-redis"

        self.reject()

    def test_rds_non_chiffre(self):

        self.resource(RDS)["change"]["before"][
            "storage_encrypted"
        ] = False

        self.reject()

    def test_redis_non_chiffre(self):

        self.resource(REDIS)["change"]["before"][
            "at_rest_encryption_enabled"
        ] = False

        self.reject()

    def test_suppression_sauvegardes_rds(self):

        self.resource(RDS)["change"]["before"][
            "delete_automated_backups"
        ] = True

        self.reject()

    def test_plan_incomplet(self):

        self.plan["complete"] = False

        self.plan["resource_changes"].remove(
            self.resource(REDIS)
        )

        self.reject()

    def test_plan_en_erreur(self):

        self.plan["errored"] = True

        self.reject()

    def test_plan_non_applicable(self):

        self.plan["applyable"] = False

        self.reject()

    def test_derive_detectee(self):

        self.plan["resource_drift"] = [{"address": RDS}]

        self.reject()

    def test_modification_differee(self):

        self.plan["deferred_changes"] = [{"address": RDS}]

        self.reject()

    def test_adresse_dupliquee(self):

        self.plan["resource_changes"].append(
            self.resource(RDS).copy()
        )

        self.reject()


    def targeted_plan(self):

        self.plan["complete"] = False

        self.plan["resource_changes"] = [
            item
            for item in self.plan["resource_changes"]
            if item["address"]
            not in suspension.PERSISTENT
        ]

        self.plan["planned_values"] = {
            "root_module": {}
        }

    def test_plan_cible_reel(self):

        self.targeted_plan()

        retained, deleted = suspension.validate_plan(
            self.plan
        )

        self.assertEqual(len(retained), 16)

        self.assertEqual(
            deleted,
            suspension.TEMPORARY |
            suspension.OPTIONAL_TEMPORARY,
        )

    def test_etat_initial_absent(self):

        self.targeted_plan()

        del self.plan["prior_state"]

        self.reject()

    def test_etat_planifie_absent(self):

        self.targeted_plan()

        del self.plan["planned_values"]

        self.reject()

    def test_persistant_absent_etat_initial(self):

        self.targeted_plan()

        resources = self.plan["prior_state"][
            "values"
        ]["root_module"]["resources"]

        resources[:] = [
            item for item in resources
            if item["address"]
            != 'module.data.aws_s3_bucket.photos_prod[0]'
        ]

        self.reject()

    def test_facultatif_present_non_supprime(self):

        self.targeted_plan()

        address = sorted(
            suspension.OPTIONAL_TEMPORARY
        )[0]

        self.plan["resource_changes"].remove(
            self.resource(address)
        )

        self.reject()

    def test_ressource_initiale_inconnue(self):

        self.targeted_plan()

        self.plan["prior_state"]["values"][
            "root_module"
        ]["resources"].append({
            "address": "module.data.terraform_data.inconnue",
            "mode": "managed",
            "values": {"id": "validation"},
        })

        self.reject()

    def test_persistant_planifie_modifie(self):

        self.plan["planned_values"][
            "root_module"
        ]["resources"][0]["values"]["id"] = "modifie"

        self.reject()

    def test_completude_absente(self):

        del self.plan["complete"]

        self.reject()


if __name__ == "__main__":

    unittest.main()
