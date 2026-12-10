import unittest

from secret_sync_config import (
    SECRET_MAPPING,
    validate_environment,
    postgres_options,
    redis_options,
    encode_component,
    source_name,
    destination,
)


class SecretSyncConfigTests(unittest.TestCase):

    def test_test_environment(self):
        validate_environment("test")

    def test_prod_environment(self):
        validate_environment("prod")

    def test_invalid_environment(self):
        with self.assertRaises(ValueError):
            validate_environment("default")

    def test_invalid_component(self):
        with self.assertRaises(ValueError):
            source_name("test", "master")

    def test_secret_count(self):
        self.assertEqual(len(SECRET_MAPPING), 4)

    def test_postgres_tls(self):
        self.assertIn("sslmode=verify-full", postgres_options())

    def test_postgres_ca(self):
        self.assertIn("sslrootcert=", postgres_options())

    def test_redis_tls(self):
        self.assertIn("ssl_cert_reqs=required", redis_options())

    def test_redis_hostname(self):
        self.assertIn("ssl_check_hostname=True", redis_options())

    def test_url_encoding(self):
        self.assertEqual(
            encode_component("demo@:/#"),
            "demo%40%3A%2F%23",
        )

    def test_empty_component(self):
        with self.assertRaises(ValueError):
            encode_component("")

    def test_test_source(self):
        self.assertEqual(
            source_name("test", "postgres-application"),
            "signalo/test/postgres-application",
        )

    def test_prod_source(self):
        self.assertEqual(
            source_name("prod", "redis"),
            "signalo/prod/redis",
        )

    def test_destination(self):
        self.assertEqual(
            destination("test", "postgres-migration"),
            {
                "namespace": "test",
                "name": "db-migrate",
                "key": "DATABASE_URL",
            },
        )

    def test_environment_isolation(self):
        for component in SECRET_MAPPING:
            self.assertNotEqual(
                source_name("test", component),
                source_name("prod", component),
            )

            self.assertNotEqual(
                destination("test", component)["namespace"],
                destination("prod", component)["namespace"],
            )


if __name__ == "__main__":
    unittest.main()
