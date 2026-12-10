"""Simulation locale du processus de synchronisation D-11."""

import base64
import json
import unittest

from urllib.parse import urlsplit, parse_qs, unquote

from secret_sync_config import (
    SECRET_MAPPING,
    build_postgres_url,
    build_redis_url,
)

from secret_sync_payload import validate_payload
from secret_sync_kubernetes import prepare_secret


class SynchronizationWorkflowTests(unittest.TestCase):

    def test_complete_workflow(self):

        for environment in ("test", "prod"):

            with self.subTest(environment=environment):

                postgres_host = (
                    f"postgres-{environment}.example.invalid"
                )

                redis_host = (
                    f"redis-{environment}.example.invalid"
                )

                password = "demo-only@:/#%"

                fixtures = {
                    "postgres-application": {
                        "username": "signalo_app",
                        "password": password,
                        "host": postgres_host,
                        "port": 5432,
                        "dbname": "signalo",
                    },
                    "postgres-migration": {
                        "username": "signalo_migrate",
                        "password": password,
                        "host": postgres_host,
                        "port": 5432,
                        "dbname": "signalo",
                    },
                    "redis": {
                        "auth_token": "a" * 32,
                    },
                    "agent-password": {
                        "password": "demo-only-agent",
                    },
                }

                objects = []

                for component in SECRET_MAPPING:

                    payload = validate_payload(
                        component,
                        json.dumps(fixtures[component]),
                    )

                    if component.startswith("postgres-"):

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

                    obj = prepare_secret(
                        environment,
                        component,
                        value,
                    )

                    objects.append(obj)

                    self.assertEqual(
                        obj["metadata"]["namespace"],
                        environment,
                    )

                    self.assertNotIn("stringData", obj)

                    name, key = SECRET_MAPPING[component]

                    self.assertEqual(
                        obj["metadata"]["name"],
                        name,
                    )

                    decoded = base64.b64decode(
                        obj["data"][key]
                    ).decode("utf-8")

                    self.assertEqual(decoded, value)

                    if component.startswith("postgres-"):

                        parsed = urlsplit(decoded)

                        self.assertEqual(
                            parsed.hostname,
                            postgres_host,
                        )

                        self.assertEqual(
                            unquote(parsed.password),
                            password,
                        )

                        self.assertEqual(
                            parse_qs(parsed.query)["sslmode"],
                            ["verify-full"],
                        )

                    elif component == "redis":

                        parsed = urlsplit(decoded)

                        self.assertEqual(
                            parsed.scheme,
                            "rediss",
                        )

                        self.assertEqual(
                            parsed.hostname,
                            redis_host,
                        )

                self.assertEqual(len(objects), 4)

                self.assertEqual(
                    {
                        obj["metadata"]["name"]
                        for obj in objects
                    },
                    {
                        "db-app",
                        "db-migrate",
                        "redis",
                        "agent-password",
                    },
                )


if __name__ == "__main__":
    unittest.main()
