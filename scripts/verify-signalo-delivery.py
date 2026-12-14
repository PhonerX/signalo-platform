#!/usr/bin/env python3

"""Verification de l'autorisation de livraison Signalo."""

import argparse
import json
import re
import subprocess
import tempfile
import urllib.request

from pathlib import Path


REGION = "eu-west-3"
REPOSITORY = "PhonerX/signalo-platform"
ECR_REPOSITORY = "signalo"
WORKFLOW = ".github/workflows/ci-application.yml"


def require(condition, message):
    if not condition:
        raise SystemExit(f"FAIL: {message}")


def aws(*args):
    try:
        result = subprocess.run(
            [
                "aws",
                "--region", REGION,
                "--no-cli-pager",
                "--output", "json",
                *args
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=60
        )

        return json.loads(result.stdout)

    except (
        subprocess.SubprocessError,
        OSError,
        ValueError
    ):
        raise SystemExit(
            "FAIL: Requete AWS non aboutie"
        ) from None


def github(path):
    url = (
        "https://api.github.com/repos/"
        f"{REPOSITORY}/{path}"
    )

    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "signalo-cd"
        }
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=30
        ) as response:
            return json.load(response)

    except (OSError, ValueError):
        raise SystemExit(
            "FAIL: Verification GitHub non aboutie"
        ) from None


def verify_record(record, version, execution, attempt):

    expected = {
        "schema_version": 1,
        "application": "signalo",
        "version": version,
        "repository": REPOSITORY,
        "execution": execution,
        "attempt": attempt,
        "region": REGION,
        "ecr_repository": ECR_REPOSITORY
    }

    require(
        isinstance(record, dict),
        "Descripteur invalide"
    )

    require(
        set(record) == set(expected) | {
            "commit", "digest", "tag"
        },
        "Structure du descripteur inattendue"
    )

    for field, value in expected.items():
        require(
            type(record.get(field)) is type(value)
            and record[field] == value,
            f"Champ incoherent : {field}"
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

    expected_tag = (
        f"{version}-{record['commit'][:12]}-"
        f"{execution}-{attempt}"
    )

    require(
        record["tag"] == expected_tag,
        "Tag de livraison incoherent"
    )


def verify_run(run, record):

    expected = {
        "id": int(record["execution"]),
        "run_attempt": int(record["attempt"]),
        "head_sha": record["commit"],
        "head_branch": "main",
        "event": "workflow_dispatch",
        "path": WORKFLOW,
        "status": "completed",
        "conclusion": "success"
    }

    for field, value in expected.items():
        require(
            run.get(field) == value,
            f"Execution CI non conforme : {field}"
        )

    for field in ("repository", "head_repository"):
        require(
            (run.get(field) or {}).get("full_name")
            == REPOSITORY,
            "Depot GitHub non autorise"
        )


def verify_jobs(payload, record, mode="standard"):

    jobs = payload.get("jobs", [])

    require(
        len(jobs) == 1
        and payload.get("total_count") == 1,
        "Nombre de jobs CI inattendu"
    )

    job = jobs[0]

    require(
        job.get("name")
        == "Validation et construction Signalo",
        "Job CI inattendu"
    )

    require(
        job.get("conclusion") == "success"
        and job.get("status") == "completed",
        "Job CI non valide"
    )

    require(
        job.get("run_id") == int(record["execution"])
        and job.get("run_attempt") == int(record["attempt"])
        and job.get("head_sha") == record["commit"],
        "Identite du job CI incoherente"
    )

    required_steps = [
        "Recuperer le depot",
        "Analyser les secrets avec Gitleaks",
        "Authentification AWS par OIDC",
        "Recuperer et verifier les sources",
        "Extraire les sources applicatives",
        "Executer les tests unitaires",
        "Construire l'image Docker",
        "Verifier les caracteristiques de l'image",
        "Analyser les vulnerabilites de l'image",
        "Publier l'image applicative dans ECR",
        "Generer le descripteur de livraison",
        "Stocker le descripteur de livraison dans S3",
        "Enregistrer la tracabilite de la livraison",
        "Nettoyer les sources temporaires"
    ]

    require(
        mode in ("standard", "training"),
        "Mode de livraison invalide"
    )

    standard_steps = [
        "Generer le descripteur de livraison",
        "Stocker le descripteur de livraison dans S3"
    ]

    training_steps = [
        "Generer le descripteur training",
        "Stocker le descripteur training dans S3"
    ]

    available_names = [
        step.get("name")
        for step in job.get("steps", [])
    ]

    if mode == "training":

        required_steps = [
            name for name in required_steps
            if name not in standard_steps
        ]

        index = required_steps.index(
            "Enregistrer la tracabilite de la livraison"
        )

        required_steps[index:index] = training_steps

        skipped_steps = standard_steps

    else:

        # Compatibilite avec les executions CI anterieures.

        if any(
            name in available_names
            for name in training_steps
        ):
            skipped_steps = training_steps
        else:
            skipped_steps = []

    for name in skipped_steps:

        matches = [
            step for step in job.get("steps", [])
            if step.get("name") == name
        ]

        require(
            len(matches) == 1,
            f"Etape CI absente ou ambigue : {name}"
        )

        require(
            matches[0].get("status") == "completed"
            and matches[0].get("conclusion") == "skipped",
            f"Etape incompatible avec le mode : {name}"
        )

    positions = []

    for name in required_steps:

        matches = [
            step for step in job.get("steps", [])
            if step.get("name") == name
        ]

        require(
            len(matches) == 1,
            f"Etape CI absente ou ambigue : {name}"
        )

        step = matches[0]

        require(
            step.get("status") == "completed"
            and step.get("conclusion") == "success",
            f"Etape CI non validee : {name}"
        )

        positions.append(step["number"])

    require(
        positions == sorted(set(positions)),
        "Ordre des controles CI incorrect"
    )


def verify_ecr(payload, record, account):

    images = payload.get("imageDetails", [])

    require(
        len(images) == 1,
        "Image ECR absente ou ambigue"
    )

    image = images[0]

    require(
        image.get("registryId") == account,
        "Compte ECR inattendu"
    )

    require(
        image.get("repositoryName") == ECR_REPOSITORY,
        "Registre ECR inattendu"
    )

    require(
        record["tag"] in image.get("imageTags", []),
        "Tag ECR absent"
    )

    require(
        image.get("imageDigest") == record["digest"],
        "Digest ECR non conforme"
    )


def reject_duplicate_fields(pairs):

    result = {}

    for key, value in pairs:

        if key in result:

            raise ValueError(
                f"Champ JSON duplique: {key}"
            )

        result[key] = value

    return result


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--bucket", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--execution", required=True)
    parser.add_argument("--attempt", required=True)
    parser.add_argument("--output", required=True)

    parser.add_argument("--descriptor-output")

    parser.add_argument("--provenance-output")

    args = parser.parse_args()

    for value, pattern, message in (
        (
            args.bucket,
            r"signalo-ci-sources-[a-z0-9-]+",
            "Bucket CI invalide"
        ),
        (
            args.version,
            r"[0-9]+\.[0-9]+\.[0-9]+",
            "Version invalide"
        ),
        (
            args.execution,
            r"[1-9][0-9]*",
            "Execution invalide"
        ),
        (
            args.attempt,
            r"[1-9][0-9]*",
            "Tentative invalide"
        )
    ):
        require(
            re.fullmatch(pattern, value),
            message
        )

    output = Path(args.output)

    require(
        bool(args.descriptor_output)
        == bool(args.provenance_output),
        "Les deux sorties de provenance sont obligatoires"
    )

    additional_outputs = []

    if args.descriptor_output:

        additional_outputs = [
            Path(args.descriptor_output),
            Path(args.provenance_output),
        ]

        destinations = [
            output.resolve(),
            *[
                path.resolve()
                for path in additional_outputs
            ],
        ]

        require(
            len(set(destinations)) == 3,
            "Destinations de sortie identiques"
        )

        for destination in additional_outputs:

            require(
                not destination.exists()
                and not destination.is_symlink(),
                "Une sortie de provenance existe deja"
            )

            require(
                destination.parent.is_dir(),
                "Repertoire de sortie absent"
            )

    require(
        not output.exists(),
        "Le fichier de destination existe deja"
    )

    account = aws(
        "sts", "get-caller-identity"
    ).get("Account", "")

    require(
        re.fullmatch(r"[0-9]{12}", account),
        "Compte AWS invalide"
    )

    key = (
        f"validated-deliveries/{args.version}/"
        f"{args.execution}-{args.attempt}.json"
    )

    with tempfile.TemporaryDirectory() as directory:

        local = Path(directory) / "delivery.json"

        metadata = aws(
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
            descriptor_bytes = local.read_bytes()

            record = json.loads(
                descriptor_bytes.decode("utf-8"),
                object_pairs_hook=reject_duplicate_fields,
            )
        except (OSError, ValueError):
            raise SystemExit(
                "FAIL: Descripteur JSON invalide"
            ) from None

    verify_record(
        record,
        args.version,
        args.execution,
        args.attempt
    )

    print("PASS: Descripteur S3 conforme")

    run_path = (
        f"actions/runs/{args.execution}/"
        f"attempts/{args.attempt}"
    )

    verify_run(
        github(run_path),
        record
    )

    print("PASS: Execution CI reussie et conforme")

    verify_jobs(
        github(f"{run_path}/jobs?per_page=100"),
        record
    )

    print("PASS: Tous les controles CI requis sont valides")

    repository = aws(
        "ecr", "describe-repositories",
        "--registry-id", account,
        "--repository-names", ECR_REPOSITORY
    )

    repositories = repository.get("repositories", [])

    require(
        len(repositories) == 1
        and repositories[0].get("imageTagMutability")
        == "IMMUTABLE",
        "Immuabilite ECR non conforme"
    )

    print("PASS: Immuabilite du registre ECR")

    verify_ecr(
        aws(
            "ecr", "describe-images",
            "--registry-id", account,
            "--repository-name", ECR_REPOSITORY,
            "--image-ids", f"imageTag={record['tag']}"
        ),
        record,
        account
    )

    print("PASS: Digest distant ECR conforme")

    reference = (
        f"{account}.dkr.ecr.{REGION}.amazonaws.com/"
        f"{ECR_REPOSITORY}@{record['digest']}"
    )

    try:
        with output.open("x", encoding="utf-8") as file:
            file.write(reference + "\n")
    except FileExistsError:
        raise SystemExit(
            "FAIL: Le fichier de destination existe deja"
        ) from None

    output.chmod(0o600)

    if additional_outputs:

        import hashlib

        descriptor_output, provenance_output = (
            additional_outputs
        )

        provenance = {
            "schema_version": 1,
            "delivery_mode": "standard",
            "source_bucket": args.bucket,
            "source_key": key,
            "source_version_id": metadata["VersionId"],
            "descriptor_sha256": hashlib.sha256(
                descriptor_bytes
            ).hexdigest(),
            "version": record["version"],
            "application_commit": record["commit"],
            "ci_execution": record["execution"],
            "ci_attempt": record["attempt"],
            "image_digest": record["digest"],
            "image_reference": reference,
        }

        created = []

        try:

            with descriptor_output.open("xb") as file:

                created.append(descriptor_output)

                file.write(descriptor_bytes)

            descriptor_output.chmod(0o600)

            with provenance_output.open(
                "x", encoding="utf-8"
            ) as file:

                created.append(provenance_output)

                json.dump(
                    provenance,
                    file,
                    indent=2,
                    sort_keys=True,
                )

                file.write(chr(10))

            provenance_output.chmod(0o600)

        except OSError:

            for destination in created:

                destination.unlink(missing_ok=True)

            output.unlink(missing_ok=True)

            raise SystemExit(
                "FAIL: Export de provenance impossible"
            ) from None

        print("PASS: Descripteur CI verifie exporte")
        print("PASS: Version S3 et provenance exportees")

    print("PASS: Reference immuable enregistree")
    print("SUCCESS: Livraison autorisee pour la recette")


if __name__ == "__main__":
    main()
