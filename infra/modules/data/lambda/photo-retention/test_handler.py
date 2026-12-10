import unittest
from datetime import datetime, timedelta, timezone

from handler import (
    is_allowed_key,
    is_expired,
    select_expired_versions,
)


class PhotoRetentionTests(unittest.TestCase):

    def setUp(self):
        self.now = datetime.now(timezone.utc)

    def test_allowed_photo(self):
        self.assertTrue(is_allowed_key("photos/test.jpg"))

    def test_allowed_thumbnail(self):
        self.assertTrue(is_allowed_key("thumbnails/test.jpg"))

    def test_forbidden_prefix(self):
        self.assertFalse(is_allowed_key("documents/test.pdf"))

    def test_recent_version(self):
        timestamp = self.now - timedelta(days=100)
        self.assertFalse(is_expired(timestamp, self.now))

    def test_before_threshold(self):
        timestamp = self.now - timedelta(days=1094)
        self.assertFalse(is_expired(timestamp, self.now))

    def test_exact_threshold(self):
        timestamp = self.now - timedelta(days=1095)
        self.assertTrue(is_expired(timestamp, self.now))

    def test_old_version(self):
        timestamp = self.now - timedelta(days=1200)
        self.assertTrue(is_expired(timestamp, self.now))

    def test_version_selection(self):
        versions = [
            {
                "Key": "photos/test.jpg",
                "VersionId": "current",
                "LastModified": self.now - timedelta(days=1100),
                "IsLatest": True,
            },
            {
                "Key": "photos/test.jpg",
                "VersionId": "previous",
                "LastModified": self.now - timedelta(days=1200),
                "IsLatest": False,
            },
            {
                "Key": "photos/recent.jpg",
                "VersionId": "recent",
                "LastModified": self.now - timedelta(days=10),
                "IsLatest": True,
            },
            {
                "Key": "documents/test.pdf",
                "VersionId": "forbidden",
                "LastModified": self.now - timedelta(days=1200),
                "IsLatest": True,
            },
        ]

        selected = select_expired_versions(
            versions,
            self.now,
        )

        self.assertEqual(
            [version["VersionId"] for version in selected],
            ["previous", "current"],
        )


if __name__ == "__main__":
    unittest.main()
