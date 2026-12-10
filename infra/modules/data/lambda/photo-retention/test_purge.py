import unittest
from datetime import datetime, timedelta, timezone

from handler import plan_key_purge


class PhotoPurgeTests(unittest.TestCase):

    def setUp(self):
        self.now = datetime.now(timezone.utc)
        self.key = "photos/example.jpg"

    def version(self, version_id, age, latest=False):
        return {
            "Key": self.key,
            "VersionId": version_id,
            "LastModified": self.now - timedelta(days=age),
            "IsLatest": latest,
        }

    def test_recent_current_preserved(self):
        versions = [
            self.version("recent", 100, True),
            self.version("old", 1200),
        ]

        result = plan_key_purge(
            self.key, versions, [], self.now
        )

        self.assertEqual(result["version_ids"], ["old"])
        self.assertEqual(result["preserved_versions"], 1)

    def test_all_expired_current_last(self):
        versions = [
            self.version("current", 1100, True),
            self.version("previous", 1200),
            self.version("oldest", 1300),
        ]

        result = plan_key_purge(
            self.key, versions, [], self.now
        )

        self.assertEqual(
            result["version_ids"],
            ["oldest", "previous", "current"],
        )

    def test_current_blocked_if_recent_version_exists(self):
        versions = [
            self.version("current", 1200, True),
            self.version("retained", 100),
        ]

        result = plan_key_purge(
            self.key, versions, [], self.now
        )

        self.assertEqual(result["version_ids"], [])
        self.assertEqual(
            result["blocked_current_versions"], 1
        )

    def test_delete_marker_preserved(self):
        versions = [
            self.version("old", 1200),
        ]

        markers = [{
            "Key": self.key,
            "VersionId": "delete-marker",
            "IsLatest": True,
        }]

        result = plan_key_purge(
            self.key, versions, markers, self.now
        )

        self.assertEqual(result["version_ids"], ["old"])
        self.assertEqual(result["preserved_markers"], 1)

    def test_empty_history(self):
        result = plan_key_purge(
            self.key, [], [], self.now
        )

        self.assertEqual(result["version_ids"], [])

    def test_unauthorized_prefix(self):
        with self.assertRaises(ValueError):
            plan_key_purge(
                "documents/example.pdf", [], [], self.now
            )

    def test_mixed_keys_rejected(self):
        version = self.version("old", 1200, True)
        version["Key"] = "photos/another.jpg"

        with self.assertRaises(ValueError):
            plan_key_purge(
                self.key, [version], [], self.now
            )

    def test_inconsistent_latest_rejected(self):
        versions = [
            self.version("first", 1200, True),
            self.version("second", 1300, True),
        ]

        with self.assertRaises(ValueError):
            plan_key_purge(
                self.key, versions, [], self.now
            )


if __name__ == "__main__":
    unittest.main()
