#!/usr/bin/env python3
"""Verification independante du package de livraison."""

import argparse
import hashlib
import json
import re
import stat
import zipfile

from pathlib import Path

from release_package_inventory import (
    SOURCE_FILES,
    PACKAGE_METADATA,
)

from release_package_metadata import (
    validate_metadata,
    unique_object,
)


from release_package_tools import (
    ARCHIVE_TOOL_FILES,
    read_lock,
    verify_tool,
)

MAX_ARCHIVE_SIZE = 80 * 1024 * 1024

MAX_FILE_SIZE = 2 * 1024 * 1024

EXPECTED_FILES = SOURCE_FILES | PACKAGE_METADATA


def require(condition, message):

    if not condition:

        raise ValueError(message)


def verify(
    path,
    expected_sha256,
    expected_commit,
    tools_lock=None,
):

    expected_files = EXPECTED_FILES

    lock = None

    if tools_lock is not None:

        lock = read_lock(tools_lock)

        expected_files = (
            EXPECTED_FILES | ARCHIVE_TOOL_FILES
        )

    require(
        re.fullmatch(
            r"[a-f0-9]{64}",
            expected_sha256,
        ) is not None,
        "Empreinte externe invalide",
    )

    require(
        re.fullmatch(
            r"[a-f0-9]{40}",
            expected_commit,
        ) is not None,
        "Commit attendu invalide",
    )

    require(
        path.is_file() and not path.is_symlink(),
        "Package invalide",
    )

    require(
        0 < path.stat().st_size <= MAX_ARCHIVE_SIZE,
        "Taille du package invalide",
    )

    content = path.read_bytes()

    actual = hashlib.sha256(content).hexdigest()

    require(
        actual == expected_sha256,
        "Empreinte externe du package incorrecte",
    )

    print("PASS: Empreinte externe du package conforme")

    import io

    with zipfile.ZipFile(io.BytesIO(content)) as archive:

        entries = archive.infolist()

        names = [
            entry.filename
            for entry in entries
        ]

        require(
            len(names) == len(set(names)),
            "Chemin ZIP duplique",
        )

        require(
            set(names) == expected_files,
            "Inventaire ZIP non conforme",
        )

        for entry in entries:

            require(
                entry.orig_filename == entry.filename,
                "Nom ZIP ambigu interdit",
            )

            mode = entry.external_attr >> 16

            require(
                stat.S_ISREG(mode),
                f"Type de fichier interdit: {entry.filename}",
            )

            expected_mode = (
                0o100755
                if entry.filename.endswith(".sh")
                or entry.filename == "tools/kubectl"
                else 0o100644
            )

            require(
                mode == expected_mode,
                f"Permissions ZIP non conformes: {entry.filename}",
            )

            limit = MAX_FILE_SIZE

            if entry.filename in ARCHIVE_TOOL_FILES:

                require(
                    lock is not None,
                    "Verrou des outils obligatoire",
                )

                name = entry.filename.removeprefix("tools/")

                limit = lock[name]["size"]

                require(
                    entry.file_size == limit,
                    f"Taille outil incorrecte: {name}",
                )

            require(
                0 < entry.file_size <= limit,
                f"Taille de fichier invalide: {entry.filename}",
            )

            require(
                entry.compress_type == zipfile.ZIP_STORED,
                "Compression non autorisee",
            )

            require(
                entry.flag_bits & 1 == 0,
                "Fichier ZIP chiffre interdit",
            )

        require(
            archive.testzip() is None,
            "Archive ZIP corrompue",
        )

        raw_metadata = archive.read("release.json")

        require(
            len(raw_metadata) <= 16384,
            "Metadonnees trop volumineuses",
        )

        metadata = validate_metadata(
            json.loads(
                raw_metadata,
                object_pairs_hook=unique_object,
            )
        )

        require(
            metadata["deployment_commit"] == expected_commit,
            "Commit de deploiement non autorise",
        )

        checksums = {}

        for line in archive.read(
            "SHA256SUMS"
        ).decode("utf-8").splitlines():

            match = re.fullmatch(
                r"([a-f0-9]{64})  (.+)",
                line,
            )

            require(
                match is not None,
                "Ligne SHA256SUMS invalide",
            )

            digest, filename = match.groups()

            require(
                filename not in checksums,
                "Empreinte dupliquee",
            )

            checksums[filename] = digest

        require(
            set(checksums)
            == expected_files - {"SHA256SUMS"},
            "Inventaire des empreintes non conforme",
        )

        for filename, expected in checksums.items():

            digest = hashlib.sha256(
                archive.read(filename)
            ).hexdigest()

            require(
                digest == expected,
                f"Empreinte incorrecte: {filename}",
            )

        if lock is not None:

            for filename in sorted(ARCHIVE_TOOL_FILES):

                name = filename.removeprefix("tools/")

                verify_tool(
                    name,
                    archive.read(filename),
                    lock,
                )

                print(f"PASS: Outil verrouille conforme: {name}")

    print("PASS: Inventaire ZIP conforme")
    print("PASS: Types de fichiers conformes")
    print("PASS: Metadonnees de livraison conformes")
    print("PASS: Commit de deploiement conforme")
    print("PASS: Toutes les empreintes internes conformes")

    print("SUCCESS: Integrite du package validee")

    return metadata


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--package",
        required=True,
        type=Path,
    )

    parser.add_argument(
        "--expected-sha256",
        required=True,
    )

    parser.add_argument(
        "--expected-commit",
        required=True,
    )

    parser.add_argument(
        "--tools-lock",
        type=Path,
    )

    args = parser.parse_args()

    try:

        verify(
            args.package,
            args.expected_sha256,
            args.expected_commit,
            args.tools_lock,
        )

    except (
        ValueError,
        OSError,
        zipfile.BadZipFile,
    ) as error:

        raise SystemExit(
            f"FAIL: {error}"
        ) from None


if __name__ == "__main__":
    main()
