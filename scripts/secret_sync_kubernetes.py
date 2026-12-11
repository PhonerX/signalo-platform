"""Preparation des objets Kubernetes Secret — D-11."""

import base64

from secret_sync_config import (
    destination,
    validate_environment,
)


def prepare_secret(environment, component, value):

    validate_environment(environment)

    target = destination(environment, component)

    if not isinstance(value, str) or not value:
        raise ValueError("Valeur applicative invalide")

    encoded = base64.b64encode(
        value.encode("utf-8")
    ).decode("ascii")

    return {
        "apiVersion": "v1",
        "kind": "Secret",
        "metadata": {
            "name": target["name"],
            "namespace": target["namespace"],
        },
        "type": "Opaque",
        "data": {
            target["key"]: encoded,
        },
    }


def validate_destination_object(environment, obj):

    from secret_sync_config import SECRET_MAPPING

    validate_environment(environment)

    if obj.get("apiVersion") != "v1":
        raise ValueError("Version API invalide")

    if obj.get("kind") != "Secret":
        raise ValueError("Type de ressource invalide")

    if obj.get("type") != "Opaque":
        raise ValueError("Type de secret invalide")

    metadata = obj.get("metadata", {})

    if metadata.get("namespace") != environment:
        raise ValueError("Namespace non autorise")

    allowed = {
        name: key
        for name, key in SECRET_MAPPING.values()
    }

    name = metadata.get("name")

    if name not in allowed:
        raise ValueError("Secret non autorise")

    if set(obj.get("data", {})) != {allowed[name]}:
        raise ValueError("Configuration invalide")

    if "stringData" in obj or "annotations" in metadata:
        raise ValueError("Format non autorise")

    return True
