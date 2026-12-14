"""Conservation versionnee des preuves de publication."""

import base64
import hashlib
import json
import re
import tempfile

from pathlib import Path

from release_s3_transport import aws


def require(condition, message):

    if not condition:

        raise ValueError(message)


def store_publication(record, account, client=aws):

    require(
        record.get("mode") == "published",
        "Publication non confirmee",
    )

    publication = record["publication"]

    bucket = publication["package_bucket"]

    package_key = publication["package_key"]

    package_sha = publication["package_sha256"]

    package_size = publication["package_size"]

    package_version = publication["package_version_id"]

    require(
        isinstance(account, str)
        and re.fullmatch(r"[0-9]{12}", account),
        "Compte AWS invalide",
    )

    require(
        isinstance(bucket, str)
        and bucket.startswith("signalo-cd-artifacts-"),
        "Bucket de publication interdit",
    )

    require(
        isinstance(package_sha, str)
        and re.fullmatch(r"[a-f0-9]{64}", package_sha),
        "Empreinte package invalide",
    )

    require(
        type(package_size) is int
        and 0 < package_size <= 80 * 1024 * 1024,
        "Taille package invalide",
    )

    require(
        isinstance(package_version, str)
        and 0 < len(package_version) <= 1024
        and package_version != "null",
        "Version S3 du package invalide",
    )

    require(
        isinstance(package_key, str)
        and package_key.startswith("releases/")
        and package_key.endswith(
            "/" + package_sha + ".zip"
        ),
        "Cle package invalide",
    )

    key = package_key[:-4] + ".publication.json"

    content = (
        json.dumps(
            record,
            sort_keys=True,
            indent=2,
            allow_nan=False,
        )
        + chr(10)
    ).encode("utf-8")

    require(
        0 < len(content) <= 65536,
        "Taille de preuve invalide",
    )

    digest = hashlib.sha256(content)

    sha = digest.hexdigest()

    checksum = base64.b64encode(
        digest.digest()
    ).decode("ascii")

    with tempfile.TemporaryDirectory() as directory:

        local = Path(directory) / "publication.json"

        local.write_bytes(content)

        local.chmod(0o600)

        response = client(
            "s3api", "put-object",
            "--bucket", bucket,
            "--expected-bucket-owner", account,
            "--key", key,
            "--body", str(local),
            "--if-none-match", "*",
            "--server-side-encryption", "AES256",
            "--content-type", "application/json",
            "--checksum-algorithm", "SHA256",
            "--checksum-sha256", checksum,
        )

        version = response.get("VersionId")

        require(
            isinstance(version, str)
            and 0 < len(version) <= 1024
            and version != "null",
            "Version de preuve invalide",
        )

        require(
            response.get("ServerSideEncryption")
            == "AES256",
            "Chiffrement de preuve invalide",
        )

        require(
            response.get("ChecksumSHA256")
            == checksum,
            "Checksum de preuve invalide",
        )

        downloaded = (
            Path(directory) / "downloaded.json"
        )

        remote = client(
            "s3api", "get-object",
            "--bucket", bucket,
            "--expected-bucket-owner", account,
            "--key", key,
            "--version-id", version,
            "--checksum-mode", "ENABLED",
            str(downloaded),
        )

        require(
            remote.get("VersionId") == version
            and remote.get("ServerSideEncryption")
                == "AES256"
            and remote.get("ContentType")
                == "application/json"
            and remote.get("ContentLength")
                == len(content)
            and remote.get("ChecksumSHA256")
                == checksum,
            "Metadonnees de preuve incoherentes",
        )

        require(
            downloaded.read_bytes() == content,
            "Contenu distant de preuve incoherent",
        )

    print("PASS: Preuve de publication conservee")

    return {
        "bucket": bucket,
        "key": key,
        "version_id": version,
        "sha256": sha,
        "size": len(content),
    }
