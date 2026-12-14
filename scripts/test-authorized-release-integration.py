#!/usr/bin/env python3
"""Integration cryptographique des packages de livraison.

Les donnees CI et S3 sont synthetiques.
Les packages et signatures sont reels.
Aucune publication AWS.
"""

import copy
import hashlib
import json
import os
import runpy
import subprocess
import sys
import tempfile

from datetime import datetime, timedelta, timezone
from pathlib import Path

from release_authorization import verify_authorization
from release_publication import (
    checksum_base64,
    publication_record,
)


ROOT = Path(__file__).resolve().parents[1]

SCRIPTS = ROOT / "scripts"

LOCK = ROOT / "codebuild/release-tools.lock.json"

TOOLS = Path(os.environ["SIGNALO_TEST_TOOLS"])

ACCOUNT = "123456789012"

BUCKET = "signalo-cd-artifacts-validation"


def require(condition, message):

    if not condition:

        raise ValueError(message)


def command(*arguments):

    subprocess.run(
        list(map(str, arguments)),
        check=True,
        timeout=300,
        cwd=ROOT,
    )


def sha(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def write_json(path, data):

    path.write_text(
        json.dumps(
            data,
            sort_keys=True,
            indent=2,
        ) + chr(10)
    )

    path.chmod(0o600)


def expect_rejection(name, function):

    try:

        function()

    except (
        ValueError,
        KeyError,
        TypeError,
        OSError,
    ) as error:

        print(f"PASS: {name}: {error}")

        return

    raise AssertionError(
        f"Controle non bloque: {name}"
    )


def main():

    commit = subprocess.check_output(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
        text=True,
    ).strip()

    app_commit = "a" * 40

    descriptor = {
        "schema_version": 1,
        "application": "signalo",
        "version": "1.1.0",
        "repository": "PhonerX/signalo-platform",
        "commit": app_commit,
        "execution": "123456",
        "attempt": "1",
        "region": "eu-west-3",
        "ecr_repository": "signalo",
        "tag": "1.1.0-" + app_commit[:12] + "-123456-1",
        "digest": "sha256:" + "b" * 64,
    }

    print("NOTICE: Descripteur CI synthetique")
    print("NOTICE: Aucune livraison operationnelle")
    print(f"Revision de deploiement: {commit}")

    builder = SCRIPTS / "build-release-package.py"

    verifier = runpy.run_path(
        str(SCRIPTS / "verify-release-package.py")
    )["verify"]

    independent = runpy.run_path(
        str(SCRIPTS / "verify-authorized-release.py")
    )["verify_release"]

    with tempfile.TemporaryDirectory(
        prefix="signalo-integration-"
    ) as directory:

        directory = Path(directory)

        descriptor_path = directory / "descriptor.json"

        package = directory / "release.zip"

        duplicate = directory / "release-repeat.zip"

        private = directory / "validation-private.pem"

        public = directory / "validation-public.pem"

        document_path = directory / "authorization.json"

        signature = directory / "authorization.sig"

        record_path = directory / "publication.json"

        write_json(descriptor_path, descriptor)

        print("=== T01 Construction reelle du package ===")

        for output in (package, duplicate):

            command(
                sys.executable,
                builder,
                "--descriptor", descriptor_path,
                "--deployment-commit", commit,
                "--tools-dir", TOOLS,
                "--tools-lock", LOCK,
                "--output", output,
            )

        digest = sha(package)

        require(
            digest == sha(duplicate),
            "Construction non deterministe",
        )

        print(f"Package SHA256: {digest}")
        print(f"Taille: {package.stat().st_size} octets")
        print("PASS: Deux constructions identiques")

        duplicate.unlink()

        print("=== T02 Verification reelle du package ===")

        metadata = verifier(
            package,
            digest,
            commit,
            LOCK,
        )

        require(
            metadata["application_commit"] == app_commit
            and metadata["deployment_commit"] == commit
            and metadata["image_digest"]
                == descriptor["digest"],
            "Metadonnees package incoherentes",
        )

        print("PASS: Package et dependances verifies")

        print("=== T03 Autorisation cryptographique ===")

        command(
            "openssl", "genpkey",
            "-algorithm", "ED25519",
            "-out", private,
        )

        command(
            "openssl", "pkey",
            "-in", private,
            "-pubout",
            "-out", public,
        )

        fingerprint = sha(public)

        expected = {
            field: metadata[field]
            for field in (
                "version",
                "application_commit",
                "deployment_commit",
                "ci_execution",
                "ci_attempt",
                "image_digest",
            )
        }

        expected.update({
            "package_sha256": digest,
            "account_id": ACCOUNT,
            "artifact_bucket": BUCKET,
        })

        now = datetime.now(timezone.utc)

        document = {
            **expected,
            "schema_version": 1,
            "repository": "PhonerX/signalo-platform",
            "delivery_mode": "standard",
            "tools_lock_sha256": sha(LOCK),
            "issued_at": now.strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            ),
            "expires_at": (
                now + timedelta(hours=1)
            ).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }

        def sign(data):

            write_json(document_path, data)

            command(
                "openssl", "pkeyutl",
                "-sign", "-rawin",
                "-inkey", private,
                "-in", document_path,
                "-out", signature,
            )

            return verify_authorization(
                document_path,
                signature,
                public,
                fingerprint,
                expected,
                LOCK,
            )

        signed = sign(document)

        print("PASS: Autorisation signee verifiee")

        print("=== T04 Verification independante ===")

        publication = publication_record(
            metadata,
            BUCKET,
            digest,
            package.stat().st_size,
            {
                "VersionId": "synthetic-validation-version",
                "ServerSideEncryption": "AES256",
                "ChecksumSHA256":
                    checksum_base64(digest),
            },
        )

        record = {
            "schema_version": 1,
            "mode": "published",
            "metadata": metadata,
            "publication": publication,
            "release_authorization": signed,
        }

        # Cette preuve simule le transport S3 uniquement.
        # Elle ne constitue pas une publication AWS.

        write_json(record_path, record)

        def verify(
            package_path=package,
            key_fingerprint=fingerprint,
            lock=LOCK,
            bucket=BUCKET,
        ):

            return independent(
                package_path,
                record_path,
                public,
                key_fingerprint,
                lock,
                ACCOUNT,
                bucket,
            )

        result = verify()

        require(
            result["package_sha256"] == digest
            and result["deployment_commit"] == commit
            and result["image_digest"]
                == descriptor["digest"],
            "Resultat independant incoherent",
        )

        print("PASS: Package autorise independamment")

        print("=== T05 Substitution du package ===")

        altered = directory / "altered.zip"

        altered.write_bytes(
            package.read_bytes() + b"unauthorized"
        )

        changed = copy.deepcopy(record)

        changed["publication"]["package_sha256"] = sha(
            altered
        )

        changed["publication"]["package_size"] = (
            altered.stat().st_size
        )

        write_json(record_path, changed)

        expect_rejection(
            "Package substitue",
            lambda: verify(package_path=altered),
        )

        altered.unlink()

        print("=== T06 Modification des metadonnees ===")

        changed = copy.deepcopy(record)

        changed["metadata"]["image_digest"] = (
            "sha256:" + "c" * 64
        )

        write_json(record_path, changed)

        expect_rejection(
            "Metadonnees falsifiees",
            verify,
        )

        print("=== T07 Autorite incorrecte ===")

        write_json(record_path, record)

        expect_rejection(
            "Empreinte autorite incorrecte",
            lambda: verify(
                key_fingerprint="f" * 64
            ),
        )

        print("=== T08 Verrou dependances modifie ===")

        modified_lock = directory / "modified-lock.json"

        modified_lock.write_bytes(
            LOCK.read_bytes() + b" "
        )

        expect_rejection(
            "Verrou dependances modifie",
            lambda: verify(lock=modified_lock),
        )

        print("=== T09 Destination non autorisee ===")

        expect_rejection(
            "Bucket non autorise",
            lambda: verify(
                bucket="signalo-cd-artifacts-other"
            ),
        )

        print("=== T10 Preuve non publiee ===")

        changed = copy.deepcopy(record)

        changed["mode"] = "dry-run"

        write_json(record_path, changed)

        expect_rejection(
            "Simulation non eligible",
            verify,
        )

        write_json(record_path, record)

        require(
            verify()["package_sha256"] == digest,
            "Validation finale incoherente",
        )

        print("PASS: Verification finale conforme")

    print("SUCCESS: 10/10 controles integration")
    print("SUCCESS: Aucune mutation AWS")
    print("SUCCESS: Cles de validation supprimees")


if __name__ == "__main__":

    main()
