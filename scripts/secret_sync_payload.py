"""Validation des donnees applicatives — D-11."""

import json

from secret_sync_config import (
    SECRET_MAPPING,
    validate_hostname,
    validate_port,
)


EXPECTED_FIELDS = {
    "postgres-application": {
        "username", "password", "host", "port", "dbname"
    },
    "postgres-migration": {
        "username", "password", "host", "port", "dbname"
    },
    "redis": {"auth_token"},
    "agent-password": {"password"},
}


def validate_payload(component, raw_payload):

    if component not in SECRET_MAPPING:
        raise ValueError("Composant non autorise")

    try:
        payload = json.loads(raw_payload)
    except (ValueError, TypeError):
        raise ValueError("Format JSON invalide") from None

    if not isinstance(payload, dict):
        raise ValueError("Objet JSON attendu")

    if not EXPECTED_FIELDS[component].issubset(payload):
        raise ValueError("Champs obligatoires manquants")

    # Compatibilite avec les secrets PostgreSQL conserves
    # lors des restaurations de l'environnement de recette.
    if component.startswith("postgres-"):
        if type(payload["port"]) is str:
            if payload["port"] != "5432":
                raise ValueError("Port PostgreSQL non autorise")
            payload["port"] = 5432

    for field in EXPECTED_FIELDS[component]:
        if field == "port":
            validate_port(payload[field])
        elif not isinstance(payload[field], str) or not payload[field]:
            raise ValueError("Champ obligatoire invalide")

    if component.startswith("postgres-"):

        expected_user = {
            "postgres-application": "signalo_app",
            "postgres-migration": "signalo_migrate",
        }[component]

        if payload["username"] != expected_user:
            raise ValueError("Compte PostgreSQL non autorise")

        if payload["dbname"] != "signalo":
            raise ValueError("Base PostgreSQL non autorisee")

        if payload["port"] != 5432:
            raise ValueError("Port PostgreSQL non autorise")

        validate_hostname(payload["host"])

    if component == "redis":
        token = payload["auth_token"]

        if not 16 <= len(token) <= 128:
            raise ValueError("Longueur du jeton Redis invalide")

    return payload
