"""Orchestration de la synchronisation administrative D-11."""

from secret_sync_config import (
    SECRET_MAPPING,
    build_postgres_url,
    build_redis_url,
    validate_environment,
    validate_hostname,
)

from secret_sync_payload import validate_payload
from secret_sync_kubernetes import prepare_secret


def prepare_objects(environment, payloads, postgres_host, redis_host):

    validate_environment(environment)
    validate_hostname(postgres_host)
    validate_hostname(redis_host)

    if set(payloads) != set(SECRET_MAPPING):
        raise ValueError("Ensemble des sources invalide")

    objects = []

    for component in SECRET_MAPPING:

        payload = validate_payload(
            component,
            payloads[component],
        )

        if component.startswith("postgres-"):

            if payload["host"] != postgres_host:
                raise ValueError(
                    "Endpoint PostgreSQL non autorise"
                )

            value = build_postgres_url(
                payload["username"],
                payload["password"],
                payload["host"],
                payload["port"],
                payload["dbname"],
            )

        elif component == "redis":

            value = build_redis_url(
                payload["auth_token"],
                redis_host,
            )

        else:

            value = payload["password"]

        objects.append(
            prepare_secret(
                environment,
                component,
                value,
            )
        )

    return objects


def synchronize(
    environment,
    postgres_host,
    redis_host,
    source,
    target,
    dry_run=True,
):
    """Coordination de la synchronisation administrative."""

    validate_environment(environment)
    validate_hostname(postgres_host)
    validate_hostname(redis_host)

    source.validate(environment)
    target.validate(environment)

    payloads = source.read_payloads(environment)

    objects = prepare_objects(
        environment,
        payloads,
        postgres_host,
        redis_host,
    )

    results = []

    for obj in objects:

        target.validate_object(obj)

    for obj in objects:

        if not dry_run:
            target.apply(obj)

        results.append({
            "namespace": obj["metadata"]["namespace"],
            "name": obj["metadata"]["name"],
            "status": "validated" if dry_run else "applied",
        })

    return results
