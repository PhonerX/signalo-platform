"""Tests hors ligne de l'orchestration D-11."""

import json
import unittest

from secret_sync_workflow import prepare_objects


class OrchestrationTests(unittest.TestCase):

    def setUp(self):

        self.postgres_host = "postgres-test.example.invalid"
        self.redis_host = "redis-test.example.invalid"

        self.fixtures = {
            "postgres-application": {
                "username": "signalo_app",
                "password": "demo-only-app",
                "host": self.postgres_host,
                "port": 5432,
                "dbname": "signalo",
            },
            "postgres-migration": {
                "username": "signalo_migrate",
                "password": "demo-only-migrate",
                "host": self.postgres_host,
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

    def prepare(self, environment="test"):

        payloads = {
            component: json.dumps(payload)
            for component, payload in self.fixtures.items()
        }

        return prepare_objects(
            environment,
            payloads,
            self.postgres_host,
            self.redis_host,
        )

    def test_four_objects(self):

        objects = self.prepare()

        self.assertEqual(len(objects), 4)

        self.assertEqual(
            {obj["metadata"]["name"] for obj in objects},
            {"db-app", "db-migrate", "redis", "agent-password"},
        )

        for obj in objects:
            self.assertEqual(
                obj["metadata"]["namespace"],
                "test",
            )

    def test_missing_source(self):

        del self.fixtures["redis"]

        with self.assertRaises(ValueError):
            self.prepare()

    def test_unexpected_source(self):

        self.fixtures["unexpected"] = {}

        with self.assertRaises(ValueError):
            self.prepare()

    def test_invalid_payload(self):

        self.fixtures["agent-password"] = {}

        with self.assertRaises(ValueError):
            self.prepare()

    def test_wrong_postgres_endpoint(self):

        self.fixtures["postgres-application"]["host"] = (
            "postgres-other.example.invalid"
        )

        with self.assertRaises(ValueError):
            self.prepare()

    def test_wrong_database_user(self):

        self.fixtures["postgres-application"]["username"] = (
            "signalo_admin"
        )

        with self.assertRaises(ValueError):
            self.prepare()

    def test_invalid_environment(self):

        with self.assertRaises(ValueError):
            self.prepare("unknown")

    def test_repeatable_preparation(self):

        self.assertEqual(
            self.prepare(),
            self.prepare(),
        )


if __name__ == "__main__":
    unittest.main()
