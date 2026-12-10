import unittest

from urllib.parse import urlsplit, parse_qs, unquote

from secret_sync_config import (
    build_postgres_url,
    build_redis_url,
    validate_hostname,
    validate_port,
)


class ConnectionURLTests(unittest.TestCase):

    def test_postgres_application(self):
        url = build_postgres_url(
            "signalo_app",
            "demo-password",
            "postgres.example.invalid",
        )

        parsed = urlsplit(url)

        self.assertEqual(parsed.scheme, "postgresql")
        self.assertEqual(parsed.username, "signalo_app")
        self.assertEqual(parsed.hostname, "postgres.example.invalid")
        self.assertEqual(parsed.port, 5432)
        self.assertEqual(parsed.path, "/signalo")

    def test_postgres_migration(self):
        url = build_postgres_url(
            "signalo_migrate",
            "demo-password",
            "postgres.example.invalid",
        )

        self.assertEqual(
            urlsplit(url).username,
            "signalo_migrate",
        )

    def test_postgres_tls(self):
        url = build_postgres_url(
            "signalo_app",
            "demo-password",
            "postgres.example.invalid",
        )

        options = parse_qs(urlsplit(url).query)

        self.assertEqual(
            options["sslmode"],
            ["verify-full"],
        )

    def test_postgres_ca(self):
        url = build_postgres_url(
            "signalo_app",
            "demo-password",
            "postgres.example.invalid",
        )

        options = parse_qs(urlsplit(url).query)

        self.assertEqual(
            options["sslrootcert"],
            ["/etc/ssl/certs/rds-global-bundle.pem"],
        )

    def test_postgres_password_encoding(self):
        password = "demo@:/#?%+ &"

        url = build_postgres_url(
            "signalo_app",
            password,
            "postgres.example.invalid",
        )

        self.assertEqual(
            unquote(urlsplit(url).password),
            password,
        )

    def test_postgres_master_rejected(self):
        with self.assertRaises(ValueError):
            build_postgres_url(
                "signalo_admin",
                "demo-password",
                "postgres.example.invalid",
            )

    def test_postgres_wrong_database(self):
        with self.assertRaises(ValueError):
            build_postgres_url(
                "signalo_app",
                "demo-password",
                "postgres.example.invalid",
                database="other",
            )

    def test_postgres_empty_password(self):
        with self.assertRaises(ValueError):
            build_postgres_url(
                "signalo_app",
                "",
                "postgres.example.invalid",
            )

    def test_redis_connection(self):
        url = build_redis_url(
            "demo-token",
            "redis.example.invalid",
        )

        parsed = urlsplit(url)

        self.assertEqual(parsed.scheme, "rediss")
        self.assertEqual(parsed.hostname, "redis.example.invalid")
        self.assertEqual(parsed.port, 6379)
        self.assertEqual(parsed.path, "/0")

    def test_redis_certificate_verification(self):
        url = build_redis_url(
            "demo-token",
            "redis.example.invalid",
        )

        options = parse_qs(urlsplit(url).query)

        self.assertEqual(
            options["ssl_cert_reqs"],
            ["required"],
        )

    def test_redis_hostname_verification(self):
        url = build_redis_url(
            "demo-token",
            "redis.example.invalid",
        )

        options = parse_qs(urlsplit(url).query)

        self.assertEqual(
            options["ssl_check_hostname"],
            ["True"],
        )

    def test_redis_token_encoding(self):
        token = "demo@:/#?%+ &"

        url = build_redis_url(
            token,
            "redis.example.invalid",
        )

        self.assertEqual(
            unquote(urlsplit(url).password),
            token,
        )

    def test_redis_empty_token(self):
        with self.assertRaises(ValueError):
            build_redis_url(
                "",
                "redis.example.invalid",
            )

    def test_invalid_hostname(self):
        for hostname in (
            "",
            "https://example.invalid",
            "example.invalid/path",
            "example.invalid@other.invalid",
            "example invalid",
        ):
            with self.subTest(hostname=hostname):
                with self.assertRaises(ValueError):
                    validate_hostname(hostname)

    def test_invalid_port(self):
        for port in (0, -1, 65536, "5432", True):
            with self.subTest(port=port):
                with self.assertRaises(ValueError):
                    validate_port(port)


if __name__ == "__main__":
    unittest.main()
