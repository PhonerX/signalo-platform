#!/usr/bin/env python3

import base64
import json

from secret_sync_config import (
    build_postgres_url,
    build_redis_url,
)
from secret_sync_payload import validate_payload
from secret_sync_kubernetes import prepare_secret


def check(environment, component, payload, value,
          expected_name, expected_key):

    validate_payload(component, json.dumps(payload))

    secret = prepare_secret(environment, component, value)

    assert secret["metadata"]["namespace"] == environment
    assert secret["metadata"]["name"] == expected_name
    assert secret["kind"] == "Secret"
    assert secret["type"] == "Opaque"
    assert "annotations" not in secret["metadata"]
    assert set(secret["data"]) == {expected_key}

    decoded = base64.b64decode(
        secret["data"][expected_key]
    ).decode()

    assert decoded == value

    print(f"PASS: {environment}/{expected_name}")


for environment in ("test", "prod"):

    pg_host = f"postgres-{environment}.example.invalid"
    redis_host = f"redis-{environment}.example.invalid"

    for component, username, name in (
        ("postgres-application", "signalo_app", "db-app"),
        ("postgres-migration", "signalo_migrate", "db-migrate"),
    ):
        payload = {
            "username": username,
            "password": "fictional-example-password",
            "host": pg_host,
            "port": 5432,
            "dbname": "signalo",
        }

        value = build_postgres_url(
            username,
            payload["password"],
            pg_host,
        )

        assert "sslmode=verify-full" in value

        check(
            environment,
            component,
            payload,
            value,
            name,
            "DATABASE_URL",
        )

    token = "fictional-example-token"
    value = build_redis_url(token, redis_host)

    assert value.startswith("rediss://")
    assert "ssl_cert_reqs=required" in value
    assert "ssl_check_hostname=True" in value

    check(
        environment,
        "redis",
        {"auth_token": token},
        value,
        "redis",
        "REDIS_URL",
    )

    check(
        environment,
        "agent-password",
        {"password": "fictional-agent-password"},
        "fictional-agent-password",
        "agent-password",
        "AGENT_PASSWORD",
    )

print("PASS: 8 offline synchronization controls")


# Regression : format historique du port PostgreSQL.

port_controls = 0

for component, username in (
    ("postgres-application", "signalo_app"),
    ("postgres-migration", "signalo_migrate"),
):

    for port in (5432, "5432"):

        payload = {
            "username": username,
            "password": "fictional-example-password",
            "host": "postgres-test.example.invalid",
            "port": port,
            "dbname": "signalo",
        }

        normalized = validate_payload(
            component,
            json.dumps(payload),
        )

        assert type(normalized["port"]) is int
        assert normalized["port"] == 5432

        port_controls += 1

        print(
            f"PASS: {component} - "
            f"port {port!r} normalise"
        )

    for port in (
        5433,
        "5433",
        "05432",
        " 5432",
        "5432 ",
        "5432.0",
        "",
        True,
        False,
        None,
        5432.0,
        [],
        {},
    ):

        payload = {
            "username": username,
            "password": "fictional-example-password",
            "host": "postgres-test.example.invalid",
            "port": port,
            "dbname": "signalo",
        }

        try:
            validate_payload(
                component,
                json.dumps(payload),
            )
        except ValueError:
            port_controls += 1
            print(
                f"PASS: {component} - "
                f"port {port!r} refuse"
            )
        else:
            raise AssertionError(
                "Port non autorise accepte"
            )

assert port_controls == 30

print("SUCCESS: 30 controles de regression du port PostgreSQL")
print("SUCCESS: 38 controles de synchronisation hors ligne")
