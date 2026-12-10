import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

from handler import (
    read_key_history,
    execute_key_purge,
)


class RetentionExecutionTests(unittest.TestCase):

    def setUp(self):
        self.now = datetime.now(timezone.utc)
        self.bucket = "example-test-bucket"
        self.key = "photos/example.jpg"

        self.s3 = Mock()
        self.s3.get_object_tagging.return_value = {"TagSet": []}
        self.paginator = Mock()

        self.s3.get_paginator.return_value = (
            self.paginator
        )

    def version(self, version_id, age, latest, key=None):
        return {
            "Key": key or self.key,
            "VersionId": version_id,
            "LastModified": (
                self.now - timedelta(days=age)
            ),
            "IsLatest": latest,
        }

    def test_exact_key_filter(self):
        self.paginator.paginate.return_value = [
            {
                "Versions": [
                    self.version("first", 1200, True),
                    self.version(
                        "other",
                        1300,
                        True,
                        self.key + ".backup",
                    ),
                ]
            }
        ]

        versions, markers = read_key_history(
            self.s3, self.bucket, self.key
        )

        self.assertEqual(len(versions), 1)
        self.assertEqual(versions[0]["VersionId"], "first")
        self.assertEqual(markers, [])

    def test_paginated_history(self):
        self.paginator.paginate.return_value = [
            {
                "Versions": [
                    self.version("current", 1100, True)
                ]
            },
            {
                "Versions": [
                    self.version("previous", 1200, False)
                ]
            },
        ]

        versions, markers = read_key_history(
            self.s3, self.bucket, self.key
        )

        self.assertEqual(len(versions), 2)
        self.assertEqual(markers, [])

    def test_dry_run_never_deletes(self):
        self.paginator.paginate.return_value = [
            {
                "Versions": [
                    self.version("expired", 1200, True)
                ]
            }
        ]

        result = execute_key_purge(
            self.s3,
            self.bucket,
            self.key,
            self.now,
        )

        self.assertEqual(result["eligible_versions"], 1)
        self.assertEqual(result["deleted_versions"], 0)

        self.s3.delete_object.assert_not_called()
        self.s3.delete_objects.assert_not_called()

    def test_unauthorized_prefix(self):
        with self.assertRaises(ValueError):
            read_key_history(
                self.s3,
                self.bucket,
                "private/example.jpg",
            )

        self.paginator.paginate.assert_not_called()

    def test_permanent_deletion(self):
        expired = self.version("expired", 1200, True)

        self.paginator.paginate.side_effect = [
            [{"Versions": [expired]}],
            [{"Versions": [expired]}],
            [],
        ]

        result = execute_key_purge(
            self.s3,
            self.bucket,
            self.key,
            self.now,
            dry_run=False,
        )

        self.assertEqual(result["deleted_versions"], 1)

        self.s3.delete_object.assert_called_once_with(
            Bucket=self.bucket,
            Key=self.key,
            VersionId="expired",
        )

        self.s3.delete_objects.assert_not_called()

    def test_recent_version_not_deleted(self):
        recent = self.version("recent", 10, True)

        self.paginator.paginate.return_value = [
            {"Versions": [recent]}
        ]

        result = execute_key_purge(
            self.s3, self.bucket, self.key,
            self.now, dry_run=False,
        )

        self.assertEqual(result["deleted_versions"], 0)
        self.s3.delete_object.assert_not_called()

    def test_changed_history_blocks_deletion(self):
        expired = self.version("expired", 1200, True)
        preserved = self.version("preserved", 10, False)

        self.paginator.paginate.side_effect = [
            [{"Versions": [expired]}],
            [{"Versions": [expired, preserved]}],
        ]

        result = execute_key_purge(
            self.s3, self.bucket, self.key,
            self.now, dry_run=False,
        )

        self.assertEqual(result["deleted_versions"], 0)
        self.s3.delete_object.assert_not_called()

    def test_delete_api_failure(self):
        expired = self.version("expired", 1200, True)

        self.paginator.paginate.return_value = [
            {"Versions": [expired]}
        ]

        self.s3.delete_object.side_effect = RuntimeError(
            "Simulated S3 failure"
        )

        with self.assertRaises(RuntimeError):
            execute_key_purge(
                self.s3, self.bucket, self.key,
                self.now, dry_run=False,
            )

        self.assertEqual(self.s3.delete_object.call_count, 1)

    def test_unconfirmed_deletion(self):
        expired = self.version("expired", 1200, True)

        self.paginator.paginate.return_value = [
            {"Versions": [expired]}
        ]

        with self.assertRaisesRegex(
            RuntimeError,
            "Suppression de version non confirmee",
        ):
            execute_key_purge(
                self.s3, self.bucket, self.key,
                self.now, dry_run=False,
            )

        self.assertEqual(self.s3.delete_object.call_count, 1)


if __name__ == "__main__":
    unittest.main()
