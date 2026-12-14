"""Tests hors ligne du contexte de production."""

import copy
import importlib.util
import unittest

from pathlib import Path
from unittest.mock import Mock, patch


SPEC = importlib.util.spec_from_file_location(
    "credential_runtime",
    Path(__file__).with_name(
        "init-signalo-prod-credentials.py"
    ),
)

runtime = importlib.util.module_from_spec(SPEC)

SPEC.loader.exec_module(runtime)


ACCOUNT = "123456789012"

RDS_HOST = (
    "signalo-prod-postgres.example."
    "eu-west-3.rds.amazonaws.com"
)

REDIS_HOST = (
    "master.signalo-prod-redis.example."
    "euw3.cache.amazonaws.com"
)

MASTER_ARN = (
    "arn:aws:secretsmanager:eu-west-3:"
    f"{ACCOUNT}:secret:rds!db-example-ABC123"
)


class RuntimeTests(unittest.TestCase):

    def setUp(self):

        self.session = Mock()

        self.clients = {
            service: Mock()
            for service in (
                "sts",
                "rds",
                "elasticache",
            )
        }

        self.session.client.side_effect = (
            lambda service: self.clients[service]
        )

        self.clients[
            "sts"
        ].get_caller_identity.return_value = {
            "Account": ACCOUNT,
        }

        self.instance = {
            "DBInstanceIdentifier":
                "signalo-prod-postgres",
            "DBInstanceArn":
                f"arn:aws:rds:eu-west-3:{ACCOUNT}:"
                "db:signalo-prod-postgres",
            "DBInstanceStatus": "available",
            "Engine": "postgres",
            "PubliclyAccessible": False,
            "StorageEncrypted": True,
            "MultiAZ": True,
            "MasterUsername": "signalo_admin",
            "Endpoint": {
                "Address": RDS_HOST,
                "Port": 5432,
            },
            "MasterUserSecret": {
                "SecretStatus": "active",
                "SecretArn": MASTER_ARN,
            },
        }

        self.group = {
            "ReplicationGroupId":
                "signalo-prod-redis",
            "ARN":
                f"arn:aws:elasticache:eu-west-3:{ACCOUNT}:"
                "replicationgroup:signalo-prod-redis",
            "Status": "available",
            "TransitEncryptionEnabled": True,
            "AtRestEncryptionEnabled": True,
            "AuthTokenEnabled": True,
            "AutomaticFailover": "enabled",
            "MultiAZ": "enabled",
            "ClusterEnabled": False,
            "MemberClusters": ["node-1", "node-2"],
            "NodeGroups": [{
                "PrimaryEndpoint": {
                    "Address": REDIS_HOST,
                    "Port": 6379,
                }
            }],
        }

        self.clients[
            "rds"
        ].describe_db_instances.return_value = {
            "DBInstances": [self.instance],
        }

        self.clients[
            "elasticache"
        ].describe_replication_groups.return_value = {
            "ReplicationGroups": [self.group],
        }

    def resolve(self):

        return runtime.resolve_resources(
            self.session,
            ACCOUNT,
        )

    def test_ressources_conformes(self):

        self.assertEqual(
            self.resolve(),
            (RDS_HOST, REDIS_HOST, MASTER_ARN),
        )

    def test_autre_compte(self):

        self.clients[
            "sts"
        ].get_caller_identity.return_value = {
            "Account": "999999999999",
        }

        with self.assertRaises(ValueError):

            self.resolve()

        self.clients[
            "rds"
        ].describe_db_instances.assert_not_called()

    def test_postgres_non_conforme(self):

        original = copy.deepcopy(self.instance)

        for key, value in (
            ("PubliclyAccessible", True),
            ("StorageEncrypted", False),
            ("MultiAZ", False),
            ("DBInstanceStatus", "creating"),
            ("Engine", "mysql"),
            ("MasterUsername", "autre"),
            ("DBInstanceIdentifier", "signalo-test-postgres"),
            ("DBInstanceArn", "arn-invalide"),
        ):

            with self.subTest(key=key):

                self.instance.clear()
                self.instance.update(copy.deepcopy(original))
                self.instance[key] = value

                with self.assertRaises(ValueError):

                    self.resolve()

    def test_redis_non_conforme(self):

        original = copy.deepcopy(self.group)

        for key, value in (
            ("TransitEncryptionEnabled", False),
            ("AtRestEncryptionEnabled", False),
            ("AuthTokenEnabled", False),
            ("AutomaticFailover", "disabled"),
            ("MultiAZ", "disabled"),
            ("ClusterEnabled", True),
            ("MemberClusters", ["node-1"]),
            ("Status", "creating"),
            ("ReplicationGroupId", "signalo-test-redis"),
            ("ARN", "arn-invalide"),
        ):

            with self.subTest(key=key):

                self.group.clear()
                self.group.update(copy.deepcopy(original))
                self.group[key] = value

                with self.assertRaises(ValueError):

                    self.resolve()

    def test_endpoint_postgres_recette(self):

        self.instance["Endpoint"]["Address"] = (
            "signalo-test-postgres.example"
        )

        with self.assertRaises(ValueError):

            self.resolve()

    def test_endpoint_redis_recette(self):

        self.group["NodeGroups"][0][
            "PrimaryEndpoint"
        ]["Address"] = (
            "master.signalo-test-redis.example"
        )

        with self.assertRaises(ValueError):

            self.resolve()

    def test_port_postgres(self):

        self.instance["Endpoint"]["Port"] = 3306

        with self.assertRaises(ValueError):

            self.resolve()

    def test_port_redis(self):

        self.group["NodeGroups"][0][
            "PrimaryEndpoint"
        ]["Port"] = 6380

        with self.assertRaises(ValueError):

            self.resolve()

    def test_secret_admin_invalide(self):

        self.instance[
            "MasterUserSecret"
        ]["SecretArn"] = "arn-invalide"

        with self.assertRaises(ValueError):

            self.resolve()

    def test_secret_admin_indisponible(self):

        self.instance[
            "MasterUserSecret"
        ]["SecretStatus"] = "creating"

        with self.assertRaises(ValueError):

            self.resolve()

    @patch.object(runtime.psycopg, "connect")
    def test_postgres_tls(self, connect):

        database = runtime.ProductionDatabase(
            Mock(),
            RDS_HOST,
            REDIS_HOST,
            "/validation/ca.pem",
        )

        database.connect(
            "signalo_app",
            "validation-locale",
        )

        options = connect.call_args.kwargs

        self.assertEqual(options["host"], RDS_HOST)
        self.assertEqual(options["sslmode"], "verify-full")
        self.assertEqual(
            options["sslrootcert"],
            "/validation/ca.pem",
        )

        self.assertEqual(
            options["gssencmode"],
            "disable",
        )

    @patch.object(runtime.redis, "Redis")
    def test_redis_tls(self, redis_class):

        client = redis_class.return_value

        client.ping.return_value = True

        database = runtime.ProductionDatabase(
            Mock(),
            RDS_HOST,
            REDIS_HOST,
            "/validation/ca.pem",
        )

        self.assertTrue(
            database.verify_redis("validation-locale")
        )

        options = redis_class.call_args.kwargs

        self.assertTrue(options["ssl"])
        self.assertTrue(options["ssl_check_hostname"])

        self.assertEqual(
            options["ssl_cert_reqs"],
            runtime.ssl.CERT_REQUIRED,
        )

        self.assertEqual(
            options["host"],
            REDIS_HOST,
        )

        client.close.assert_called_once()

    @patch.object(runtime.redis, "Redis")
    def test_redis_echec_authentification(
        self, redis_class
    ):

        client = redis_class.return_value

        client.ping.side_effect = (
            RuntimeError("Refus controle")
        )

        database = runtime.ProductionDatabase(
            Mock(),
            RDS_HOST,
            REDIS_HOST,
            "/validation/ca.pem",
        )

        with self.assertRaises(RuntimeError):

            database.verify_redis("validation-locale")

        client.close.assert_called_once()


if __name__ == "__main__":

    unittest.main()
