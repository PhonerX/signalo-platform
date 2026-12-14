#!/usr/bin/env python3
"""Construction deterministe du package de livraison."""

import argparse
import hashlib
import json
import re
import subprocess
import zipfile

from pathlib import Path

from release_package_inventory import SOURCE_FILES

from release_package_tools import collect_tools

from release_package_metadata import (
    canonical_metadata,
    from_ci_descriptor,
    unique_object,
)


ROOT = Path(__file__).resolve().parents[1]

MAX_SOURCE_SIZE = 2 * 1024 * 1024

MAX_DESCRIPTOR_SIZE = 16384

FIXED_TIMESTAMP = (2020, 1, 1, 0, 0, 0)


def require(condition, message):

    if not condition:

        raise ValueError(message)


def git(*arguments):

    return subprocess.check_output(
        ["git", "-C", str(ROOT), *arguments],
        timeout=60,
    )


def resolve_commit(commit):

    require(
        re.fullmatch(r"[a-f0-9]{40}", commit) is not None,
        "Commit de deploiement invalide",
    )

    actual = git(
        "rev-parse",
        "--verify",
        f"{commit}^{{commit}}",
    ).decode().strip()

    require(
        actual == commit,
        "Commit de deploiement incoherent",
    )

    return actual


def read_descriptor(path):

    require(
        path.is_file() and not path.is_symlink(),
        "Descripteur CI invalide",
    )

    require(
        0 < path.stat().st_size <= MAX_DESCRIPTOR_SIZE,
        "Taille du descripteur CI invalide",
    )

    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=unique_object,
    )


def git_inventory(commit):

    result = {}

    for entry in git(
        "ls-tree", "-r", "-z", commit
    ).split(b"\0"):

        if not entry:
            continue

        metadata, raw_path = entry.split(b"\t", 1)

        mode, kind, object_id = metadata.decode().split()

        path = raw_path.decode("utf-8")

        require(
            path not in result,
            f"Chemin Git duplique: {path}",
        )

        result[path] = (mode, kind, object_id)

    return result


def collect_sources(commit):

    inventory = git_inventory(commit)

    files = {}

    for path in sorted(SOURCE_FILES):

        require(
            path in inventory,
            f"Fichier autorise absent: {path}",
        )

        mode, kind, object_id = inventory[path]

        require(
            kind == "blob"
            and mode in {"100644", "100755"},
            f"Type de fichier interdit: {path}",
        )

        size = int(
            git("cat-file", "-s", object_id)
        )

        require(
            0 < size <= MAX_SOURCE_SIZE,
            f"Taille de fichier invalide: {path}",
        )

        content = git(
            "cat-file", "blob", object_id
        )

        require(
            len(content) == size,
            f"Contenu Git incoherent: {path}",
        )

        files[path] = content

    return files


def checksum_manifest(files):

    return "".join(
        f"{hashlib.sha256(files[path]).hexdigest()}  {path}\n"
        for path in sorted(files)
    ).encode("utf-8")


def create_archive(output, files):

    require(
        not output.exists()
        and not output.is_symlink(),
        "Le package de destination existe deja",
    )

    require(
        output.parent.is_dir(),
        "Repertoire de destination absent",
    )

    with output.open("xb") as handle:

        with zipfile.ZipFile(
            handle,
            mode="w",
            compression=zipfile.ZIP_STORED,
        ) as archive:

            for path in sorted(files):

                info = zipfile.ZipInfo(
                    path,
                    date_time=FIXED_TIMESTAMP,
                )

                info.create_system = 3

                mode = (
                    0o100755
                    if path.endswith(".sh") or path == "tools/kubectl"
                    else 0o100644
                )

                info.external_attr = mode << 16

                info.compress_type = zipfile.ZIP_STORED

                archive.writestr(
                    info,
                    files[path],
                )

    output.chmod(0o600)


def build(
    descriptor,
    commit,
    output,
    tools_dir=None,
    tools_lock=None,
):

    commit = resolve_commit(commit)

    metadata = from_ci_descriptor(
        read_descriptor(descriptor),
        commit,
    )

    files = collect_sources(commit)

    require(
        (tools_dir is None) == (tools_lock is None),
        "Les deux parametres outils sont obligatoires",
    )

    if tools_dir is not None:

        files.update(
            collect_tools(tools_dir, tools_lock)
        )

    files["release.json"] = canonical_metadata(
        metadata
    )

    files["SHA256SUMS"] = checksum_manifest(files)

    create_archive(output, files)

    digest = hashlib.sha256(
        output.read_bytes()
    ).hexdigest()

    print(f"Commit CD: {commit}")

    print(
        f"Commit CI: {metadata['application_commit']}"
    )

    print(
        f"Digest image: {metadata['image_digest']}"
    )

    print(f"Fichiers: {len(files)}")

    print(f"Taille: {output.stat().st_size}")

    print(f"SHA256: {digest}")

    if tools_dir is None:

        print("SUCCESS: Package source de livraison genere")

    else:

        print("SUCCESS: Package complet de livraison genere")


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--descriptor",
        required=True,
        type=Path,
    )

    parser.add_argument(
        "--deployment-commit",
        required=True,
    )

    parser.add_argument(
        "--output",
        required=True,
        type=Path,
    )

    parser.add_argument(
        "--tools-dir",
        type=Path,
    )

    parser.add_argument(
        "--tools-lock",
        type=Path,
    )

    args = parser.parse_args()

    try:

        build(
            args.descriptor,
            args.deployment_commit,
            args.output,
            args.tools_dir,
            args.tools_lock,
        )

    except (
        ValueError,
        OSError,
        subprocess.CalledProcessError,
    ) as error:

        raise SystemExit(
            f"FAIL: {error}"
        ) from None


if __name__ == "__main__":
    main()
