"""Verification independante des autorisations de livraison."""

import base64
import hashlib
import json
import re
import subprocess
import tempfile

from datetime import datetime, timedelta, timezone
from pathlib import Path


FIELDS = {
    "schema_version",
    "repository",
    "delivery_mode",
    "version",
    "application_commit",
    "deployment_commit",
    "ci_execution",
    "ci_attempt",
    "image_digest",
    "package_sha256",
    "tools_lock_sha256",
    "account_id",
    "artifact_bucket",
    "issued_at",
    "expires_at",
}


def require(condition, message):

    if not condition:

        raise ValueError(message)


def unique_object(pairs):

    result = {}

    for key, value in pairs:

        require(
            key not in result,
            "Champ JSON duplique",
        )

        result[key] = value

    return result


def read_file(path, maximum):

    path = Path(path)

    require(
        path.is_file()
        and not path.is_symlink(),
        "Fichier autorisation invalide",
    )

    with path.open("rb") as handle:

        content = handle.read(maximum + 1)

    require(
        0 < len(content) <= maximum,
        "Taille de fichier invalide",
    )

    return content


def sha256(content):

    return hashlib.sha256(content).hexdigest()


def verify_signature(
    content,
    signature,
    public_key,
    expected_fingerprint,
):

    require(
        re.fullmatch(
            r"[a-f0-9]{64}",
            expected_fingerprint,
        ) is not None,
        "Empreinte de confiance invalide",
    )

    require(
        sha256(public_key) == expected_fingerprint,
        "Cle publique non approuvee",
    )

    require(
        len(signature) == 64,
        "Signature Ed25519 invalide",
    )

    with tempfile.TemporaryDirectory() as directory:

        directory = Path(directory)

        document = directory / "authorization.json"

        signed = directory / "authorization.sig"

        key = directory / "authority.pem"

        document.write_bytes(content)

        signed.write_bytes(signature)

        key.write_bytes(public_key)

        result = subprocess.run(
            [
                "openssl", "pkeyutl",
                "-verify",
                "-rawin",
                "-pubin",
                "-inkey", str(key),
                "-in", str(document),
                "-sigfile", str(signed),
            ],
            capture_output=True,
            timeout=15,
        )

        require(
            result.returncode == 0,
            "Signature autorisation non valide",
        )


def parse_timestamp(value):

    require(
        isinstance(value, str)
        and re.fullmatch(
            r"\d{4}-\d{2}-\d{2}T"
            r"\d{2}:\d{2}:\d{2}Z",
            value,
        ),
        "Horodatage autorisation invalide",
    )

    return datetime.strptime(
        value,
        "%Y-%m-%dT%H:%M:%SZ",
    ).replace(tzinfo=timezone.utc)


def validate_document(document, now):

    require(
        isinstance(document, dict)
        and set(document) == FIELDS,
        "Schema autorisation invalide",
    )

    require(
        type(document["schema_version"]) is int
        and document["schema_version"] == 1,
        "Version schema invalide",
    )

    require(
        document["repository"]
        == "PhonerX/signalo-platform",
        "Depot non autorise",
    )

    require(
        document["delivery_mode"] == "standard",
        "Mode livraison interdit",
    )

    patterns = {
        "version": r"[0-9]+\.[0-9]+\.[0-9]+",
        "application_commit": r"[a-f0-9]{40}",
        "deployment_commit": r"[a-f0-9]{40}",
        "ci_execution": r"[1-9][0-9]*",
        "ci_attempt": r"[1-9][0-9]*",
        "image_digest": r"sha256:[a-f0-9]{64}",
        "package_sha256": r"[a-f0-9]{64}",
        "tools_lock_sha256": r"[a-f0-9]{64}",
        "account_id": r"[0-9]{12}",
        "artifact_bucket":
            r"signalo-cd-artifacts-[a-z0-9-]+",
    }

    for field, pattern in patterns.items():

        value = document[field]

        require(
            isinstance(value, str)
            and re.fullmatch(pattern, value),
            f"Champ autorisation invalide: {field}",
        )

    require(
        len(document["artifact_bucket"]) <= 63,
        "Nom bucket invalide",
    )

    issued = parse_timestamp(
        document["issued_at"]
    )

    expires = parse_timestamp(
        document["expires_at"]
    )

    require(
        issued <= now < expires,
        "Autorisation expiree ou prematuree",
    )

    require(
        timedelta(0)
        < expires - issued
        <= timedelta(hours=24),
        "Duree autorisation interdite",
    )


def verify_authorization(
    authorization_path,
    signature_path,
    public_key_path,
    expected_fingerprint,
    expected,
    lock_path,
    now=None,
):

    if now is None:

        now = datetime.now(timezone.utc)

    content = read_file(
        authorization_path,
        16384,
    )

    signature = read_file(
        signature_path,
        64,
    )

    public_key = read_file(
        public_key_path,
        4096,
    )

    verify_signature(
        content,
        signature,
        public_key,
        expected_fingerprint,
    )

    document = json.loads(
        content,
        object_pairs_hook=unique_object,
    )

    validate_document(document, now)

    expected_fields = {
        "version",
        "application_commit",
        "deployment_commit",
        "ci_execution",
        "ci_attempt",
        "image_digest",
        "package_sha256",
        "account_id",
        "artifact_bucket",
    }

    require(
        set(expected) == expected_fields,
        "Contexte de verification incomplet",
    )

    for field, value in expected.items():

        require(
            document[field] == value,
            f"Livraison non autorisee: {field}",
        )

    lock = read_file(lock_path, 16384)

    require(
        sha256(lock)
        == document["tools_lock_sha256"],
        "Verrou dependances non approuve",
    )

    return {
        "authorization_sha256": sha256(content),
        "authority_fingerprint": sha256(public_key),
        "tools_lock_sha256": sha256(lock),
        "authorization": document,
        "signed_document_base64": base64.b64encode(
            content
        ).decode("ascii"),
        "signature_base64": base64.b64encode(
            signature
        ).decode("ascii"),
    }
