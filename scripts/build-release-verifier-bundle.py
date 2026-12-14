#!/usr/bin/env python3
"""Construction deterministe du verificateur de confiance."""

import argparse
import hashlib
import io
import json
import zipfile

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

FILES = (
    "scripts/verify-authorized-release.py",
    "scripts/verify-release-package.py",
    "scripts/release_authorization.py",
    "scripts/release_package_metadata.py",
    "scripts/release_package_inventory.py",
    "scripts/release_package_tools.py",
    "scripts/release_publication.py",
    "codebuild/release-tools.lock.json",
)


def sha256(content):

    return hashlib.sha256(content).hexdigest()


def build(output):

    files = {}

    for name in FILES:

        path = ROOT / name

        if not path.is_file() or path.is_symlink():

            raise ValueError(f"Fichier interdit: {name}")

        content = path.read_bytes()

        if not 0 < len(content) <= 1024 * 1024:

            raise ValueError(f"Taille interdite: {name}")

        if path.suffix == ".py":

            compile(content, name, "exec")

        files[name] = content

    manifest = {
        "schema_version": 1,
        "purpose": "trusted-release-verifier",
        "files": {
            name: sha256(content)
            for name, content in sorted(files.items())
        },
    }

    files["bundle.json"] = (
        json.dumps(
            manifest,
            sort_keys=True,
            indent=2,
        ) + chr(10)
    ).encode()

    buffer = io.BytesIO()

    with zipfile.ZipFile(
        buffer,
        "w",
        compression=zipfile.ZIP_STORED,
    ) as archive:

        for name, content in sorted(files.items()):

            entry = zipfile.ZipInfo(
                name,
                date_time=(2020, 1, 1, 0, 0, 0),
            )

            entry.create_system = 3

            entry.external_attr = 0o100644 << 16

            archive.writestr(entry, content)

    content = buffer.getvalue()

    with output.open("xb") as handle:

        handle.write(content)

    output.chmod(0o600)

    print(f"Fichiers: {len(files)}")

    print(f"Taille: {len(content)} octets")

    print(f"SHA256: {sha256(content)}")

    print("SUCCESS: Bundle de verification construit")


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--output",
        required=True,
        type=Path,
    )

    args = parser.parse_args()

    build(args.output)


if __name__ == "__main__":

    main()
