import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, call

from handler import scan_versions


class PhotoScanTests(unittest.TestCase):

    def setUp(self):
        self.now = datetime.now(timezone.utc)
        self.s3 = Mock()
        self.paginator = Mock()

        self.s3.get_paginator.return_value = self.paginator

    def version(self, key, age, latest=True):
        return {
            "Key": key,
            "VersionId": "example-version",
            "LastModified": self.now - timedelta(days=age),
            "IsLatest": latest,
        }

    def test_empty_bucket(self):
        self.paginator.paginate.return_value = [{}]

        result = scan_versions(
            self.s3, "test-bucket", self.now
        )

        self.assertEqual(result["scanned_versions"], 0)
        self.assertEqual(result["expired_versions"], 0)

    def test_multiple_pages_and_prefixes(self):
        self.paginator.paginate.side_effect = [
            [
                {
                    "Versions": [
                        self.version("photos/a.jpg", 1200),
                    ]
                },
                {
                    "Versions": [
                        self.version("photos/b.jpg", 10),
                    ]
                },
            ],
            [
                {
                    "Versions": [
                        self.version(
                            "thumbnails/a.jpg", 1100, False
                        ),
                    ]
                },
            ],
        ]

        result = scan_versions(
            self.s3, "test-bucket", self.now
        )

        self.assertEqual(result["scanned_versions"], 3)
        self.assertEqual(result["expired_versions"], 2)
        self.assertEqual(result["expired_current_versions"], 1)
        self.assertEqual(result["expired_noncurrent_versions"], 1)
        self.assertEqual(result["preserved_versions"], 1)

        self.paginator.paginate.assert_has_calls([
            call(Bucket="test-bucket", Prefix="photos/"),
            call(Bucket="test-bucket", Prefix="thumbnails/"),
        ])

    def test_forbidden_prefix(self):
        self.paginator.paginate.return_value = [
            {
                "Versions": [
                    self.version("documents/a.pdf", 1200),
                ]
            }
        ]

        result = scan_versions(
            self.s3, "test-bucket", self.now
        )

        self.assertEqual(result["scanned_versions"], 0)

    def test_delete_marker_preserved(self):
        self.paginator.paginate.side_effect = [
            [
                {
                    "DeleteMarkers": [
                        {
                            "Key": "photos/deleted.jpg",
                            "VersionId": "marker",
                            "IsLatest": True,
                        }
                    ]
                }
            ],
            [{}],
        ]

        result = scan_versions(
            self.s3, "test-bucket", self.now
        )

        self.assertEqual(result["delete_markers"], 1)
        self.s3.delete_object.assert_not_called()
        self.s3.delete_objects.assert_not_called()

    def test_expired_version_not_deleted(self):
        self.paginator.paginate.side_effect = [
            [
                {
                    "Versions": [
                        self.version("photos/old.jpg", 1200),
                    ]
                }
            ],
            [{}],
        ]

        result = scan_versions(
            self.s3, "test-bucket", self.now
        )

        self.assertEqual(result["expired_versions"], 1)
        self.s3.delete_object.assert_not_called()
        self.s3.delete_objects.assert_not_called()

    def test_api_failure(self):
        self.paginator.paginate.side_effect = RuntimeError(
            "Simulated AWS failure"
        )

        with self.assertRaises(RuntimeError):
            scan_versions(
                self.s3, "test-bucket", self.now
            )


if __name__ == "__main__":
    unittest.main()
