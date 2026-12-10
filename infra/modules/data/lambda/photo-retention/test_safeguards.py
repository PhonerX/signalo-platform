import unittest
from datetime import datetime, timedelta, timezone
from handler import plan_key_purge


class RetentionSafeguardTests(unittest.TestCase):

    def setUp(self):
        self.now = datetime(2026, 12, 10, tzinfo=timezone.utc)
        self.key = "photos/example.jpg"

    def version(self, version_id="v1", latest=True):
        return {
            "Key": self.key,
            "VersionId": version_id,
            "IsLatest": latest,
            "LastModified": self.now - timedelta(days=1200),
        }

    def check_rejected(self, versions, markers=None):
        with self.assertRaises(ValueError):
            plan_key_purge(
                self.key, versions, markers or [], self.now
            )

    def test_missing_id(self):
        version = self.version()
        del version["VersionId"]
        self.check_rejected([version])

    def test_empty_id(self):
        self.check_rejected([self.version("")])

    def test_none_id(self):
        self.check_rejected([self.version(None)])

    def test_numeric_id(self):
        self.check_rejected([self.version(123)])

    def test_duplicate_ids(self):
        self.check_rejected([
            self.version("v1", True),
            self.version("v1", False),
        ])

    def test_duplicate_marker_id(self):
        self.check_rejected(
            [self.version("v1", False)],
            [self.version("v1", True)],
        )
