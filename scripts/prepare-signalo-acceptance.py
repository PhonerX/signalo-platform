#!/usr/bin/env python3

"""Preparation du Job de recette automatisee."""

import argparse
import re

from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):

    if not condition:
        raise SystemExit(f"FAIL: {message}")


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("version")
    parser.add_argument("execution")
    parser.add_argument("image_reference")
    parser.add_argument("output")

    args = parser.parse_args()

    require(
        re.fullmatch(
            r"[0-9]+\.[0-9]+\.[0-9]+",
            args.version
        ),
        "Version invalide"
    )

    require(
        re.fullmatch(
            r"[a-z0-9][a-z0-9-]{0,39}",
            args.execution
        )
        and not args.execution.endswith("-"),
        "Identifiant execution invalide"
    )

    require(
        re.fullmatch(
            r"[0-9]{12}\.dkr\.ecr\.eu-west-3"
            r"\.amazonaws\.com/signalo@sha256:[a-f0-9]{64}",
            args.image_reference
        ),
        "Reference image invalide"
    )

    destination = Path(args.output)

    require(
        not destination.exists(),
        "Le fichier de destination existe deja"
    )

    source = (
        ROOT / "scripts/acceptance/test-signalo.py"
    ).read_text(encoding="utf-8")

    compile(source, "test-signalo.py", "exec")

    name = f"signalo-acceptance-{args.execution}"

    labels = {
        "app.kubernetes.io/name": "signalo",
        "app.kubernetes.io/component": "acceptance",
        "signalo.io/execution": args.execution
    }

    job = {
        "apiVersion": "batch/v1",
        "kind": "Job",
        "metadata": {
            "name": name,
            "namespace": "test",
            "labels": labels.copy()
        },
        "spec": {
            "completions": 1,
            "parallelism": 1,
            "backoffLimit": 0,
            "activeDeadlineSeconds": 600,
            "template": {
                "metadata": {
                    "labels": labels.copy()
                },
                "spec": {
                    "serviceAccountName":
                        "signalo-acceptance",
                    "automountServiceAccountToken": False,
                    "priorityClassName": "signalo-test",
                    "restartPolicy": "Never",
                    "securityContext": {
                        "runAsNonRoot": True,
                        "runAsUser": 10001,
                        "runAsGroup": 10001,
                        "fsGroup": 10001,
                        "seccompProfile": {
                            "type": "RuntimeDefault"
                        }
                    },
                    "containers": [{
                        "name": "acceptance",
                        "image": args.image_reference,
                        "imagePullPolicy": "IfNotPresent",
                        "command": [
                            "python", "-u", "-c", source
                        ],
                        "securityContext": {
                            "allowPrivilegeEscalation": False,
                            "readOnlyRootFilesystem": True,
                            "capabilities": {
                                "drop": ["ALL"]
                            }
                        },
                        "resources": {
                            "requests": {
                                "cpu": "100m",
                                "memory": "256Mi"
                            },
                            "limits": {
                                "cpu": "250m",
                                "memory": "512Mi"
                            }
                        },
                        "env": [
                            {
                                "name": "SIGNALO_ENV",
                                "value": "test"
                            },
                            {
                                "name": "SIGNALO_TEST_VERSION",
                                "value": args.version
                            },
                            {
                                "name": "SIGNALO_TEST_EXECUTION",
                                "value": args.execution
                            },
                            {
                                "name": "DATABASE_URL",
                                "valueFrom": {
                                    "secretKeyRef": {
                                        "name": "db-app",
                                        "key": "DATABASE_URL"
                                    }
                                }
                            },
                            {
                                "name": "AGENT_PASSWORD",
                                "valueFrom": {
                                    "secretKeyRef": {
                                        "name": "agent-password",
                                        "key": "AGENT_PASSWORD"
                                    }
                                }
                            }
                        ],
                        "volumeMounts": [
                            {
                                "name": "rds-ca",
                                "mountPath":
                                    "/etc/ssl/certs/rds-global-bundle.pem",
                                "subPath":
                                    "rds-global-bundle.pem",
                                "readOnly": True
                            },
                            {
                                "name": "tmp",
                                "mountPath": "/tmp"
                            }
                        ]
                    }],
                    "volumes": [
                        {
                            "name": "rds-ca",
                            "configMap": {
                                "name": "signalo-rds-ca",
                                "defaultMode": 292
                            }
                        },
                        {
                            "name": "tmp",
                            "emptyDir": {
                                "sizeLimit": "64Mi"
                            }
                        }
                    ]
                }
            }
        }
    }

    try:

        with destination.open(
            "x",
            encoding="utf-8"
        ) as file:

            yaml.safe_dump(
                job,
                file,
                sort_keys=False
            )

    except FileExistsError:

        raise SystemExit(
            "FAIL: Le fichier de destination existe deja"
        ) from None

    destination.chmod(0o600)

    print("PASS: Namespace de recette impose")
    print("PASS: Reference image immuable")
    print("PASS: Compte de service dedie")
    print("PASS: Secrets references sans valeurs")
    print("PASS: Execution non privilegiee")
    print(f"Job: {name}")
    print("SUCCESS: Job de recette prepare")


if __name__ == "__main__":
    main()
