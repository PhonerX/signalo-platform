#!/usr/bin/env python3

"""Preparation du Job de migration pour une livraison."""

import argparse
import re
from pathlib import Path

import yaml


def fail(message):
    raise SystemExit(f"FAIL: {message}")


def main():
    parser = argparse.ArgumentParser(
        description="Preparation du Job de migration Signalo"
    )

    parser.add_argument("manifest")
    parser.add_argument("execution")
    parser.add_argument("image_reference")
    parser.add_argument("output")

    args = parser.parse_args()

    if not re.fullmatch(
        r"[a-z0-9][a-z0-9-]{0,39}",
        args.execution
    ) or args.execution.endswith("-"):
        fail("Identifiant execution invalide")

    if not re.fullmatch(
        r"[0-9]{12}\.dkr\.ecr\.eu-west-3"
        r"\.amazonaws\.com/signalo@sha256:[a-f0-9]{64}",
        args.image_reference
    ):
        fail("Reference image invalide")

    source = Path(args.manifest)
    destination = Path(args.output)

    if destination.exists():
        fail("Le fichier de destination existe deja")

    documents = [
        document
        for document in yaml.safe_load_all(
            source.read_text(encoding="utf-8")
        )
        if document
    ]

    if len(documents) != 1:
        fail("Un seul Job de migration attendu")

    job = documents[0]

    if job.get("kind") != "Job":
        fail("La ressource doit etre un Job")

    if job.get("apiVersion") != "batch/v1":
        fail("Version API inattendue")

    metadata = job["metadata"]

    if metadata.get("namespace") != "test":
        fail("Namespace de migration interdit")

    if metadata.get("name") != "signalo-migrate":
        fail("Nom de migration inattendu")

    pod = job["spec"]["template"]["spec"]

    if pod.get("serviceAccountName") != "signalo-migrate":
        fail("Compte de service inattendu")

    if pod.get("automountServiceAccountToken") is not False:
        fail("Montage du jeton Kubernetes interdit")

    if pod.get("restartPolicy") != "Never":
        fail("Politique de redemarrage inattendue")

    containers = pod["containers"]

    if len(containers) != 1:
        fail("Nombre de conteneurs inattendu")

    container = containers[0]

    if container.get("name") != "migrate":
        fail("Conteneur de migration inattendu")

    if container.get("image") != args.image_reference:
        fail("Digest de migration non conforme")

    if container.get("command") != [
        "python", "-m", "signalo", "migrate"
    ]:
        fail("Commande de migration inattendue")

    if pod["securityContext"].get("runAsNonRoot") is not True:
        fail("Execution non-root obligatoire")

    if container["securityContext"].get(
        "allowPrivilegeEscalation"
    ) is not False:
        fail("Elevation de privileges interdite")

    job_name = f"signalo-migrate-{args.execution}"

    metadata["name"] = job_name

    metadata.setdefault("labels", {})[
        "signalo.io/execution"
    ] = args.execution

    job["spec"]["template"]["metadata"].setdefault(
        "labels", {}
    )["signalo.io/execution"] = args.execution

    with destination.open("x", encoding="utf-8") as file:
        yaml.safe_dump(
            job,
            file,
            sort_keys=False
        )

    destination.chmod(0o600)

    print("PASS: Namespace de recette valide")
    print("PASS: Digest de migration conforme")
    print("PASS: Parametres de securite verifies")
    print("PASS: Configuration du Job preservee")
    print(f"Job: {job_name}")


if __name__ == "__main__":
    main()
