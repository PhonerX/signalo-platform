"""Transport S3 controle des packages de livraison."""

import hashlib
import json
import re
import subprocess
import tempfile

from pathlib import Path

from release_package_metadata import validate_metadata

from release_publication import (
    MAX_PACKAGE_SIZE,
    checksum_base64,
    package_key,
    publication_record,
)


REGION = "eu-west-3"


def require(condition, message):

    if not condition:

        raise ValueError(message)


def aws(*arguments):

    result = subprocess.run(
        [
            "aws",
            "--region", REGION,
            "--no-cli-pager",
            "--output", "json",
            *arguments,
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=180,
    )

    return json.loads(result.stdout)


def identify_package(
    package,
    metadata,
    bucket,
    account,
):

    package = Path(package)

    metadata = validate_metadata(metadata)

    require(
        isinstance(account, str)
        and re.fullmatch(r"[0-9]{12}", account),
        "Compte AWS invalide",
    )

    require(
        isinstance(bucket, str)
        and len(bucket) <= 63
        and re.fullmatch(
            r"signalo-cd-artifacts-[a-z0-9-]+",
            bucket,
        ),
        "Bucket artefacts invalide",
    )

    require(
        package.is_file()
        and not package.is_symlink(),
        "Package local invalide",
    )

    size = package.stat().st_size

    require(
        0 < size <= MAX_PACKAGE_SIZE,
        "Taille package invalide",
    )

    content = package.read_bytes()

    require(
        len(content) == size,
        "Taille package modifiee",
    )

    sha = hashlib.sha256(content).hexdigest()

    return {
        "bucket": bucket,
        "key": package_key(metadata, sha),
        "account": account,
        "sha256": sha,
        "size": size,
    }


def upload_package(
    package,
    metadata,
    bucket,
    account,
    expected_sha256,
    client=aws,
):

    identity = identify_package(
        package,
        metadata,
        bucket,
        account,
    )

    require(
        identity["sha256"] == expected_sha256,
        "Package modifie avant publication",
    )

    caller = client(
        "sts", "get-caller-identity"
    )

    require(
        caller.get("Account") == account,
        "Compte AWS de publication incoherent",
    )

    response = client(
        "s3api", "put-object",
        "--bucket", identity["bucket"],
        "--expected-bucket-owner", account,
        "--key", identity["key"],
        "--body", str(Path(package).resolve()),
        "--if-none-match", "*",
        "--server-side-encryption", "AES256",
        "--content-type", "application/zip",
        "--checksum-algorithm", "SHA256",
        "--checksum-sha256",
        checksum_base64(identity["sha256"]),
    )

    record = publication_record(
        metadata,
        bucket,
        identity["sha256"],
        identity["size"],
        response,
    )

    with tempfile.TemporaryDirectory() as directory:

        downloaded = Path(directory) / "package.zip"

        remote = client(
            "s3api", "get-object",
            "--bucket", record["package_bucket"],
            "--expected-bucket-owner", account,
            "--key", record["package_key"],
            "--version-id", record["package_version_id"],
            "--checksum-mode", "ENABLED",
            str(downloaded),
        )

        require(
            remote.get("VersionId")
            == record["package_version_id"],
            "Version distante S3 incoherente",
        )

        require(
            remote.get("ServerSideEncryption")
            == "AES256",
            "Chiffrement distant non conforme",
        )

        require(
            remote.get("ContentType")
            == "application/zip",
            "Type distant non conforme",
        )

        require(
            remote.get("ContentLength")
            == identity["size"],
            "Taille distante incoherente",
        )

        require(
            remote.get("ChecksumSHA256")
            == checksum_base64(identity["sha256"]),
            "Checksum distant incoherent",
        )

        require(
            downloaded.is_file()
            and downloaded.stat().st_size
            == identity["size"],
            "Taille du package relu incoherente",
        )

        actual = hashlib.sha256(
            downloaded.read_bytes()
        ).hexdigest()

        require(
            actual == identity["sha256"],
            "Empreinte du package relu incoherente",
        )

    print("PASS: Ecriture S3 conditionnelle")
    print("PASS: Version S3 conservee")
    print("PASS: Chiffrement AES256 conforme")
    print("PASS: Checksum SHA256 distant conforme")
    print("PASS: Relecture de la version exacte conforme")

    return record
