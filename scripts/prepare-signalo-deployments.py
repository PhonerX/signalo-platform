#!/usr/bin/env python3

"""Preparation des deployments Signalo de recette."""

import argparse
import re

from pathlib import Path

import yaml


def require(condition, message):
    if not condition:
        raise SystemExit(f"FAIL: {message}")


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("manifest")
    parser.add_argument("image_reference")
    parser.add_argument("output")

    args = parser.parse_args()

    reference = args.image_reference
    destination = Path(args.output)

    require(
        re.fullmatch(
            r"[0-9]{12}\.dkr\.ecr\.eu-west-3"
            r"\.amazonaws\.com/signalo@sha256:[a-f0-9]{64}",
            reference
        ),
        "Reference image invalide"
    )

    require(
        not destination.exists(),
        "Le fichier de destination existe deja"
    )

    documents = list(
        yaml.safe_load_all(
            Path(args.manifest).read_text(
                encoding="utf-8"
            )
        )
    )

    expected = {
        ("ConfigMap", "signalo-config"),
        ("ConfigMap", "signalo-storage"),
        ("Service", "signalo-web"),
        ("Service", "signalo-worker"),
        ("Deployment", "signalo-web"),
        ("Deployment", "signalo-worker"),
    }

    require(
        len(documents) == len(expected),
        "Nombre de ressources inattendu"
    )

    resources = {}

    for document in documents:

        require(
            isinstance(document, dict),
            "Ressource Kubernetes invalide"
        )

        metadata = document.get("metadata", {})

        require(
            metadata.get("namespace") == "test",
            "Namespace interdit"
        )

        key = (
            document.get("kind"),
            metadata.get("name")
        )

        require(
            key in expected and key not in resources,
            "Ressource inattendue ou dupliquee"
        )

        resources[key] = document

    require(
        set(resources) == expected,
        "Configuration applicative incomplete"
    )

    deployments = []

    for component in ("web", "worker"):

        name = f"signalo-{component}"

        deployment = resources[
            ("Deployment", name)
        ]

        require(
            deployment["apiVersion"] == "apps/v1",
            "Version API inattendue"
        )

        pod = deployment["spec"]["template"]["spec"]

        require(
            pod.get("serviceAccountName") == name,
            "Compte de service inattendu"
        )

        require(
            pod.get("automountServiceAccountToken")
            is False,
            "Montage du jeton Kubernetes interdit"
        )

        require(
            pod.get("securityContext", {}).get(
                "runAsNonRoot"
            ) is True,
            "Execution root interdite"
        )

        require(
            not pod.get("hostNetwork")
            and not pod.get("hostPID")
            and not pod.get("hostIPC")
            and not pod.get("initContainers"),
            "Configuration de Pod interdite"
        )

        containers = pod.get("containers", [])

        require(
            len(containers) == 1,
            "Nombre de conteneurs inattendu"
        )

        container = containers[0]

        require(
            container.get("name") == component,
            "Nom de conteneur inattendu"
        )

        require(
            container.get("image") == reference,
            "Digest de deploiement non conforme"
        )

        security = container.get(
            "securityContext", {}
        )

        require(
            security.get("allowPrivilegeEscalation")
            is False,
            "Elevation de privileges interdite"
        )

        require(
            security.get("readOnlyRootFilesystem")
            is True,
            "Systeme de fichiers non conforme"
        )

        require(
            not security.get("privileged"),
            "Conteneur privilegie interdit"
        )

        require(
            "ALL" in security.get(
                "capabilities", {}
            ).get("drop", []),
            "Capabilities non conformes"
        )

        for probe in (
            "startupProbe",
            "readinessProbe",
            "livenessProbe",
        ):

            require(
                probe in container,
                f"Sonde absente : {probe}"
            )

        deployments.append(deployment)

        print(f"PASS: Deployment {name} conforme")

    try:
        with destination.open(
            "x",
            encoding="utf-8"
        ) as file:

            yaml.safe_dump_all(
                deployments,
                file,
                sort_keys=False
            )

    except FileExistsError:

        raise SystemExit(
            "FAIL: Le fichier de destination existe deja"
        ) from None

    destination.chmod(0o600)

    print("PASS: Digest identique pour web et worker")
    print("PASS: Configuration originale preservee")
    print("PASS: ConfigMaps et Services exclus")
    print("SUCCESS: Deployments de recette prepares")


if __name__ == "__main__":
    main()
