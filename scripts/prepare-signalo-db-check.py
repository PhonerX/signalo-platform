#!/usr/bin/env python3

"""Preparation du Job de controle PostgreSQL."""

import argparse
import subprocess
import sys
import tempfile

from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("manifest")
    parser.add_argument("execution")
    parser.add_argument("image_reference")
    parser.add_argument("output")

    args = parser.parse_args()

    destination = Path(args.output)

    if destination.exists():
        raise SystemExit(
            "FAIL: Le fichier de destination existe deja"
        )

    with tempfile.TemporaryDirectory() as directory:

        prepared = Path(directory) / "migration.yaml"

        subprocess.run(
            [
                sys.executable,
                str(
                    ROOT /
                    "scripts/prepare-signalo-migration.py"
                ),
                args.manifest,
                args.execution,
                args.image_reference,
                str(prepared)
            ],
            check=True
        )

        job = yaml.safe_load(
            prepared.read_text(encoding="utf-8")
        )

    name = f"signalo-db-check-{args.execution}"

    job["metadata"]["name"] = name

    job["metadata"]["labels"][
        "signalo.io/operation"
    ] = "db-check"

    job["spec"]["template"]["metadata"]["labels"][
        "signalo.io/operation"
    ] = "db-check"

    container = job["spec"]["template"]["spec"][
        "containers"
    ][0]

    container["name"] = "db-check"

    source = (
        ROOT /
        "scripts/postgresql/check-post-migration.py"
    ).read_text(encoding="utf-8")

    compile(source, "check-post-migration.py", "exec")

    container["command"] = [
        "python",
        "-c",
        source
    ]

    try:
        with destination.open(
            "x",
            encoding="utf-8"
        ) as file:

            yaml.safe_dump(
                job,
                file,
                sort_keys=False
            )

    except FileExistsError:
        raise SystemExit(
            "FAIL: Le fichier de destination existe deja"
        ) from None

    destination.chmod(0o600)

    print("PASS: Configuration de migration reutilisee")
    print("PASS: Script PostgreSQL integre")
    print("PASS: Politique reseau existante conservee")
    print(f"Job: {name}")
    print("SUCCESS: Job de controle PostgreSQL prepare")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError:
        raise SystemExit(
            "FAIL: Preparation du controle PostgreSQL refusee"
        ) from None
