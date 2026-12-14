#!/usr/bin/env python3
"""Synchronisation administrative des secrets de production Signalo."""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

import boto3

from botocore.exceptions import ClientError

from secret_sync_aws import check_source_metadata
from secret_sync_config import SECRET_MAPPING, source_name
from secret_sync_identity import AWS_REGION, EKS_CLUSTER_NAME
from secret_sync_kubernetes import validate_destination_object
from secret_sync_workflow import prepare_objects


ENVIRONMENT = "prod"


def kubectl(arguments, environment, obj=None):

    result = subprocess.run(
        ["kubectl", "--request-timeout=30s", *arguments],
        input=json.dumps(obj) if obj is not None else None,
        env=environment,
        text=True,
        capture_output=True,
        timeout=60,
    )

    if result.returncode != 0:
        raise RuntimeError("Operation Kubernetes en echec")

    return result.stdout.strip()


def main():

    parser = argparse.ArgumentParser(
        description="Synchronisation des secrets de production Signalo"
    )

    parser.add_argument("--account-id", required=True)

    parser.add_argument(
        "--apply",
        action="store_true",
        help="Appliquer les secrets apres validation serveur",
    )

    args = parser.parse_args()

    stage = "Initialisation"

    try:

        if not re.fullmatch(r"[0-9]{12}", args.account_id):
            raise ValueError("Compte AWS invalide")

        os.umask(0o077)

        admin_env = os.environ.copy()

        admin_env.update({
            "AWS_REGION": AWS_REGION,
            "AWS_DEFAULT_REGION": AWS_REGION,
            "AWS_PAGER": "",
        })

        admin_session = boto3.Session(region_name=AWS_REGION)

        stage = "Verification du compte administratif"

        identity = admin_session.client("sts").get_caller_identity()

        if identity["Account"] != args.account_id:
            raise ValueError("Compte AWS non autorise")

        print("PASS: Compte administratif conforme")

        stage = "Resolution des endpoints de production"

        postgres_host = admin_session.client(
            "rds"
        ).describe_db_instances(
            DBInstanceIdentifier="signalo-prod-postgres"
        )["DBInstances"][0]["Endpoint"]["Address"]

        redis_host = admin_session.client(
            "elasticache"
        ).describe_replication_groups(
            ReplicationGroupId="signalo-prod-redis"
        )["ReplicationGroups"][0]["NodeGroups"][0][
            "PrimaryEndpoint"
        ]["Address"]

        print("PASS: Endpoints de production recuperes")

        with tempfile.TemporaryDirectory() as directory:

            stage = "Preparation du contexte administratif"

            admin_env["KUBECONFIG"] = os.path.join(
                directory, "kubeconfig"
            )

            result = subprocess.run(
                [
                    "aws", "eks", "update-kubeconfig",
                    "--region", AWS_REGION,
                    "--name", EKS_CLUSTER_NAME,
                    "--kubeconfig", admin_env["KUBECONFIG"],
                ],
                env=admin_env,
                capture_output=True,
                text=True,
                timeout=60,
            )

            if result.returncode != 0:
                raise RuntimeError(
                    "Preparation kubeconfig impossible"
                )

            context = (
                f"arn:aws:eks:{AWS_REGION}:"
                f"{args.account_id}:cluster/{EKS_CLUSTER_NAME}"
            )

            if kubectl(
                ["config", "current-context"],
                admin_env,
            ) != context:
                raise ValueError("Contexte Kubernetes non autorise")

            print("PASS: Contexte Kubernetes conforme")

            stage = "Obtention des autorisations temporaires"

            credentials = admin_session.client("sts").assume_role(
                RoleArn=(
                    f"arn:aws:iam::{args.account_id}:"
                    "role/signalo-prod-secret-sync"
                ),
                RoleSessionName="signalo-synchronisation-prod",
                DurationSeconds=900,
            )["Credentials"]

            session = boto3.Session(
                aws_access_key_id=credentials["AccessKeyId"],
                aws_secret_access_key=credentials["SecretAccessKey"],
                aws_session_token=credentials["SessionToken"],
                region_name=AWS_REGION,
            )

            role_env = admin_env.copy()

            role_env.update({
                "AWS_ACCESS_KEY_ID": credentials["AccessKeyId"],
                "AWS_SECRET_ACCESS_KEY": credentials["SecretAccessKey"],
                "AWS_SESSION_TOKEN": credentials["SessionToken"],
            })

            stage = "Verification des sources AWS"

            metadata = check_source_metadata(
                session,
                ENVIRONMENT,
                args.account_id,
            )

            if set(metadata) != set(SECRET_MAPPING):
                raise RuntimeError("Sources incompletes")

            if not all(metadata.values()):
                raise RuntimeError("Validation incomplete")

            print("PASS: Identite et quatre sources AWS validees")

            stage = "Lecture des secrets applicatifs"

            client = session.client("secretsmanager")

            payloads = {}

            for component in SECRET_MAPPING:

                payloads[component] = client.get_secret_value(
                    SecretId=source_name(ENVIRONMENT, component),
                    VersionStage="AWSCURRENT",
                )["SecretString"]

                print(f"PASS: Source {component} disponible")

            stage = "Preparation des objets Kubernetes"

            objects = prepare_objects(
                ENVIRONMENT,
                payloads,
                postgres_host,
                redis_host,
            )

            if len(objects) != 4:
                raise RuntimeError("Nombre de secrets invalide")

            for obj in objects:

                validate_destination_object(ENVIRONMENT, obj)

                print(
                    "PASS: Objet Kubernetes "
                    f"{obj['metadata']['name']} valide"
                )

            command = [
                "--context", context,
                "--namespace", ENVIRONMENT,
                "apply",
                "--server-side",
                "--field-manager=signalo-secret-sync",
                "-f", "-",
                "-o", "name",
            ]

            # Valider tous les objets avant toute modification.

            for obj in objects:

                name = obj["metadata"]["name"]

                stage = f"Simulation Kubernetes {name}"

                kubectl(
                    command + ["--dry-run=server"],
                    role_env,
                    obj,
                )

                print(f"PASS: Simulation {name}")

            if not args.apply:

                print("SUCCESS: Quatre simulations validees")
                print("INFO: Aucun secret Kubernetes modifie")

                return 0

            for obj in objects:

                name = obj["metadata"]["name"]

                stage = f"Synchronisation Kubernetes {name}"

                kubectl(command, role_env, obj)

                print(f"PASS: Secret {name} synchronise")

            print("SUCCESS: Quatre secrets synchronises")

            return 0

    except ClientError as error:

        print(f"FAIL: Etape : {stage}")
        print("Code AWS :", error.response["Error"]["Code"])

        return 1

    except Exception as error:

        print(f"FAIL: Etape : {stage}")
        print(f"Type erreur : {type(error).__name__}")

        return 1


if __name__ == "__main__":
    sys.exit(main())
