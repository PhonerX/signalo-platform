import base64
import unittest

from secret_sync_kubernetes import prepare_secret


class KubernetesSecretTests(unittest.TestCase):

    def test_application_secret(self):
        obj = prepare_secret(
            "test",
            "postgres-application",
            "demo-only",
        )

        self.assertEqual(obj["kind"], "Secret")
        self.assertEqual(obj["apiVersion"], "v1")
        self.assertEqual(obj["type"], "Opaque")
        self.assertEqual(obj["metadata"]["name"], "db-app")
        self.assertEqual(obj["metadata"]["namespace"], "test")
        self.assertIn("DATABASE_URL", obj["data"])

    def test_migration_secret(self):
        obj = prepare_secret(
            "test",
            "postgres-migration",
            "demo-only",
        )

        self.assertEqual(
            obj["metadata"]["name"],
            "db-migrate",
        )

        self.assertIn("DATABASE_URL", obj["data"])

    def test_redis_secret(self):
        obj = prepare_secret(
            "test",
            "redis",
            "demo-only",
        )

        self.assertEqual(obj["metadata"]["name"], "redis")
        self.assertIn("REDIS_URL", obj["data"])

    def test_agent_secret(self):
        obj = prepare_secret(
            "test",
            "agent-password",
            "demo-only",
        )

        self.assertEqual(
            obj["metadata"]["name"],
            "agent-password",
        )

        self.assertIn("AGENT_PASSWORD", obj["data"])

    def test_production_namespace(self):
        obj = prepare_secret(
            "prod",
            "redis",
            "demo-only",
        )

        self.assertEqual(
            obj["metadata"]["namespace"],
            "prod",
        )

    def test_invalid_namespace(self):
        with self.assertRaises(ValueError):
            prepare_secret(
                "default",
                "redis",
                "demo-only",
            )

    def test_unknown_component(self):
        with self.assertRaises(ValueError):
            prepare_secret(
                "test",
                "master",
                "demo-only",
            )

    def test_empty_value(self):
        with self.assertRaises(ValueError):
            prepare_secret("test", "redis", "")

    def test_invalid_value_type(self):
        with self.assertRaises(ValueError):
            prepare_secret("test", "redis", None)

    def test_base64_roundtrip(self):
        value = "demo@:/#?%+ &"

        obj = prepare_secret(
            "test",
            "agent-password",
            value,
        )

        decoded = base64.b64decode(
            obj["data"]["AGENT_PASSWORD"]
        ).decode("utf-8")

        self.assertEqual(decoded, value)

    def test_no_string_data(self):
        obj = prepare_secret(
            "test",
            "redis",
            "demo-only",
        )

        self.assertNotIn("stringData", obj)

    def test_no_last_applied_annotation(self):
        obj = prepare_secret(
            "test",
            "redis",
            "demo-only",
        )

        self.assertNotIn(
            "annotations",
            obj["metadata"],
        )

    def test_namespace_isolation(self):
        for component in (
            "postgres-application",
            "postgres-migration",
            "redis",
            "agent-password",
        ):
            test = prepare_secret(
                "test", component, "demo-only"
            )

            prod = prepare_secret(
                "prod", component, "demo-only"
            )

            self.assertNotEqual(
                test["metadata"]["namespace"],
                prod["metadata"]["namespace"],
            )


if __name__ == "__main__":
    unittest.main()
