#!/usr/bin/env python3
"""Amorcage controle du verificateur de livraison."""

import argparse
import hashlib
import io
import json
import re
import stat
import zipfile

from pathlib import Path


EXPECTED = {
    "scripts/verify-authorized-release.py",
    "scripts/verify-release-package.py",
    "scripts/release_authorization.py",
    "scripts/release_package_metadata.py",
    "scripts/release_package_inventory.py",
    "scripts/release_package_tools.py",
    "scripts/release_publication.py",
    "codebuild/release-tools.lock.json",
}

MAX_BUNDLE = 8 * 1024 * 1024

MAX_FILE = 1024 * 1024


def require(condition, message):

    if not condition:

        raise ValueError(message)


def sha256(content):

    return hashlib.sha256(content).hexdigest()


def unique_object(pairs):

    result = {}

    for key, value in pairs:

        require(
            key not in result,
            "Champ JSON duplique",
        )

        result[key] = value

    return result


def bootstrap(bundle, expected_sha, output):

    require(
        re.fullmatch(r"[a-f0-9]{64}", expected_sha),
        "Empreinte de confiance invalide",
    )

    require(
        bundle.is_file()
        and not bundle.is_symlink(),
        "Bundle invalide",
    )

    require(
        not output.exists()
        and not output.is_symlink(),
        "Repertoire de sortie deja present",
    )

    with bundle.open("rb") as handle:

        raw = handle.read(MAX_BUNDLE + 1)

    require(
        0 < len(raw) <= MAX_BUNDLE,
        "Taille du bundle interdite",
    )

    require(
        sha256(raw) == expected_sha,
        "Bundle de confiance non autorise",
    )

    print("PASS: Empreinte externe de confiance conforme")

    files = {}

    with zipfile.ZipFile(io.BytesIO(raw)) as archive:

        entries = archive.infolist()

        names = [entry.filename for entry in entries]

        require(
            len(names) == len(set(names)),
            "Entree ZIP dupliquee",
        )

        require(
            set(names) == EXPECTED | {"bundle.json"},
            "Inventaire du bundle incorrect",
        )

        for entry in entries:

            require(
                entry.orig_filename == entry.filename,
                "Nom de fichier ZIP invalide",
            )

            require(
                stat.S_ISREG(
                    entry.external_attr >> 16
                ),
                "Type de fichier interdit",
            )

            require(
                0 < entry.file_size <= MAX_FILE,
                "Taille de fichier interdite",
            )

            require(
                entry.compress_type
                == zipfile.ZIP_STORED
                and not entry.flag_bits & 1,
                "Format ZIP interdit",
            )

            files[entry.filename] = archive.read(entry)

    manifest = json.loads(
        files["bundle.json"],
        object_pairs_hook=unique_object,
    )

    require(
        set(manifest) == {
            "schema_version",
            "purpose",
            "files",
        }
        and type(manifest["schema_version"]) is int
        and manifest["schema_version"] == 1
        and manifest["purpose"]
            == "trusted-release-verifier",
        "Manifest du bundle invalide",
    )

    require(
        manifest["files"] == {
            name: sha256(files[name])
            for name in EXPECTED
        },
        "Empreintes internes incoherentes",
    )

    print("PASS: Inventaire et empreintes internes conformes")

    output.mkdir(mode=0o700)

    for name, content in sorted(files.items()):

        destination = output / name

        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
            mode=0o700,
        )

        with destination.open("xb") as handle:

            handle.write(content)

        destination.chmod(0o400)

    print("SUCCESS: Verificateur de confiance prepare")


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--bundle",
        required=True,
        type=Path,
    )

    parser.add_argument(
        "--expected-sha256",
        required=True,
    )

    parser.add_argument(
        "--output",
        required=True,
        type=Path,
    )

    args = parser.parse_args()

    try:

        bootstrap(
            args.bundle,
            args.expected_sha256,
            args.output,
        )

    except (
        ValueError,
        OSError,
        TypeError,
        KeyError,
        zipfile.BadZipFile,
    ) as error:

        raise SystemExit(
            f"FAIL: Amorcage interrompu: {error}"
        ) from None


if __name__ == "__main__":

    main()
