"""Tests du coordinateur de synchronisation D-11."""

import json
import unittest

from unittest.mock import Mock
from secret_sync_workflow import synchronize


class CoordinatorTests(unittest.TestCase):

    def setUp(self):

        self.postgres_host = "postgres-test.example.invalid"
        self.redis_host = "redis-test.example.invalid"

        self.source = Mock()
        self.target = Mock()

        fixtures = {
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

        self.source.read_payloads.return_value = {
            key: json.dumps(value)
            for key, value in fixtures.items()
        }

    def run_sync(self, dry_run=True):

        return synchronize(
            "test",
            self.postgres_host,
            self.redis_host,
            self.source,
            self.target,
            dry_run=dry_run,
        )

    def test_dry_run(self):

        results = self.run_sync()

        self.assertEqual(len(results), 4)
        self.target.apply.assert_not_called()

    def test_apply_simulation(self):

        results = self.run_sync(False)

        self.assertEqual(len(results), 4)
        self.assertEqual(self.target.apply.call_count, 4)

    def test_invalid_source_identity(self):

        self.source.validate.side_effect = ValueError()

        with self.assertRaises(ValueError):
            self.run_sync(False)

        self.target.apply.assert_not_called()
        self.source.read_payloads.assert_not_called()

    def test_invalid_destination(self):

        self.target.validate.side_effect = ValueError()

        with self.assertRaises(ValueError):
            self.run_sync(False)

        self.target.apply.assert_not_called()
        self.source.read_payloads.assert_not_called()

    def test_invalid_payload(self):

        self.source.read_payloads.return_value["redis"] = "{}"

        with self.assertRaises(ValueError):
            self.run_sync(False)

        self.target.apply.assert_not_called()

    def test_destination_validation_failure(self):

        self.target.validate_object.side_effect = ValueError()

        with self.assertRaises(ValueError):
            self.run_sync(False)

        self.target.apply.assert_not_called()

    def test_report_contains_only_metadata(self):

        results = self.run_sync()

        for result in results:
            self.assertEqual(
                set(result),
                {"namespace", "name", "status"},
            )


if __name__ == "__main__":
    unittest.main()
