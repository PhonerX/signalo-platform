"""Liaison entre provenance CI et package de livraison."""

import hashlib
import json
import re

from pathlib import Path

from release_package_metadata import (
    from_ci_descriptor,
    unique_object,
    validate_metadata,
)


PROVENANCE_FIELDS = frozenset({
    "schema_version",
    "delivery_mode",
    "source_bucket",
    "source_key",
    "source_version_id",
    "descriptor_sha256",
    "version",
    "application_commit",
    "ci_execution",
    "ci_attempt",
    "image_digest",
    "image_reference",
})


def require(condition, message):

    if not condition:

        raise ValueError(message)


def read_json(path):

    path = Path(path)

    require(
        path.is_file() and not path.is_symlink(),
        "Fichier JSON invalide",
    )

    require(
        0 < path.stat().st_size <= 16384,
        "Taille JSON invalide",
    )

    raw = path.read_bytes()

    require(
        0 < len(raw) <= 16384,
        "Taille JSON invalide",
    )

    data = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=unique_object,
    )

    require(
        isinstance(data, dict),
        "Objet JSON invalide",
    )

    return raw, data


def bind(
    descriptor_path,
    provenance_path,
    package_metadata,
    expected_account,
    expected_bucket,
    expected_commit,
):

    require(
        isinstance(expected_account, str)
        and re.fullmatch(r"[0-9]{12}", expected_account),
        "Compte AWS attendu invalide",
    )

    require(
        isinstance(expected_bucket, str)
        and len(expected_bucket) <= 63
        and re.fullmatch(
            r"signalo-ci-sources-[a-z0-9-]+",
            expected_bucket,
        ),
        "Bucket CI attendu invalide",
    )

    raw, descriptor = read_json(descriptor_path)

    _, provenance = read_json(provenance_path)

    require(
        set(provenance) == PROVENANCE_FIELDS,
        "Inventaire provenance non conforme",
    )

    require(
        type(provenance["schema_version"]) is int
        and provenance["schema_version"] == 1,
        "Schema provenance invalide",
    )

    require(
        provenance["delivery_mode"] == "standard",
        "Mode provenance interdit",
    )

    require(
        provenance["source_bucket"] == expected_bucket,
        "Bucket provenance incoherent",
    )

    version_id = provenance["source_version_id"]

    require(
        isinstance(version_id, str)
        and 0 < len(version_id) <= 1024
        and version_id != "null"
        and all(33 <= ord(c) <= 126 for c in version_id),
        "Version S3 provenance invalide",
    )

    require(
        provenance["descriptor_sha256"]
        == hashlib.sha256(raw).hexdigest(),
        "Empreinte du descripteur incoherente",
    )

    expected_metadata = from_ci_descriptor(
        descriptor,
        expected_commit,
    )

    actual_metadata = validate_metadata(
        package_metadata
    )

    require(
        actual_metadata == expected_metadata,
        "Metadonnees package incoherentes",
    )

    mapping = {
        "version": "version",
        "application_commit": "application_commit",
        "ci_execution": "ci_execution",
        "ci_attempt": "ci_attempt",
        "image_digest": "image_digest",
    }

    for field, metadata_field in mapping.items():

        require(
            provenance[field]
            == expected_metadata[metadata_field],
            f"Provenance incoherente: {field}",
        )

    expected_key = (
        f"validated-deliveries/"
        f"{expected_metadata['version']}/"
        f"{expected_metadata['ci_execution']}-"
        f"{expected_metadata['ci_attempt']}.json"
    )

    require(
        provenance["source_key"] == expected_key,
        "Cle S3 provenance incoherente",
    )

    expected_reference = (
        f"{expected_account}.dkr.ecr.eu-west-3."
        f"amazonaws.com/signalo@"
        f"{expected_metadata['image_digest']}"
    )

    require(
        provenance["image_reference"]
        == expected_reference,
        "Reference ECR provenance incoherente",
    )

    return {
        "metadata": expected_metadata,
        "provenance": dict(provenance),
    }
