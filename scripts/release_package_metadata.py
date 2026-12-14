"""Contrat de metadonnees des packages de livraison Signalo."""

import json
import re
from pathlib import Path


FIELDS = {
    "schema_version",
    "application",
    "delivery_mode",
    "version",
    "repository",
    "application_commit",
    "deployment_commit",
    "ci_execution",
    "ci_attempt",
    "region",
    "ecr_repository",
    "image_tag",
    "image_digest",
}


def require(condition, message):

    if not condition:

        raise ValueError(message)


def pattern(value, expression, field):

    require(
        isinstance(value, str)
        and re.fullmatch(expression, value) is not None,
        f"Champ invalide: {field}",
    )


def unique_object(pairs):

    result = {}

    for key, value in pairs:

        require(
            key not in result,
            f"Champ JSON duplique: {key}",
        )

        result[key] = value

    return result


def validate_metadata(data):

    require(
        isinstance(data, dict),
        "Metadonnees invalides",
    )

    require(
        set(data) == FIELDS,
        "Inventaire des champs non conforme",
    )

    require(
        type(data["schema_version"]) is int
        and data["schema_version"] == 1,
        "Version du schema invalide",
    )

    expected = {
        "application": "signalo",
        "delivery_mode": "standard",
        "repository": "PhonerX/signalo-platform",
        "region": "eu-west-3",
        "ecr_repository": "signalo",
    }

    for field, value in expected.items():

        require(
            data[field] == value,
            f"Champ non autorise: {field}",
        )

    expressions = {
        "version": r"[0-9]+\.[0-9]+\.[0-9]+",
        "application_commit": r"[a-f0-9]{40}",
        "deployment_commit": r"[a-f0-9]{40}",
        "ci_execution": r"[1-9][0-9]*",
        "ci_attempt": r"[1-9][0-9]*",
        "image_digest": r"sha256:[a-f0-9]{64}",
    }

    for field, expression in expressions.items():

        pattern(data[field], expression, field)

    expected_tag = (
        f"{data['version']}-"
        f"{data['application_commit'][:12]}-"
        f"{data['ci_execution']}-"
        f"{data['ci_attempt']}"
    )

    require(
        data["image_tag"] == expected_tag,
        "Tag image incoherent",
    )

    return dict(data)


def read_metadata(path):

    path = Path(path)

    require(
        path.is_file()
        and not path.is_symlink(),
        "Fichier de metadonnees invalide",
    )

    require(
        0 < path.stat().st_size <= 16384,
        "Taille des metadonnees invalide",
    )

    data = json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=unique_object,
    )

    return validate_metadata(data)


def from_ci_descriptor(descriptor, deployment_commit):

    fields = {
        "schema_version",
        "application",
        "version",
        "repository",
        "commit",
        "execution",
        "attempt",
        "region",
        "ecr_repository",
        "tag",
        "digest",
    }

    require(
        isinstance(descriptor, dict)
        and set(descriptor) == fields,
        "Descripteur CI standard non conforme",
    )

    require(
        type(descriptor["schema_version"]) is int
        and descriptor["schema_version"] == 1,
        "Schema CI invalide",
    )

    return validate_metadata({
        "schema_version": 1,
        "application": descriptor["application"],
        "delivery_mode": "standard",
        "version": descriptor["version"],
        "repository": descriptor["repository"],
        "application_commit": descriptor["commit"],
        "deployment_commit": deployment_commit,
        "ci_execution": descriptor["execution"],
        "ci_attempt": descriptor["attempt"],
        "region": descriptor["region"],
        "ecr_repository": descriptor["ecr_repository"],
        "image_tag": descriptor["tag"],
        "image_digest": descriptor["digest"],
    })


def canonical_metadata(data):

    return (
        json.dumps(
            validate_metadata(data),
            sort_keys=True,
            indent=2,
            ensure_ascii=True,
        ) + "\n"
    ).encode("utf-8")
