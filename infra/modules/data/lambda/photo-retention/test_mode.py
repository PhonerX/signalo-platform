import unittest
from unittest.mock import patch

from handler import get_retention_dry_run


class RetentionModeTests(unittest.TestCase):

    @patch.dict("os.environ", {}, clear=True)
    def test_default_dry_run(self):
        self.assertTrue(get_retention_dry_run())

    @patch.dict(
        "os.environ",
        {"RETENTION_DRY_RUN": "true"},
    )
    def test_explicit_dry_run(self):
        self.assertTrue(get_retention_dry_run())

    @patch.dict(
        "os.environ",
        {"RETENTION_DRY_RUN": "false"},
    )
    def test_explicit_enforcement(self):
        self.assertFalse(get_retention_dry_run())

    @patch.dict(
        "os.environ",
        {"RETENTION_DRY_RUN": "invalid"},
    )
    def test_invalid_mode(self):
        with self.assertRaises(ValueError):
            get_retention_dry_run()


if __name__ == "__main__":
    unittest.main()
