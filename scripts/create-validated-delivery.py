#!/usr/bin/env python3

"""Generation du descripteur de livraison validee."""

import argparse
import json
import re
from pathlib import Path


def validate(value, pattern, message):
    if not re.fullmatch(pattern, value):
        raise SystemExit(f"FAIL: {message}")


def main():
    parser = argparse.ArgumentParser(
        description="Descripteur de livraison Signalo"
    )

    parser.add_argument("--version", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--execution", required=True)
    parser.add_argument("--attempt", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--digest", required=True)
    parser.add_argument("--output", required=True)

    args = parser.parse_args()

    validate(
        args.version,
        r"[0-9]+\.[0-9]+\.[0-9]+",
        "Version invalide"
    )

    validate(
        args.commit,
        r"[a-f0-9]{40}",
        "Commit invalide"
    )

    validate(
        args.execution,
        r"[1-9][0-9]*",
        "Execution invalide"
    )

    validate(
        args.attempt,
        r"[1-9][0-9]*",
        "Tentative invalide"
    )

    validate(
        args.digest,
        r"sha256:[a-f0-9]{64}",
        "Digest invalide"
    )

    expected_tag = (
        f"{args.version}-{args.commit[:12]}-"
        f"{args.execution}-{args.attempt}"
    )

    if args.tag != expected_tag:
        raise SystemExit("FAIL: Tag incoherent")

    root = Path(__file__).resolve().parents[1]

    descriptor = root / "releases" / f"{args.version}.json"

    if not descriptor.is_file():
        raise SystemExit(
            "FAIL: Descripteur source absent"
        )

    release = json.loads(
        descriptor.read_text(encoding="utf-8")
    )

    if (
        release.get("application") != "signalo"
        or release.get("version") != args.version
    ):
        raise SystemExit(
            "FAIL: Descripteur source incoherent"
        )

    delivery = {
        "schema_version": 1,
        "application": "signalo",
        "version": args.version,
        "repository": "PhonerX/signalo-platform",
        "commit": args.commit,
        "execution": args.execution,
        "attempt": args.attempt,
        "region": "eu-west-3",
        "ecr_repository": "signalo",
        "tag": args.tag,
        "digest": args.digest,
    }

    output = Path(args.output)

    try:
        with output.open("x", encoding="utf-8") as file:
            json.dump(
                delivery,
                file,
                indent=2,
                ensure_ascii=False
            )
            file.write("\n")
    except FileExistsError:
        raise SystemExit(
            "FAIL: Le descripteur de destination existe deja"
        ) from None

    output.chmod(0o600)

    print("PASS: Descripteur source conforme")
    print("PASS: Tracabilite de livraison coherente")
    print("PASS: Descripteur de livraison genere")


if __name__ == "__main__":
    main()
