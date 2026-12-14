#!/usr/bin/env python3
"""Controle du plan de suspension des donnees de production."""

import argparse
import json
import re
import sys
from pathlib import Path


PREFIX = "module.data."

PERSISTENT = {
    'aws_s3_bucket.photos_prod[0]',
    "aws_s3_bucket_ownership_controls.photos",
    "aws_s3_bucket_public_access_block.photos",
    "aws_s3_bucket_server_side_encryption_configuration.photos",
    "aws_s3_bucket_versioning.photos",
    "aws_s3_bucket_policy.photos",
    "aws_s3_bucket_lifecycle_configuration.photos",
    "aws_secretsmanager_secret.redis",
    "aws_secretsmanager_secret.postgres_application",
    "aws_secretsmanager_secret.postgres_migration",
    "aws_secretsmanager_secret.agent_password",
    "aws_secretsmanager_secret_version.redis",
    "aws_cloudwatch_log_group.backup_monitor",
    "aws_cloudwatch_log_group.photo_retention",
    "aws_kms_key.data_alerts",
    "aws_kms_alias.data_alerts",
}

TEMPORARY = {
    "aws_db_instance.postgres",
    "aws_db_subnet_group.postgres",
    "aws_db_parameter_group.postgres",
    "aws_elasticache_replication_group.redis",
    "aws_elasticache_subnet_group.redis",
    "aws_elasticache_parameter_group.redis",
    "aws_iam_policy.photos_web",
    "aws_iam_policy.photos_worker",
    "aws_iam_policy.secret_sync",
    "aws_iam_role.backup_monitor",
    "aws_iam_role_policy.backup_monitor",
    "aws_lambda_function.backup_monitor",
    "aws_iam_role.backup_scheduler",
    "aws_iam_role_policy.backup_scheduler",
    "aws_scheduler_schedule.backup_monitor",
    "aws_sns_topic.data_alerts",
    "aws_sns_topic_policy.data_alerts",
    "aws_cloudwatch_metric_alarm.backup_unhealthy",
    "aws_iam_role.photo_retention",
    "aws_iam_role_policy.photo_retention",
    "aws_lambda_function.photo_retention",
    "aws_iam_role.retention_scheduler",
    "aws_iam_role_policy.retention_scheduler",
    "aws_scheduler_schedule.photo_retention",
    "aws_cloudwatch_metric_alarm.retention_unhealthy",
    "aws_cloudwatch_metric_alarm.retention_scan_missing",
    "aws_cloudwatch_metric_alarm.retention_errors",
    "terraform_data.workload_identity_validation",
    "terraform_data.secret_sync_validation",
}

OPTIONAL_TEMPORARY = {
    "aws_iam_role_policy.photo_retention_enforcement[0]",
    "aws_iam_role.secret_sync[0]",
    "aws_eks_access_entry.secret_sync[0]",
    "aws_iam_role_policy_attachment.secret_sync[0]",
}

for workload in ("web", "worker"):

    for resource in (
        "aws_iam_role.workload",
        "aws_iam_role_policy_attachment.workload",
        "aws_eks_pod_identity_association.workload",
    ):

        OPTIONAL_TEMPORARY.add(
            f'{resource}["{workload}"]'
        )


PERSISTENT = {PREFIX + item for item in PERSISTENT}

TEMPORARY = {PREFIX + item for item in TEMPORARY}

OPTIONAL_TEMPORARY = {
    PREFIX + item for item in OPTIONAL_TEMPORARY
}


def require(condition, message):

    if not condition:

        raise ValueError(message)


def managed_inventory(module):

    require(
        isinstance(module, dict),
        "Inventaire Terraform invalide",
    )

    result = {}

    for resource in module.get("resources", []):

        if resource.get("mode") == "data":

            continue

        require(
            resource.get("mode") == "managed",
            "Mode de ressource inconnu dans l'inventaire",
        )

        address = resource["address"]

        require(
            address not in result,
            "Adresse dupliquee dans l'inventaire",
        )

        require(
            isinstance(resource.get("values"), dict),
            "Valeurs de ressource absentes",
        )

        result[address] = resource["values"]

    for child in module.get("child_modules", []):

        nested = managed_inventory(child)

        require(
            not result.keys() & nested.keys(),
            "Adresse dupliquee dans les modules",
        )

        result.update(nested)

    return result


def validate_plan(plan):

    require(
        isinstance(plan, dict),
        "Document de plan invalide",
    )

    require(
        str(plan.get("format_version", "")).startswith("1."),
        "Format Terraform non pris en charge",
    )

    require(
        plan.get("errored") is False,
        "Plan Terraform en erreur",
    )

    require(
        type(plan.get("complete")) is bool,
        "Indicateur de completude absent ou invalide",
    )

    require(
        plan.get("applyable") is True,
        "Plan Terraform non applicable",
    )

    require(
        not plan.get("deferred_changes"),
        "Modifications differees interdites",
    )

    require(
        not plan.get("resource_drift"),
        "Derive des ressources a examiner",
    )

    prior_root = (
        plan.get("prior_state", {})
        .get("values", {})
        .get("root_module")
    )

    prior = managed_inventory(prior_root)

    require(
        PERSISTENT <= prior.keys(),
        "Inventaire initial persistant incomplet",
    )

    require(
        TEMPORARY <= prior.keys(),
        "Inventaire initial temporaire incomplet",
    )

    require(
        prior.keys() <= (
            PERSISTENT |
            TEMPORARY |
            OPTIONAL_TEMPORARY
        ),
        "Ressource initiale hors perimetre",
    )

    expected_deleted = set(prior) - PERSISTENT

    planned_values = plan.get("planned_values")

    require(
        isinstance(planned_values, dict),
        "Inventaire planifie absent",
    )

    planned = managed_inventory(
        planned_values.get("root_module", {})
    )

    require(
        planned.keys() <= PERSISTENT,
        "Ressource temporaire ou inconnue dans l'etat planifie",
    )

    for address, values in planned.items():

        require(
            values == prior[address],
            "Modification des valeurs persistantes planifiees",
        )

    resources = plan.get("resource_changes")

    require(
        isinstance(resources, list) and resources,
        "Inventaire des modifications absent",
    )

    seen = set()
    retained = set(PERSISTENT)
    deleted = set()

    for item in resources:

        if item.get("mode") == "data":

            require(
                item["change"]["actions"] in (
                    ["no-op"], ["read"]
                ),
                "Modification de source de donnees inattendue",
            )

            continue

        require(
            item.get("mode") == "managed",
            "Mode de ressource inconnu",
        )

        address = item["address"]
        change = item["change"]
        actions = change["actions"]

        require(
            address not in seen,
            "Adresse dupliquee",
        )

        seen.add(address)

        require(
            address in prior,
            "Ressource absente de l'inventaire initial",
        )

        require(
            change.get("before") == prior[address],
            "Etat avant modification incoherent",
        )

        require(
            not item.get("previous_address")
            and not item.get("deposed")
            and not change.get("importing"),
            "Deplacement, import ou instance deposee interdit",
        )

        require(
            address in (
                PERSISTENT |
                TEMPORARY |
                OPTIONAL_TEMPORARY
            ),
            "Ressource hors perimetre : " + address,
        )

        if address in PERSISTENT:

            require(
                actions == ["no-op"],
                "Ressource persistante modifiee : " + address,
            )

            require(
                isinstance(change.get("before"), dict)
                and change.get("before") == change.get("after"),
                "Etat persistant incoherent",
            )

            retained.add(address)

        else:

            require(
                actions == ["delete"],
                "Action temporaire inattendue : " + address,
            )

            before = change.get("before")

            require(
                isinstance(before, dict),
                "Etat avant destruction absent",
            )

            require(
                change.get("after") is None,
                "Etat apres destruction inattendu",
            )

            if address == PREFIX + "aws_db_instance.postgres":

                require(
                    before.get("identifier")
                    == "signalo-prod-postgres",
                    "Instance PostgreSQL non autorisee",
                )

                require(
                    before.get("deletion_protection") is False,
                    "Protection RDS encore active",
                )

                require(
                    before.get("storage_encrypted") is True,
                    "Chiffrement PostgreSQL absent",
                )

                require(
                    before.get("skip_final_snapshot") is False,
                    "Snapshot final PostgreSQL obligatoire",
                )

                require(
                    before.get("delete_automated_backups") is False,
                    "Suppression des sauvegardes RDS interdite",
                )

                require(
                    re.fullmatch(
                        r"signalo-prod-postgres-final-\d{8}-\d{6}",
                        before.get("final_snapshot_identifier") or "",
                    ) is not None,
                    "Snapshot final PostgreSQL invalide",
                )

            if address == (
                PREFIX + "aws_elasticache_replication_group.redis"
            ):

                require(
                    before.get("replication_group_id")
                    == "signalo-prod-redis",
                    "Groupe Redis non autorise",
                )

                require(
                    before.get("at_rest_encryption_enabled") is True,
                    "Chiffrement Redis absent",
                )

                require(
                    re.fullmatch(
                        r"signalo-prod-redis-final-\d{8}-\d{6}",
                        before.get("final_snapshot_identifier") or "",
                    ) is not None,
                    "Snapshot final Redis invalide",
                )

            deleted.add(address)

    require(
        retained == PERSISTENT,
        "Inventaire des ressources persistantes incomplet",
    )

    require(
        deleted == expected_deleted,
        "Inventaire des suppressions non conforme",
    )

    return retained, deleted


def main():

    parser = argparse.ArgumentParser(
        description="Validation du plan de suspension production"
    )

    parser.add_argument("plan_json")

    args = parser.parse_args()

    try:

        plan = json.loads(
            Path(args.plan_json).read_text()
        )

        retained, deleted = validate_plan(plan)

        print("=== Ressources conservees ===")

        for address in sorted(retained):

            print(address)

        print("=== Ressources a supprimer ===")

        for address in sorted(deleted):

            print(address)

        print("Ressources conservees:", len(retained))
        print("Ressources a supprimer:", len(deleted))

        print("SUCCESS: Plan de suspension conforme")

        return 0

    except ValueError as error:

        print("FAIL: Plan de suspension refuse:", error)

        return 1

    except Exception as error:

        print("FAIL: Lecture du plan:", type(error).__name__)

        return 1


if __name__ == "__main__":

    sys.exit(main())
