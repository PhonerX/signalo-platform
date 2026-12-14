#!/usr/bin/env python3
"""Verification independante d'un package autorise."""

import argparse
import base64
import hashlib
import json
import runpy
import subprocess
import tempfile

from pathlib import Path

from release_authorization import (
    read_file,
    unique_object,
    verify_authorization,
)


SCRIPTS = Path(__file__).resolve().parent

MAX_PACKAGE_SIZE = 80 * 1024 * 1024


def require(condition, message):

    if not condition:

        raise ValueError(message)


def verify_release(
    package,
    record_path,
    public_key,
    fingerprint,
    lock,
    account,
    bucket,
):

    package = Path(package)

    require(
        package.is_file()
        and not package.is_symlink(),
        "Package invalide",
    )

    require(
        0 < package.stat().st_size <= MAX_PACKAGE_SIZE,
        "Taille package interdite",
    )

    # Utiliser une copie privee pour toute la verification.
    with tempfile.TemporaryDirectory() as directory:

        directory = Path(directory)

        snapshot = directory / "release.zip"

        snapshot.write_bytes(
            read_file(package, MAX_PACKAGE_SIZE)
        )

        snapshot.chmod(0o600)

        digest = hashlib.sha256(
            snapshot.read_bytes()
        ).hexdigest()

        record = json.loads(
            read_file(record_path, 65536),
            object_pairs_hook=unique_object,
        )

        require(
            type(record.get("schema_version")) is int
            and record["schema_version"] == 1,
            "Schema de publication invalide",
        )

        require(
            record.get("mode") == "published",
            "Livraison non publiee",
        )

        publication = record["publication"]

        require(
            publication["package_bucket"] == bucket,
            "Bucket publication incoherent",
        )

        require(
            publication["package_sha256"] == digest,
            "Empreinte publication incoherente",
        )

        require(
            publication["package_size"]
            == snapshot.stat().st_size,
            "Taille publication incoherente",
        )

        signed = record["release_authorization"]

        document_path = (
            directory / "authorization.json"
        )

        signature_path = (
            directory / "authorization.sig"
        )

        document_path.write_bytes(
            base64.b64decode(
                signed["signed_document_base64"],
                validate=True,
            )
        )

        signature_path.write_bytes(
            base64.b64decode(
                signed["signature_base64"],
                validate=True,
            )
        )

        document = json.loads(
            read_file(document_path, 16384),
            object_pairs_hook=unique_object,
        )

        expected = {
            name: document[name]
            for name in (
                "version",
                "application_commit",
                "deployment_commit",
                "ci_execution",
                "ci_attempt",
                "image_digest",
            )
        }

        expected.update({
            "account_id": account,
            "artifact_bucket": bucket,
            "package_sha256": digest,
        })

        authorization = verify_authorization(
            document_path,
            signature_path,
            public_key,
            fingerprint,
            expected,
            lock,
        )

        require(
            authorization == signed,
            "Preuve cryptographique incoherente",
        )

        verifier = runpy.run_path(
            str(SCRIPTS / "verify-release-package.py")
        )

        metadata = verifier["verify"](
            snapshot,
            digest,
            expected["deployment_commit"],
            lock,
        )

        require(
            metadata == record["metadata"],
            "Metadonnees publication incoherentes",
        )

        for name in (
            "version",
            "application_commit",
            "deployment_commit",
            "ci_execution",
            "ci_attempt",
            "image_digest",
        ):

            require(
                metadata[name] == document[name],
                f"Package non autorise: {name}",
            )

        from release_publication import package_key

        require(
            publication["package_key"]
            == package_key(metadata, digest),
            "Cle S3 de publication incoherente",
        )

        version_id = publication["package_version_id"]

        require(
            isinstance(version_id, str)
            and 0 < len(version_id) <= 1024
            and version_id != "null",
            "Version S3 invalide",
        )

        return {
            "schema_version": 1,
            "package_sha256": digest,
            "package_bucket": bucket,
            "package_key":
                publication["package_key"],
            "package_version_id": version_id,
            "deployment_commit":
                metadata["deployment_commit"],
            "application_commit":
                metadata["application_commit"],
            "image_digest":
                metadata["image_digest"],
            "authorization_sha256":
                authorization["authorization_sha256"],
            "authority_fingerprint":
                authorization["authority_fingerprint"],
        }


def main():

    parser = argparse.ArgumentParser()

    for name in (
        "package",
        "record",
        "public-key",
        "tools-lock",
    ):

        parser.add_argument(
            f"--{name}",
            type=Path,
            required=True,
        )

    for name in (
        "authority-fingerprint",
        "account-id",
        "artifact-bucket",
    ):

        parser.add_argument(
            f"--{name}",
            required=True,
        )

    args = parser.parse_args()

    try:

        result = verify_release(
            args.package,
            args.record,
            args.public_key,
            args.authority_fingerprint,
            args.tools_lock,
            args.account_id,
            args.artifact_bucket,
        )

    except (
        ValueError,
        KeyError,
        TypeError,
        OSError,
        subprocess.SubprocessError,
    ) as error:

        raise SystemExit(
            f"FAIL: Livraison non autorisee: {error}"
        ) from None

    print(json.dumps(result, indent=2))

    print("SUCCESS: Package autorise et verifie")


if __name__ == "__main__":

    main()
