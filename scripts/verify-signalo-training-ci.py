#!/usr/bin/env python3

"""Autorisation des livraisons CI training."""

import argparse
import importlib.util
import json
import re
import sys
import tempfile

from pathlib import Path


sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent

spec = importlib.util.spec_from_file_location(
    "delivery",
    ROOT / "verify-signalo-delivery.py"
)

delivery = importlib.util.module_from_spec(spec)

spec.loader.exec_module(delivery)

require = delivery.require


def verify_record(record, version, execution, attempt):

    require(
        isinstance(record, dict),
        "Descripteur training invalide"
    )

    expected = {
        "schema_version": 1,
        "application": "signalo",
        "version": version,
        "region": delivery.REGION,
        "ecr_repository": delivery.ECR_REPOSITORY,
        "github_repository": delivery.REPOSITORY,
        "execution": execution,
        "attempt": attempt,
        "mode": "training",
        "cluster": "signalo-eks",
        "namespace": "test",
        "production_eligible": False
    }

    require(
        set(record) == set(expected) | {
            "commit",
            "digest",
            "tag",
            "scan_status",
            "security_status"
        },
        "Structure du descripteur training inattendue"
    )

    for field, value in expected.items():

        require(
            type(record.get(field)) is type(value)
            and record[field] == value,
            f"Champ incoherent : {field}"
        )

    status = record["scan_status"]

    require(
        type(status) is int
        and status in (0, 42),
        "Resultat Trivy invalide"
    )

    expected_security = (
        "non_conforme"
        if status == 42
        else "conforme"
    )

    require(
        record["security_status"] == expected_security,
        "Statut de securite incoherent"
    )

    for field, pattern in (
        ("commit", r"[a-f0-9]{40}"),
        ("digest", r"sha256:[a-f0-9]{64}")
    ):

        require(
            isinstance(record[field], str)
            and re.fullmatch(pattern, record[field]),
            f"Champ invalide : {field}"
        )

    tag = (
        f"{version}-training-"
        f"{record['commit'][:12]}-"
        f"{execution}-{attempt}"
    )

    require(
        record["tag"] == tag
        and len(tag) <= 128,
        "Tag training incoherent"
    )


def main():

    parser = argparse.ArgumentParser()

    for argument in (
        "bucket",
        "version",
        "execution",
        "attempt",
        "namespace",
        "output"
    ):

        parser.add_argument(
            f"--{argument}",
            required=True
        )

    parser.add_argument(
        "--accept-training-exception",
        action="store_true"
    )

    args = parser.parse_args()

    require(
        args.accept_training_exception,
        "Derogation training obligatoire"
    )

    require(
        args.namespace == "test",
        "Namespace non autorise"
    )

    for value, pattern in (
        (
            args.bucket,
            r"signalo-ci-sources-[a-z0-9-]+"
        ),
        (
            args.version,
            r"[0-9]+\.[0-9]+\.[0-9]+"
        ),
        (
            args.execution,
            r"[1-9][0-9]*"
        ),
        (
            args.attempt,
            r"[1-9][0-9]*"
        )
    ):

        require(
            re.fullmatch(pattern, value),
            "Parametre de livraison invalide"
        )

    output = Path(args.output)

    require(
        not output.exists(),
        "Le fichier de destination existe deja"
    )

    account = delivery.aws(
        "sts", "get-caller-identity"
    ).get("Account", "")

    require(
        re.fullmatch(r"[0-9]{12}", account),
        "Compte AWS invalide"
    )

    key = (
        f"training-deliveries/{args.version}/"
        f"{args.execution}-{args.attempt}.json"
    )

    with tempfile.TemporaryDirectory() as directory:

        local = Path(directory) / "delivery.json"

        metadata = delivery.aws(
            "s3api", "get-object",
            "--bucket", args.bucket,
            "--expected-bucket-owner", account,
            "--key", key,
            str(local)
        )

        require(
            metadata.get("ServerSideEncryption")
            == "AES256",
            "Chiffrement S3 non conforme"
        )

        require(
            metadata.get("VersionId") not in
            (None, "", "null"),
            "Version S3 absente"
        )

        require(
            metadata.get("ContentType")
            == "application/json",
            "Type du descripteur inattendu"
        )

        require(
            local.stat().st_size <= 16384,
            "Descripteur trop volumineux"
        )

        try:

            record = json.loads(
                local.read_text(encoding="utf-8")
            )

        except (OSError, ValueError):

            raise SystemExit(
                "FAIL: Descripteur training invalide"
            ) from None

    verify_record(
        record,
        args.version,
        args.execution,
        args.attempt
    )

    print("PASS: Descripteur training conforme")

    run_path = (
        f"actions/runs/{args.execution}/"
        f"attempts/{args.attempt}"
    )

    delivery.verify_run(
        delivery.github(run_path),
        record
    )

    delivery.verify_jobs(
        delivery.github(
            f"{run_path}/jobs?per_page=100"
        ),
        record,
        mode="training"
    )

    print("PASS: Execution CI training validee")

    repository = delivery.aws(
        "ecr", "describe-repositories",
        "--registry-id", account,
        "--repository-names",
        delivery.ECR_REPOSITORY
    )

    repositories = repository.get("repositories", [])

    require(
        len(repositories) == 1
        and repositories[0].get("imageTagMutability")
        == "IMMUTABLE",
        "Immuabilite ECR non conforme"
    )

    delivery.verify_ecr(
        delivery.aws(
            "ecr", "describe-images",
            "--registry-id", account,
            "--repository-name",
            delivery.ECR_REPOSITORY,
            "--image-ids",
            f"imageTag={record['tag']}"
        ),
        record,
        account
    )

    print("PASS: Digest distant ECR conforme")

    reference = (
        f"{account}.dkr.ecr."
        f"{delivery.REGION}.amazonaws.com/"
        f"{delivery.ECR_REPOSITORY}@{record['digest']}"
    )

    result = {
        "version": record["version"],
        "mode": "training",
        "cluster": "signalo-eks",
        "namespace": "test",
        "security_status": record["security_status"],
        "production_eligible": False,
        "image_reference": reference
    }

    with output.open("x", encoding="utf-8") as file:

        output.chmod(0o600)

        json.dump(result, file, indent=2)

        file.write("\n")

    print("WARNING: Livraison pedagogique training")
    print("WARNING: Promotion en production interdite")
    print("SUCCESS: Livraison training autorisee")


if __name__ == "__main__":
    main()
