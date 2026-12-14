"""Verification des dependances hors ligne de livraison."""

import hashlib
import json
import re

from pathlib import Path

from release_package_metadata import unique_object


WHEEL = (
    "PyYAML-6.0.2-cp312-cp312-"
    "manylinux_2_17_x86_64."
    "manylinux2014_x86_64.whl"
)

TOOL_FILES = frozenset({
    "kubectl",
    "requirements.lock",
    f"wheels/{WHEEL}",
})

ARCHIVE_TOOL_FILES = frozenset(
    f"tools/{name}" for name in TOOL_FILES
)

MAX_TOOL_SIZE = 70 * 1024 * 1024


def require(condition, message):

    if not condition:

        raise ValueError(message)


def read_lock(path):

    path = Path(path)

    require(
        path.is_file() and not path.is_symlink(),
        "Verrou des outils invalide",
    )

    require(
        0 < path.stat().st_size <= 16384,
        "Taille du verrou invalide",
    )

    data = json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=unique_object,
    )

    require(
        isinstance(data, dict)
        and set(data) == {
            "schema_version",
            "platform",
            "python_version",
            "files",
        },
        "Structure du verrou invalide",
    )

    require(
        type(data["schema_version"]) is int
        and data["schema_version"] == 1,
        "Schema du verrou invalide",
    )

    require(
        data["platform"] == "linux-amd64",
        "Plateforme des outils invalide",
    )

    require(
        data["python_version"] == "3.12",
        "Version Python non autorisee",
    )

    files = data["files"]

    require(
        isinstance(files, dict)
        and set(files) == TOOL_FILES,
        "Inventaire des outils non conforme",
    )

    for name, metadata in files.items():

        require(
            isinstance(metadata, dict),
            f"Metadonnees outil invalides: {name}",
        )

        size = metadata.get("size")

        require(
            type(size) is int
            and 0 < size <= MAX_TOOL_SIZE,
            f"Taille outil invalide: {name}",
        )

        digest = metadata.get("sha256")

        require(
            isinstance(digest, str)
            and re.fullmatch(r"[a-f0-9]{64}", digest),
            f"Empreinte outil invalide: {name}",
        )

    require(
        files["kubectl"].get("version") == "1.36.2",
        "Version kubectl non autorisee",
    )

    require(
        files[f"wheels/{WHEEL}"].get("version") == "6.0.2",
        "Version PyYAML non autorisee",
    )

    return files


def verify_tool(name, content, lock):

    expected = lock[name]

    require(
        len(content) == expected["size"],
        f"Taille outil incorrecte: {name}",
    )

    actual = hashlib.sha256(content).hexdigest()

    require(
        actual == expected["sha256"],
        f"Empreinte outil incorrecte: {name}",
    )


def collect_tools(directory, lock_path):

    directory = Path(directory)

    require(
        directory.is_dir()
        and not directory.is_symlink(),
        "Repertoire des outils invalide",
    )

    require(
        not (directory / "wheels").is_symlink(),
        "Repertoire wheels symbolique interdit",
    )

    lock = read_lock(lock_path)

    result = {}

    for name in sorted(TOOL_FILES):

        path = directory / name

        require(
            path.is_file() and not path.is_symlink(),
            f"Outil absent ou interdit: {name}",
        )

        require(
            path.stat().st_size == lock[name]["size"],
            f"Taille outil incorrecte: {name}",
        )

        content = path.read_bytes()

        verify_tool(name, content, lock)

        result[f"tools/{name}"] = content

        print(f"PASS: Outil verifie: {name}")

    return result
