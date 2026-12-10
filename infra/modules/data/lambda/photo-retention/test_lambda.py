import unittest
from unittest.mock import patch, Mock

from handler import lambda_handler


class RetentionLambdaTests(unittest.TestCase):

    def setUp(self):
        self.report = {
            "scanned_keys": 0,
            "scanned_versions": 0,
            "eligible_versions": 0,
            "blocked_current_versions": 0,
            "preserved_versions": 0,
            "preserved_markers": 0,
            "invalid_histories": 0,
            "deleted_versions": 0,
        }

    def invoke_handler(self):
        s3 = Mock()
        cloudwatch = Mock()

        with patch.dict("os.environ", {
            "PHOTOS_BUCKET": "example-bucket",
            "SIGNALO_ENV": "test",
            "RETENTION_DRY_RUN": "true",
        }), patch(
            "boto3.client",
            side_effect=[s3, cloudwatch],
        ), patch(
            "handler.build_retention_report",
            return_value=self.report,
        ):
            result = lambda_handler({}, None)

        metrics = cloudwatch.put_metric_data.call_args.kwargs

        self.assertEqual(
            metrics["Namespace"],
            "Signalo/Retention",
        )

        s3.delete_object.assert_not_called()
        s3.delete_objects.assert_not_called()

        values = {
            metric["MetricName"]: metric["Value"]
            for metric in metrics["MetricData"]
        }

        return result, values

    def test_healthy_scan(self):
        result, metrics = self.invoke_handler()

        self.assertTrue(result["dry_run"])
        self.assertEqual(metrics["RetentionUnhealthy"], 0)
        self.assertEqual(metrics["OverdueVersions"], 0)
        self.assertEqual(metrics["ScanCompleted"], 1)

    def test_expired_versions(self):
        self.report["eligible_versions"] = 3

        result, metrics = self.invoke_handler()

        self.assertEqual(metrics["RetentionUnhealthy"], 1)
        self.assertEqual(metrics["OverdueVersions"], 3)
        self.assertEqual(result["deleted_versions"], 0)

    def test_blocked_current_version(self):
        self.report["blocked_current_versions"] = 1

        result, metrics = self.invoke_handler()

        self.assertEqual(metrics["RetentionUnhealthy"], 1)
        self.assertEqual(metrics["OverdueVersions"], 1)

    def test_invalid_history(self):
        self.report["invalid_histories"] = 1

        result, metrics = self.invoke_handler()

        self.assertEqual(metrics["RetentionUnhealthy"], 1)

    def test_scan_failure(self):
        with patch.dict("os.environ", {
            "PHOTOS_BUCKET": "example-bucket",
            "SIGNALO_ENV": "test",
            "RETENTION_DRY_RUN": "true",
        }), patch(
            "boto3.client",
        ), patch(
            "handler.build_retention_report",
            side_effect=RuntimeError("Simulated failure"),
        ):
            with self.assertRaises(RuntimeError):
                lambda_handler({}, None)


    def test_enforcement_mode(self):
        s3 = Mock()
        cloudwatch = Mock()

        with patch.dict("os.environ", {
            "PHOTOS_BUCKET": "example-bucket",
            "SIGNALO_ENV": "test",
            "RETENTION_DRY_RUN": "false",
        }), patch(
            "boto3.client",
            side_effect=[s3, cloudwatch],
        ), patch(
            "handler.load_histories",
            return_value={"photos/example.jpg": {}},
        ), patch(
            "handler.execute_key_purge",
            return_value={"deleted_versions": 1},
        ) as purge, patch(
            "handler.build_retention_report",
            return_value=self.report,
        ):
            result = lambda_handler({}, None)

        purge.assert_called_once()
        self.assertFalse(result["dry_run"])
        self.assertEqual(result["deleted_versions"], 1)
        self.assertEqual(result["overdue_versions"], 0)
        self.assertEqual(result["unhealthy"], 0)


if __name__ == "__main__":
    unittest.main()
