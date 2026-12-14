"""Contrat de publication versionnee des packages."""

import base64
import re

from release_package_metadata import validate_metadata


MAX_PACKAGE_SIZE = 80 * 1024 * 1024


def require(condition, message):

    if not condition:

        raise ValueError(message)


def validate_sha256(value):

    require(
        isinstance(value, str)
        and re.fullmatch(r"[a-f0-9]{64}", value),
        "Empreinte package invalide",
    )

    return value


def checksum_base64(sha256):

    return base64.b64encode(
        bytes.fromhex(validate_sha256(sha256))
    ).decode("ascii")


def package_key(metadata, sha256):

    metadata = validate_metadata(metadata)

    sha256 = validate_sha256(sha256)

    return (
        f"releases/{metadata['version']}/"
        f"{metadata['ci_execution']}-"
        f"{metadata['ci_attempt']}/"
        f"{metadata['deployment_commit']}/"
        f"{sha256}.zip"
    )


def publication_record(
    metadata,
    bucket,
    sha256,
    size,
    response,
):

    metadata = validate_metadata(metadata)

    require(
        isinstance(bucket, str)
        and len(bucket) <= 63
        and re.fullmatch(
            r"signalo-cd-artifacts-[a-z0-9-]+",
            bucket,
        ),
        "Bucket artefacts invalide",
    )

    sha256 = validate_sha256(sha256)

    require(
        type(size) is int
        and 0 < size <= MAX_PACKAGE_SIZE,
        "Taille package invalide",
    )

    require(
        isinstance(response, dict),
        "Reponse S3 invalide",
    )

    require(
        response.get("ServerSideEncryption") == "AES256",
        "Chiffrement publication non conforme",
    )

    version_id = response.get("VersionId")

    require(
        isinstance(version_id, str)
        and 0 < len(version_id) <= 1024
        and version_id != "null"
        and all(33 <= ord(c) <= 126 for c in version_id),
        "Version publication S3 invalide",
    )

    require(
        response.get("ChecksumSHA256")
        == checksum_base64(sha256),
        "Empreinte distante S3 incoherente",
    )

    return {
        "schema_version": 1,
        "delivery_mode": "standard",
        "package_bucket": bucket,
        "package_key": package_key(metadata, sha256),
        "package_version_id": version_id,
        "package_sha256": sha256,
        "package_size": size,
        "version": metadata["version"],
        "application_commit":
            metadata["application_commit"],
        "deployment_commit":
            metadata["deployment_commit"],
        "ci_execution": metadata["ci_execution"],
        "ci_attempt": metadata["ci_attempt"],
        "image_digest": metadata["image_digest"],
    }
