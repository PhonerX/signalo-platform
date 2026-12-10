import unittest
from datetime import datetime, timedelta, timezone

from handler import evaluate_backup


class BackupMonitorTests(unittest.TestCase):

    def setUp(self):
        self.now = datetime.now(timezone.utc)

    def test_recent_backup(self):
        latest = self.now - timedelta(minutes=5)
        self.assertEqual(
            evaluate_backup(latest, self.now),
            (5.0, 0),
        )

    def test_threshold(self):
        latest = self.now - timedelta(minutes=30)
        self.assertEqual(
            evaluate_backup(latest, self.now),
            (30.0, 0),
        )

    def test_old_backup(self):
        latest = self.now - timedelta(minutes=45)
        self.assertEqual(
            evaluate_backup(latest, self.now),
            (45.0, 1),
        )

    def test_missing_backup(self):
        self.assertEqual(
            evaluate_backup(None, self.now),
            (None, 1),
        )

    def test_future_timestamp(self):
        latest = self.now + timedelta(minutes=5)
        self.assertEqual(
            evaluate_backup(latest, self.now),
            (None, 1),
        )


if __name__ == "__main__":
    unittest.main()
