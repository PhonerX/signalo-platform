import json
import unittest

from secret_sync_payload import validate_payload


def fake_postgres():
    return {
        "username": "signalo_app",
        "password": "demo-only-password",
        "host": "postgres.example.invalid",
        "port": 5432,
        "dbname": "signalo",
    }


class SecretPayloadTests(unittest.TestCase):

    def test_application(self):
        payload = fake_postgres()
        self.assertEqual(
            validate_payload(
                "postgres-application",
                json.dumps(payload),
            ),
            payload,
        )

    def test_migration(self):
        payload = fake_postgres()
        payload["username"] = "signalo_migrate"

        self.assertEqual(
            validate_payload(
                "postgres-migration",
                json.dumps(payload),
            ),
            payload,
        )

    def test_master_rejected(self):
        payload = fake_postgres()
        payload["username"] = "signalo_admin"

        with self.assertRaises(ValueError):
            validate_payload(
                "postgres-application",
                json.dumps(payload),
            )

    def test_wrong_role(self):
        with self.assertRaises(ValueError):
            validate_payload(
                "postgres-migration",
                json.dumps(fake_postgres()),
            )

    def test_missing_field(self):
        payload = fake_postgres()
        del payload["password"]

        with self.assertRaises(ValueError):
            validate_payload(
                "postgres-application",
                json.dumps(payload),
            )

    def test_empty_password(self):
        payload = fake_postgres()
        payload["password"] = ""

        with self.assertRaises(ValueError):
            validate_payload(
                "postgres-application",
                json.dumps(payload),
            )

    def test_wrong_database(self):
        payload = fake_postgres()
        payload["dbname"] = "other"

        with self.assertRaises(ValueError):
            validate_payload(
                "postgres-application",
                json.dumps(payload),
            )

    def test_wrong_port(self):
        payload = fake_postgres()
        payload["port"] = 1234

        with self.assertRaises(ValueError):
            validate_payload(
                "postgres-application",
                json.dumps(payload),
            )

    def test_invalid_hostname(self):
        payload = fake_postgres()
        payload["host"] = "https://example.invalid"

        with self.assertRaises(ValueError):
            validate_payload(
                "postgres-application",
                json.dumps(payload),
            )

    def test_redis(self):
        payload = {"auth_token": "a" * 32}

        self.assertEqual(
            validate_payload("redis", json.dumps(payload)),
            payload,
        )

    def test_redis_short_token(self):
        with self.assertRaises(ValueError):
            validate_payload(
                "redis",
                json.dumps({"auth_token": "short"}),
            )

    def test_agent_password(self):
        payload = {"password": "demo-only-password"}

        self.assertEqual(
            validate_payload(
                "agent-password",
                json.dumps(payload),
            ),
            payload,
        )

    def test_invalid_json(self):
        with self.assertRaises(ValueError):
            validate_payload("redis", "invalid-json")

    def test_invalid_json_type(self):
        with self.assertRaises(ValueError):
            validate_payload("redis", "[]")

    def test_unknown_component(self):
        with self.assertRaises(ValueError):
            validate_payload("master", "{}")

    def test_error_does_not_expose_value(self):
        marker = "FICTITIOUS-SENSITIVE-VALUE"

        try:
            validate_payload("redis", marker)
        except ValueError as exc:
            self.assertNotIn(marker, str(exc))
        else:
            self.fail("Erreur attendue")


if __name__ == "__main__":
    unittest.main()
