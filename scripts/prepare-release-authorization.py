#!/usr/bin/env python3
"""Preparation sans publication d'une livraison Signalo."""

import argparse
import hashlib
import json
import runpy
import subprocess
import tempfile

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

PUBLISHER = ROOT / "scripts/publish-release-package.py"

LOCK = ROOT / "codebuild/release-tools.lock.json"


def prepare_request(args):

    if args.apply:

        raise ValueError(
            "Publication interdite pendant la preparation"
        )

    publisher = runpy.run_path(str(PUBLISHER))

    publisher["validate_arguments"](args)

    publisher["validate_revision"](
        args.deployment_commit
    )

    publisher["validate_remote_revision"](
        args.deployment_commit
    )

    deployment_ci = publisher["verify_revision_ci"](
        args.deployment_commit
    )

    publisher["validate_identity"](
        args.account_id,
        False,
    )

    with tempfile.TemporaryDirectory() as directory:

        package, binding, digest = publisher["prepare"](
            args,
            Path(directory),
        )

        identity = publisher["identify_package"](
            package,
            binding["metadata"],
            args.artifact_bucket,
            args.account_id,
        )

        if identity["sha256"] != digest:

            raise ValueError(
                "Package modifie apres verification"
            )

        lock_sha = hashlib.sha256(
            LOCK.read_bytes()
        ).hexdigest()

        metadata = binding["metadata"]

        authorization_fields = {
            "schema_version": 1,
            "repository": "PhonerX/signalo-platform",
            "delivery_mode": "standard",
            "version": metadata["version"],
            "application_commit":
                metadata["application_commit"],
            "deployment_commit":
                metadata["deployment_commit"],
            "ci_execution": metadata["ci_execution"],
            "ci_attempt": metadata["ci_attempt"],
            "image_digest": metadata["image_digest"],
            "package_sha256": digest,
            "tools_lock_sha256": lock_sha,
            "account_id": args.account_id,
            "artifact_bucket": args.artifact_bucket,
        }

        record = {
            "schema_version": 1,
            "mode": "preparation-only",
            "production_authorized": False,
            "deployment_ci": deployment_ci,
            "ci_provenance": binding["provenance"],
            "package": identity,
            "authorization_fields": authorization_fields,
        }

        publisher["write_record"](
            args.output,
            record,
        )

    print("PASS: Package construit et verifie")

    print("PASS: Empreinte du package conservee")

    print("PASS: Aucune publication S3")

    print("PASS: Aucune autorisation accordee")

    print("SUCCESS: Demande de revue preparee")


def main():

    parser = argparse.ArgumentParser()

    for name in (
        "account-id",
        "ci-bucket",
        "artifact-bucket",
        "version",
        "execution",
        "attempt",
        "deployment-commit",
    ):

        parser.add_argument(
            f"--{name}",
            required=True,
        )

    parser.add_argument(
        "--tools-dir",
        required=True,
        type=Path,
    )

    parser.add_argument(
        "--output",
        required=True,
        type=Path,
    )

    parser.set_defaults(apply=False)

    args = parser.parse_args()

    try:

        prepare_request(args)

    except (
        ValueError,
        OSError,
        subprocess.CalledProcessError,
        subprocess.TimeoutExpired,
    ) as error:

        raise SystemExit(
            f"FAIL: Preparation interrompue: {error}"
        ) from None


if __name__ == "__main__":

    main()
