#!/usr/bin/env python3

"""Verification des livraisons pedagogiques Signalo."""

import argparse
import importlib.util
import json
import re
import sys

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

sys.dont_write_bytecode = True

SPEC = importlib.util.spec_from_file_location(
    "delivery",
    ROOT / "scripts/verify-signalo-delivery.py"
)

DELIVERY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DELIVERY)

require = DELIVERY.require


def verify_training_record(record, version):

    expected = {
        "schema_version": 1,
        "application": "signalo",
        "version": version,
        "mode": "training",
        "region": "eu-west-3",
        "ecr_repository": "signalo",
        "cluster": "signalo-eks",
        "namespace": "test",
        "security_status": "non_conforme",
        "production_eligible": False
    }

    require(
        isinstance(record, dict),
        "Descripteur pedagogique invalide"
    )

    require(
        set(record) == set(expected) | {
            "tag", "digest", "justification"
        },
        "Structure du descripteur inattendue"
    )

    for field, value in expected.items():
        require(
            type(record.get(field)) is type(value)
            and record[field] == value,
            f"Champ pedagogique incoherent : {field}"
        )

    require(
        record["tag"] == f"{version}-training",
        "Tag pedagogique non autorise"
    )

    require(
        isinstance(record["digest"], str)
        and re.fullmatch(
            r"sha256:[a-f0-9]{64}",
            record["digest"]
        ),
        "Digest pedagogique invalide"
    )

    require(
        isinstance(record["justification"], str)
        and bool(record["justification"].strip()),
        "Justification pedagogique obligatoire"
    )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--version", required=True)
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--output", required=True)

    parser.add_argument(
        "--accept-training-exception",
        action="store_true"
    )

    args = parser.parse_args()

    require(
        args.accept_training_exception,
        "Acceptation explicite de la derogation obligatoire"
    )

    require(
        args.namespace == "test",
        "Derogation interdite hors recette"
    )

    require(
        re.fullmatch(
            r"[0-9]+\.[0-9]+\.[0-9]+",
            args.version
        ),
        "Version invalide"
    )

    output = Path(args.output)

    require(
        not output.exists(),
        "Le fichier de destination existe deja"
    )

    descriptor = (
        ROOT / "security/training" /
        f"{args.version}.json"
    )

    require(
        descriptor.is_file(),
        "Aucune derogation pour cette version"
    )

    try:
        record = json.loads(
            descriptor.read_text(encoding="utf-8")
        )
    except (OSError, ValueError):
        raise SystemExit(
            "FAIL: Descripteur pedagogique illisible"
        ) from None

    verify_training_record(record, args.version)

    print("PASS: Derogation pedagogique conforme")

    account = DELIVERY.aws(
        "sts", "get-caller-identity"
    ).get("Account", "")

    require(
        re.fullmatch(r"[0-9]{12}", account),
        "Compte AWS invalide"
    )

    repository = DELIVERY.aws(
        "ecr", "describe-repositories",
        "--registry-id", account,
        "--repository-names", "signalo"
    )

    repositories = repository.get("repositories", [])

    require(
        len(repositories) == 1
        and repositories[0].get("imageTagMutability")
        == "IMMUTABLE",
        "Immuabilite ECR non conforme"
    )

    DELIVERY.verify_ecr(
        DELIVERY.aws(
            "ecr", "describe-images",
            "--registry-id", account,
            "--repository-name", "signalo",
            "--image-ids", f"imageTag={record['tag']}"
        ),
        record,
        account
    )

    print("PASS: Image pedagogique ECR conforme")

    result = {
        "version": args.version,
        "mode": "training",
        "cluster": "signalo-eks",
        "namespace": "test",
        "security_status": "non_conforme",
        "production_eligible": False,
        "image_reference": (
            f"{account}.dkr.ecr.eu-west-3.amazonaws.com/"
            f"signalo@{record['digest']}"
        )
    }

    try:
        with output.open("x", encoding="utf-8") as file:
            json.dump(result, file, indent=2)
            file.write("\n")
    except FileExistsError:
        raise SystemExit(
            "FAIL: Le fichier de destination existe deja"
        ) from None

    output.chmod(0o600)

    print("WARNING: Image non validee pour la production")
    print("PASS: Derogation limitee au namespace test")
    print("SUCCESS: Livraison pedagogique autorisee")


if __name__ == "__main__":
    main()
