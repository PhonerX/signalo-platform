import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

from handler import build_retention_report


class RetentionReportTests(unittest.TestCase):

    def setUp(self):
        self.now = datetime.now(timezone.utc)
        self.s3 = Mock()
        self.s3.get_object_tagging.return_value = {"TagSet": []}
        self.paginator = Mock()

        self.s3.get_paginator.return_value = self.paginator

    def version(self, key, version_id, age, latest):
        return {
            "Key": key,
            "VersionId": version_id,
            "LastModified": self.now - timedelta(days=age),
            "IsLatest": latest,
        }

    def test_history_split_across_pages(self):
        key = "photos/example.jpg"

        self.paginator.paginate.side_effect = [
            [
                {
                    "Versions": [
                        self.version(key, "current", 1100, True)
                    ]
                },
                {
                    "Versions": [
                        self.version(key, "previous", 1200, False)
                    ]
                },
            ],
            [{}],
        ]

        result = build_retention_report(
            self.s3, "test-bucket", self.now
        )

        self.assertEqual(result["scanned_keys"], 1)
        self.assertEqual(result["scanned_versions"], 2)
        self.assertEqual(result["eligible_versions"], 2)
        self.assertEqual(result["invalid_histories"], 0)

    def test_recent_version_preserved(self):
        key = "photos/example.jpg"

        self.paginator.paginate.side_effect = [
            [
                {
                    "Versions": [
                        self.version(key, "recent", 10, True),
                        self.version(key, "old", 1200, False),
                    ]
                }
            ],
            [{}],
        ]

        result = build_retention_report(
            self.s3, "test-bucket", self.now
        )

        self.assertEqual(result["eligible_versions"], 1)
        self.assertEqual(result["preserved_versions"], 1)

    def test_invalid_history_reported(self):
        key = "photos/example.jpg"

        self.paginator.paginate.side_effect = [
            [
                {
                    "Versions": [
                        self.version(key, "first", 1200, True),
                        self.version(key, "second", 1300, True),
                    ]
                }
            ],
            [{}],
        ]

        result = build_retention_report(
            self.s3, "test-bucket", self.now
        )

        self.assertEqual(result["invalid_histories"], 1)
        self.assertEqual(result["eligible_versions"], 0)

    def test_no_deletion(self):
        self.paginator.paginate.return_value = [{}]

        result = build_retention_report(
            self.s3, "test-bucket", self.now
        )

        self.assertEqual(result["deleted_versions"], 0)

        self.s3.delete_object.assert_not_called()
        self.s3.delete_objects.assert_not_called()

    def test_api_failure(self):
        self.paginator.paginate.side_effect = RuntimeError(
            "Simulated AWS failure"
        )

        with self.assertRaises(RuntimeError):
            build_retention_report(
                self.s3, "test-bucket", self.now
            )


if __name__ == "__main__":
    unittest.main()
