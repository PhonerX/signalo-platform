import unittest
from unittest.mock import Mock
from datetime import datetime, timezone

from handler import read_original_creation_date


class RetentionTagTests(unittest.TestCase):

    def setUp(self):
        self.s3 = Mock()
        self.bucket = "example-test-bucket"
        self.version = {
            "Key": "photos/example.jpg",
            "VersionId": "v1",
            "LastModified": datetime(
                2026, 12, 10, tzinfo=timezone.utc
            ),
        }

    def read(self):
        return read_original_creation_date(
            self.s3, self.bucket, self.version
        )

    def test_normal_upload(self):
        self.s3.get_object_tagging.return_value = {
            "TagSet": []
        }
        self.assertIsNone(self.read())

    def test_restored_version(self):
        self.s3.get_object_tagging.return_value = {
            "TagSet": [{
                "Key": "original-created-at",
                "Value": "2023-01-01T00:00:00Z",
            }]
        }

        self.assertEqual(
            self.read(), "2023-01-01T00:00:00Z"
        )

        self.s3.get_object_tagging.assert_called_once_with(
            Bucket=self.bucket,
            Key="photos/example.jpg",
            VersionId="v1",
        )

    def test_invalid_original_date(self):
        self.s3.get_object_tagging.return_value = {
            "TagSet": [{
                "Key": "original-created-at",
                "Value": "invalid",
            }]
        }

        with self.assertRaises(ValueError):
            self.read()

    def test_api_failure(self):
        self.s3.get_object_tagging.side_effect = RuntimeError()

        with self.assertRaises(RuntimeError):
            self.read()

    def test_forbidden_prefix(self):
        self.version["Key"] = "diagnostics/example.txt"

        with self.assertRaises(ValueError):
            self.read()

        self.s3.get_object_tagging.assert_not_called()


class RetentionEnrichmentTests(unittest.TestCase):

    def test_enrichment(self):
        from handler import enrich_versions, is_version_expired

        s3 = Mock()
        now = datetime(2026, 12, 10, tzinfo=timezone.utc)

        version = {
            "Key": "photos/restored.jpg",
            "VersionId": "v1",
            "IsLatest": True,
            "LastModified": now,
        }

        s3.get_object_tagging.return_value = {
            "TagSet": [{
                "Key": "original-created-at",
                "Value": "2023-01-01T00:00:00Z",
            }]
        }

        result = enrich_versions(
            s3, "example-test-bucket", [version]
        )

        self.assertTrue(is_version_expired(result[0], now))
        self.assertNotIn("OriginalCreatedAt", version)
