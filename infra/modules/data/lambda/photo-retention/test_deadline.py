import unittest
from datetime import datetime, timezone
from handler import effective_creation_date, is_expired


class RetentionDeadlineTests(unittest.TestCase):

    def setUp(self):
        self.modified = datetime(
            2026, 12, 10, tzinfo=timezone.utc
        )

    def test_normal_upload(self):
        self.assertEqual(
            effective_creation_date(self.modified),
            self.modified,
        )

    def test_restored_photo(self):
        original = effective_creation_date(
            self.modified, "2023-01-01T00:00:00Z"
        )
        self.assertTrue(is_expired(original, self.modified))

    def test_invalid_date(self):
        with self.assertRaises(ValueError):
            effective_creation_date(
                self.modified, "invalid"
            )

    def test_future_original_date(self):
        with self.assertRaises(ValueError):
            effective_creation_date(
                self.modified, "2027-01-01T00:00:00Z"
            )

    def test_missing_timezone(self):
        with self.assertRaises(ValueError):
            effective_creation_date(
                self.modified, "2023-01-01T00:00:00"
            )


class RetentionIntegrationTests(unittest.TestCase):

    def test_restored_version_expires(self):
        from handler import plan_key_purge

        now = datetime(2026, 12, 10, tzinfo=timezone.utc)

        version = {
            "Key": "photos/restored.jpg",
            "VersionId": "v1",
            "IsLatest": True,
            "LastModified": now,
            "OriginalCreatedAt": "2023-01-01T00:00:00Z",
        }

        plan = plan_key_purge(
            version["Key"], [version], [], now
        )

        self.assertEqual(plan["version_ids"], ["v1"])

    def test_recent_upload_preserved(self):
        from handler import is_version_expired

        now = datetime(2026, 12, 10, tzinfo=timezone.utc)

        version = {"LastModified": now}

        self.assertFalse(is_version_expired(version, now))
