#!/usr/bin/env python3

"""Generation du descripteur de livraison training."""

import argparse
import json
import re
import sys

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():

    parser = argparse.ArgumentParser()

    for argument in (
        "version",
        "commit",
        "execution",
        "attempt",
        "tag",
        "digest",
        "output"
    ):
        parser.add_argument(
            f"--{argument}",
            required=True
        )

    parser.add_argument(
        "--scan-status",
        required=True,
        choices=["0", "42"]
    )

    parser.add_argument(
        "--accept-training-exception",
        action="store_true"
    )

    args = parser.parse_args()

    try:

        require(
            args.accept_training_exception,
            "Derogation training obligatoire"
        )

        require(
            re.fullmatch(
                r"[0-9]+\.[0-9]+\.[0-9]+",
                args.version
            ),
            "Version invalide"
        )

        require(
            re.fullmatch(
                r"[a-f0-9]{40}",
                args.commit
            ),
            "Commit invalide"
        )

        for value in (args.execution, args.attempt):

            require(
                re.fullmatch(r"[1-9][0-9]*", value),
                "Identifiant execution invalide"
            )

        require(
            re.fullmatch(
                r"sha256:[a-f0-9]{64}",
                args.digest
            ),
            "Digest invalide"
        )

        expected_tag = (
            f"{args.version}-training-"
            f"{args.commit[:12]}-"
            f"{args.execution}-{args.attempt}"
        )

        require(
            args.tag == expected_tag
            and len(args.tag) <= 128,
            "Tag training incoherent"
        )

        release = json.loads(
            (ROOT / "releases" /
             f"{args.version}.json").read_text(
                encoding="utf-8"
            )
        )

        require(
            release.get("application") == "signalo"
            and release.get("version") == args.version,
            "Descripteur source incoherent"
        )

        record = {
            "schema_version": 1,
            "application": "signalo",
            "version": args.version,
            "region": "eu-west-3",
            "ecr_repository": "signalo",
            "github_repository": "PhonerX/signalo-platform",
            "commit": args.commit,
            "execution": args.execution,
            "attempt": args.attempt,
            "tag": args.tag,
            "digest": args.digest,
            "mode": "training",
            "cluster": "signalo-eks",
            "namespace": "test",
            "scan_status": int(args.scan_status),
            "security_status": (
                "non_conforme"
                if args.scan_status == "42"
                else "conforme"
            ),
            "production_eligible": False
        }

        output = Path(args.output)

        with output.open("x", encoding="utf-8") as file:

            output.chmod(0o600)

            json.dump(record, file, indent=2)

            file.write("\n")

    except Exception as error:

        if isinstance(error, ValueError):
            print(f"FAIL: {error}")
        else:
            print(
                "FAIL: Generation du descripteur impossible "
                f"({type(error).__name__})"
            )

        return 1

    print("PASS: Descripteur training genere")
    print("PASS: Namespace test uniquement")
    print("PASS: Promotion en production interdite")

    return 0


if __name__ == "__main__":
    sys.exit(main())
