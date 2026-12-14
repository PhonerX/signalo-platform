#!/usr/bin/env python3
"""Orchestrateur de publication des packages Signalo."""

import argparse
import json
import re
import runpy
import subprocess
import sys
import tempfile

from pathlib import Path

from release_package_binding import bind
from release_authorization import (
    read_file,
    verify_authorization,
)
from release_publication_evidence import store_publication

from release_revision_ci import (
    verify_deployment_ci as verify_revision_ci,
)

from release_s3_transport import (
    aws,
    identify_package,
    upload_package,
)


ROOT = Path(__file__).resolve().parents[1]

SCRIPTS = ROOT / "scripts"

LOCK = ROOT / "codebuild/release-tools.lock.json"

TRUST = (
    Path.home()
    / ".config/signalo/release-trust"
)


def require(condition, message):

    if not condition:

        raise ValueError(message)


def git(*arguments):

    return subprocess.check_output(
        ["git", "-C", str(ROOT), *arguments],
        timeout=60,
    )


def validate_revision(commit):

    require(
        re.fullmatch(r"[a-f0-9]{40}", commit),
        "Commit de deploiement invalide",
    )

    require(
        git("rev-parse", "HEAD").decode().strip()
        == commit,
        "Commit local non autorise",
    )

    require(
        git(
            "branch", "--show-current"
        ).decode().strip() == "main",
        "Branche locale non autorisee",
    )

    require(
        not git(
            "status",
            "--porcelain",
            "--untracked-files=all",
        ).strip(),
        "Depot de travail non propre",
    )

    require(
        git(
            "rev-parse", "origin/main"
        ).decode().strip() == commit,
        "Commit distant non concordant",
    )


def validate_remote_revision(commit):

    expected_repository = (
        "https://github.com/PhonerX/signalo-platform.git"
    )

    result = subprocess.check_output(
        [
            "git",
            "ls-remote",
            "--exit-code",
            expected_repository,
            "refs/heads/main",
        ],
        timeout=60,
    ).decode().splitlines()

    require(
        len(result) == 1,
        "Reference distante GitHub invalide",
    )

    fields = result[0].split()

    require(
        len(fields) == 2
        and fields[1] == "refs/heads/main"
        and fields[0] == commit,
        "Commit distant GitHub non autorise",
    )

    print("PASS: Revision distante GitHub conforme")


def execute(script, *arguments):

    subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / script),
            *map(str, arguments),
        ],
        check=True,
        timeout=300,
        cwd=ROOT,
    )


def validate_arguments(args):

    expressions = (
        (
            args.account_id,
            r"[0-9]{12}",
            "Compte AWS invalide",
        ),
        (
            args.version,
            r"[0-9]+\.[0-9]+\.[0-9]+",
            "Version invalide",
        ),
        (
            args.execution,
            r"[1-9][0-9]*",
            "Execution CI invalide",
        ),
        (
            args.attempt,
            r"[1-9][0-9]*",
            "Tentative CI invalide",
        ),
        (
            args.ci_bucket,
            r"signalo-ci-sources-[a-z0-9-]+",
            "Bucket CI invalide",
        ),
        (
            args.artifact_bucket,
            r"signalo-cd-artifacts-[a-z0-9-]+",
            "Bucket artefacts invalide",
        ),
    )

    for value, expression, message in expressions:

        require(
            re.fullmatch(expression, value),
            message,
        )

    require(
        len(args.ci_bucket) <= 63
        and len(args.artifact_bucket) <= 63,
        "Nom de bucket trop long",
    )

    require(
        args.output.parent.is_dir(),
        "Repertoire de sortie absent",
    )

    require(
        not args.output.exists()
        and not args.output.is_symlink(),
        "Fichier de sortie deja present",
    )


def validate_identity(account, apply):

    identity = aws(
        "sts", "get-caller-identity"
    )

    require(
        identity.get("Account") == account,
        "Compte AWS non autorise",
    )

    if apply:

        expected = (
            f"arn:aws:sts::{account}:assumed-role/"
            "signalo-release-publisher/"
        )

        require(
            identity.get("Arn", "").startswith(expected),
            "Role de publication non autorise",
        )


def prepare(args, directory):

    descriptor = directory / "descriptor.json"

    provenance = directory / "provenance.json"

    reference = directory / "reference.txt"

    package = directory / "release.zip"

    execute(
        "verify-signalo-delivery.py",
        "--bucket", args.ci_bucket,
        "--version", args.version,
        "--execution", args.execution,
        "--attempt", args.attempt,
        "--output", reference,
        "--descriptor-output", descriptor,
        "--provenance-output", provenance,
    )

    execute(
        "build-release-package.py",
        "--descriptor", descriptor,
        "--deployment-commit", args.deployment_commit,
        "--tools-dir", args.tools_dir,
        "--tools-lock", LOCK,
        "--output", package,
    )

    import hashlib

    digest = hashlib.sha256(
        package.read_bytes()
    ).hexdigest()

    verifier = runpy.run_path(
        str(SCRIPTS / "verify-release-package.py")
    )

    metadata = verifier["verify"](
        package,
        digest,
        args.deployment_commit,
        LOCK,
    )

    binding = bind(
        descriptor,
        provenance,
        metadata,
        args.account_id,
        args.ci_bucket,
        args.deployment_commit,
    )

    require(
        reference.read_text().strip()
        == binding["provenance"]["image_reference"],
        "Reference image exportee incoherente",
    )

    print("PASS: Package lie a la provenance CI")

    return package, binding, digest


def authorize_release(args, metadata, digest):

    fingerprint = read_file(
        TRUST / "authority.sha256",
        128,
    ).decode("ascii").strip()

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

    expected["package_sha256"] = digest

    expected["account_id"] = args.account_id

    expected["artifact_bucket"] = args.artifact_bucket

    authorization = verify_authorization(
        TRUST / "authorization.json",
        TRUST / "authorization.sig",
        TRUST / "authority.pem",
        fingerprint,
        expected,
        LOCK,
    )

    print("PASS: Autorisation signee conforme")

    return authorization


def write_record(path, record):

    with path.open("x", encoding="utf-8") as handle:

        json.dump(
            record,
            handle,
            sort_keys=True,
            indent=2,
        )

        handle.write(chr(10))

    path.chmod(0o600)


def publish(args):

    validate_arguments(args)

    validate_revision(args.deployment_commit)

    validate_remote_revision(args.deployment_commit)

    revision_ci = verify_revision_ci(
        args.deployment_commit
    )

    validate_identity(
        args.account_id,
        args.apply,
    )

    with tempfile.TemporaryDirectory() as directory:

        package, binding, digest = prepare(
            args,
            Path(directory),
        )

        authorization = authorize_release(
            args,
            binding["metadata"],
            digest,
        )

        identity = identify_package(
            package,
            binding["metadata"],
            args.artifact_bucket,
            args.account_id,
        )

        require(
            identity["sha256"] == digest,
            "Package modifie apres verification",
        )

        result = {
            "schema_version": 1,
            "mode": "dry-run",
            "deployment_ci": revision_ci,
            "release_authorization": authorization,
            "metadata": binding["metadata"],
            "ci_provenance": binding["provenance"],
            "package": identity,
        }

        if args.apply:

            # Verifier de nouveau la validite avant mutation.
            require(
                authorize_release(
                    args,
                    binding["metadata"],
                    digest,
                ) == authorization,
                "Autorisation modifiee avant publication",
            )

            result["publication"] = upload_package(
                package,
                binding["metadata"],
                args.artifact_bucket,
                args.account_id,
                digest,
            )

            result["mode"] = "published"

            result["publication_evidence"] = store_publication(
                result,
                args.account_id,
            )

        write_record(args.output, result)

    if args.apply:

        print("SUCCESS: Package et preuve publies et relus")

    else:

        print("PASS: Aucune mutation S3")

        print("SUCCESS: Publication simulee")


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

    parser.add_argument(
        "--apply",
        action="store_true",
    )

    args = parser.parse_args()

    try:

        publish(args)

    except (
        ValueError,
        OSError,
        subprocess.CalledProcessError,
        subprocess.TimeoutExpired,
    ) as error:

        raise SystemExit(
            f"FAIL: Publication interrompue: {error}"
        ) from None


if __name__ == "__main__":

    main()
