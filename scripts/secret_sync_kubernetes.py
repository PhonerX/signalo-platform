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
