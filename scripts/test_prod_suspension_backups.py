"""Tests du controle des sauvegardes de production."""

import importlib.util
import unittest

from pathlib import Path
from unittest.mock import Mock


SPEC = importlib.util.spec_from_file_location(
    "backups",
    Path(__file__).with_name(
        "check-prod-suspension-backups.py"
    ),
)

backups = importlib.util.module_from_spec(SPEC)

SPEC.loader.exec_module(backups)


ACCOUNT = "123456789012"

RDS_NAME = (
    "signalo-prod-postgres-backup-20261214-120000"
)

REDIS_NAME = (
    "signalo-prod-redis-backup-20261214-120000"
)

RDS_PREFIX = (
    f"arn:aws:rds:eu-west-3:{ACCOUNT}:"
)

REDIS_PREFIX = (
    f"arn:aws:elasticache:eu-west-3:{ACCOUNT}:"
)


class BackupTests(unittest.TestCase):

    def setUp(self):

        self.instance = {
            "DBInstanceArn":
                RDS_PREFIX + "db:signalo-prod-postgres",
            "DBInstanceStatus": "available",
            "StorageEncrypted": True,
            "PubliclyAccessible": False,
            "DbiResourceId": "db-validation",
            "KmsKeyId": "validation-key",
        }

        self.rds = {
            "DBSnapshotArn":
                RDS_PREFIX + "snapshot:" + RDS_NAME,
            "DBSnapshotIdentifier": RDS_NAME,
            "DBInstanceIdentifier":
                "signalo-prod-postgres",
            "DbiResourceId": "db-validation",
            "Status": "available",
            "PercentProgress": 100,
            "SnapshotType": "manual",
            "Encrypted": True,
            "Engine": "postgres",
            "KmsKeyId": "validation-key",
        }

        self.group = {
            "ARN": REDIS_PREFIX +
                "replicationgroup:signalo-prod-redis",
            "Status": "available",
            "AtRestEncryptionEnabled": True,
            "TransitEncryptionEnabled": True,
        }

        self.redis = {
            "ARN": REDIS_PREFIX +
                "snapshot:" + REDIS_NAME,
            "SnapshotName": REDIS_NAME,
            "ReplicationGroupId": "signalo-prod-redis",
            "SnapshotStatus": "available",
            "SnapshotSource": "manual",
            "Engine": "redis",
        }

    def check_rds(self):

        return backups.validate_rds(
            self.instance,
            self.rds,
            ACCOUNT,
            RDS_NAME,
        )

    def check_redis(self):

        return backups.validate_redis(
            self.group,
            self.redis,
            ACCOUNT,
            REDIS_NAME,
        )

    def test_rds_conforme(self):

        self.assertTrue(self.check_rds())

    def test_redis_conforme(self):

        self.assertTrue(self.check_redis())

    def test_noms_conformes(self):

        backups.validate_names(RDS_NAME, REDIS_NAME)

    def test_nom_rds_recette(self):

        with self.assertRaises(ValueError):

            backups.validate_names(
                "signalo-test-postgres-backup",
                REDIS_NAME,
            )

    def test_nom_redis_recette(self):

        with self.assertRaises(ValueError):

            backups.validate_names(
                RDS_NAME,
                "signalo-test-redis-backup",
            )

    def test_rds_non_conforme(self):

        for key, value in (
            ("Status", "creating"),
            ("PercentProgress", 99),
            ("SnapshotType", "automated"),
            ("Encrypted", False),
            ("Engine", "mysql"),
            ("KmsKeyId", "autre-cle"),
            ("DbiResourceId", "db-autre"),
            ("DBSnapshotIdentifier", "autre"),
            ("DBSnapshotArn", "arn-invalide"),
            ("DBInstanceIdentifier", "signalo-test-postgres"),
        ):

            with self.subTest(key=key):

                original = self.rds[key]
                self.rds[key] = value

                with self.assertRaises(ValueError):

                    self.check_rds()

                self.rds[key] = original

    def test_instance_rds_non_conforme(self):

        for key, value in (
            ("PubliclyAccessible", True),
            ("StorageEncrypted", False),
            ("DBInstanceStatus", "creating"),
            ("DBInstanceArn", "arn-invalide"),
            ("DbiResourceId", None),
        ):

            with self.subTest(key=key):

                original = self.instance[key]
                self.instance[key] = value

                with self.assertRaises(ValueError):

                    self.check_rds()

                self.instance[key] = original

    def test_redis_non_conforme(self):

        for key, value in (
            ("SnapshotStatus", "creating"),
            ("SnapshotSource", "system"),
            ("SnapshotName", "autre"),
            ("ARN", "arn-invalide"),
            ("ReplicationGroupId", "signalo-test-redis"),
            ("Engine", "memcached"),
        ):

            with self.subTest(key=key):

                original = self.redis[key]
                self.redis[key] = value

                with self.assertRaises(ValueError):

                    self.check_redis()

                self.redis[key] = original

    def test_groupe_redis_non_conforme(self):

        for key, value in (
            ("Status", "creating"),
            ("AtRestEncryptionEnabled", False),
            ("TransitEncryptionEnabled", False),
            ("ARN", "arn-invalide"),
        ):

            with self.subTest(key=key):

                original = self.group[key]
                self.group[key] = value

                with self.assertRaises(ValueError):

                    self.check_redis()

                self.group[key] = original

    def test_kms_redis_conforme(self):

        self.group["KmsKeyId"] = "validation-key"
        self.redis["KmsKeyId"] = "validation-key"

        self.assertTrue(self.check_redis())

    def test_kms_redis_incoherent(self):

        self.group["KmsKeyId"] = "validation-key"
        self.redis["KmsKeyId"] = "autre-cle"

        with self.assertRaises(ValueError):

            self.check_redis()

    def test_ressource_absente(self):

        with self.assertRaises(ValueError):

            backups.single([])

    def test_ressources_multiples(self):

        with self.assertRaises(ValueError):

            backups.single([{}, {}])

    def test_region_invalide(self):

        session = Mock()
        session.region_name = "us-east-1"

        with self.assertRaises(ValueError):

            backups.verify_backups(
                session,
                ACCOUNT,
                RDS_NAME,
                REDIS_NAME,
                "2020-01-01T00:00:00Z",
            )

        session.client.assert_not_called()

    def test_compte_invalide(self):

        session = Mock()

        with self.assertRaises(ValueError):

            backups.verify_backups(
                session,
                "invalide",
                RDS_NAME,
                REDIS_NAME,
                "2020-01-01T00:00:00Z",
            )

        session.client.assert_not_called()

    def test_autre_compte(self):

        session = Mock()
        session.region_name = "eu-west-3"

        session.client.return_value \
            .get_caller_identity.return_value = {
                "Account": "999999999999"
            }

        with self.assertRaises(ValueError):

            backups.verify_backups(
                session,
                ACCOUNT,
                RDS_NAME,
                REDIS_NAME,
                "2020-01-01T00:00:00Z",
            )

        session.client.assert_called_once_with("sts")


class FreshnessTests(unittest.TestCase):

    def setUp(self):

        self.start = "2026-12-14T12:00:00Z"
        self.now = "2026-12-14T12:30:00Z"

        self.rds = {
            "SnapshotCreateTime":
                "2026-12-14T12:05:00Z",
        }

        self.redis = {
            "NodeSnapshots": [
                {
                    "SnapshotCreateTime":
                        "2026-12-14T12:10:00Z",
                }
            ]
        }

    def check(self):

        return backups.validate_freshness(
            self.rds,
            self.redis,
            self.start,
            self.now,
        )

    def reject(self):

        with self.assertRaises(ValueError):

            self.check()

    def test_sauvegardes_recentes(self):

        self.assertTrue(self.check())

    def test_snapshot_rds_ancien(self):

        self.rds["SnapshotCreateTime"] = (
            "2026-12-14T11:59:59Z"
        )

        self.reject()

    def test_snapshot_redis_ancien(self):

        self.redis["NodeSnapshots"][0][
            "SnapshotCreateTime"
        ] = "2026-12-14T11:59:59Z"

        self.reject()

    def test_un_noeud_redis_ancien(self):

        self.redis["NodeSnapshots"].append({
            "SnapshotCreateTime":
                "2026-12-14T11:55:00Z",
        })

        self.reject()

    def test_snapshot_rds_futur(self):

        self.rds["SnapshotCreateTime"] = (
            "2026-12-14T12:31:00Z"
        )

        self.reject()

    def test_snapshot_redis_futur(self):

        self.redis["NodeSnapshots"][0][
            "SnapshotCreateTime"
        ] = "2026-12-14T12:31:00Z"

        self.reject()

    def test_maintenance_future(self):

        self.start = "2026-12-14T13:00:00Z"

        self.reject()

    def test_horodatage_rds_absent(self):

        del self.rds["SnapshotCreateTime"]

        self.reject()

    def test_horodatages_redis_absents(self):

        del self.redis["NodeSnapshots"]

        self.reject()

    def test_liste_redis_vide(self):

        self.redis["NodeSnapshots"] = []

        self.reject()

    def test_horodatage_noeud_absent(self):

        self.redis["NodeSnapshots"][0].clear()

        self.reject()

    def test_horodatage_sans_fuseau(self):

        self.start = "2026-12-14T12:00:00"

        self.reject()

    def test_fuseaux_equivalents(self):

        self.start = "2026-12-14T13:00:00+01:00"

        self.assertTrue(self.check())

    def test_copie_snapshot_rds(self):

        self.rds["SourceDBSnapshotIdentifier"] = (
            "snapshot-anterieur"
        )

        self.reject()

    def test_limites_inclusives(self):

        self.rds["SnapshotCreateTime"] = self.start

        self.redis["NodeSnapshots"][0][
            "SnapshotCreateTime"
        ] = self.now

        self.assertTrue(self.check())


if __name__ == "__main__":

    unittest.main()
