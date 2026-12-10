import unittest
from datetime import datetime, timedelta, timezone

from handler import next_expired_candidate


class EnforcementPlanningTests(unittest.TestCase):

    def setUp(self):
        self.now = datetime.now(timezone.utc)
        self.key = "photos/example.jpg"

    def version(self, version_id, age, latest):
        return {
            "Key": self.key,
            "VersionId": version_id,
            "LastModified": self.now - timedelta(days=age),
            "IsLatest": latest,
        }

    def candidate(self, versions, markers=None):
        return next_expired_candidate(
            self.key, versions, markers or [], self.now
        )

    def test_oldest_noncurrent_first(self):
        versions = [
            self.version("current", 1100, True),
            self.version("previous", 1200, False),
        ]
        self.assertEqual(self.candidate(versions), "previous")

    def test_single_expired_current(self):
        versions = [self.version("current", 1200, True)]
        self.assertEqual(self.candidate(versions), "current")

    def test_recent_version_preserved(self):
        versions = [self.version("recent", 10, True)]
        self.assertIsNone(self.candidate(versions))

    def test_current_blocked(self):
        versions = [
            self.version("current", 1200, True),
            self.version("recent", 10, False),
        ]
        self.assertIsNone(self.candidate(versions))

    def test_null_version_rejected(self):
        with self.assertRaises(ValueError):
            self.candidate([
                self.version("null", 1200, True)
            ])

    def test_expired_version_under_marker(self):
        versions = [
            self.version("expired", 1200, False)
        ]

        markers = [
            self.version("marker", 10, True)
        ]

        self.assertEqual(
            self.candidate(versions, markers),
            "expired",
        )

    def test_marker_only_preserved(self):
        markers = [
            self.version("marker", 1200, True)
        ]

        self.assertIsNone(self.candidate([], markers))

    def test_recent_noncurrent_preserved(self):
        versions = [
            self.version("current", 5, True),
            self.version("previous", 10, False),
        ]

        self.assertIsNone(self.candidate(versions))

    def test_candidate_revalidated_after_history_change(self):
        expired = self.version("expired", 1200, True)

        self.assertEqual(
            self.candidate([expired]),
            "expired",
        )

        changed_history = [
            expired,
            self.version("preserved", 10, False),
        ]

        self.assertIsNone(
            self.candidate(changed_history)
        )
