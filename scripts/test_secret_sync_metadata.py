import unittest

from unittest.mock import Mock, patch

from secret_sync_aws import (
    validate_secret_metadata,
    check_source_metadata,
    expected_sources,
)


ACCOUNT = "000000000000"
COMPONENT = "postgres-application"


def fake_metadata(environment="test", component=COMPONENT):
    name = f"signalo/{environment}/{component}"

    return {
        "Name": name,
        "ARN": (
            "arn:aws:secretsmanager:eu-west-3:"
            f"{ACCOUNT}:secret:{name}-Ab1234"
        ),
    }


class SecretMetadataTests(unittest.TestCase):

    def test_valid_test_secret(self):
        self.assertTrue(
            validate_secret_metadata(
                "test", ACCOUNT, COMPONENT, fake_metadata()
            )
        )

    def test_valid_prod_secret(self):
        self.assertTrue(
            validate_secret_metadata(
                "prod", ACCOUNT, COMPONENT,
                fake_metadata("prod")
            )
        )

    def test_cross_environment_rejected(self):
        with self.assertRaises(ValueError):
            validate_secret_metadata(
                "test", ACCOUNT, COMPONENT,
                fake_metadata("prod")
            )

    def test_wrong_account(self):
        metadata = fake_metadata()
        metadata["ARN"] = metadata["ARN"].replace(
            ACCOUNT, "111111111111"
        )

        with self.assertRaises(ValueError):
            validate_secret_metadata(
                "test", ACCOUNT, COMPONENT, metadata
            )

    def test_wrong_region(self):
        metadata = fake_metadata()
        metadata["ARN"] = metadata["ARN"].replace(
            "eu-west-3", "us-east-1"
        )

        with self.assertRaises(ValueError):
            validate_secret_metadata(
                "test", ACCOUNT, COMPONENT, metadata
            )

    def test_wrong_component(self):
        with self.assertRaises(ValueError):
            validate_secret_metadata(
                "test", ACCOUNT, COMPONENT,
                fake_metadata(component="redis")
            )

    def test_missing_arn(self):
        metadata = fake_metadata()
        del metadata["ARN"]

        with self.assertRaises(ValueError):
            validate_secret_metadata(
                "test", ACCOUNT, COMPONENT, metadata
            )

    def test_invalid_suffix(self):
        metadata = fake_metadata()
        metadata["ARN"] += "extra"

        with self.assertRaises(ValueError):
            validate_secret_metadata(
                "test", ACCOUNT, COMPONENT, metadata
            )

    def test_pending_deletion(self):
        metadata = fake_metadata()
        metadata["DeletedDate"] = "2026-12-10"

        with self.assertRaises(ValueError):
            validate_secret_metadata(
                "test", ACCOUNT, COMPONENT, metadata
            )

    @patch("secret_sync_aws.validate_aws_session")
    def test_four_sources(self, validate_session):
        session = Mock()
        client = session.client.return_value

        client.describe_secret.side_effect = [
            fake_metadata("test", component)
            for component in expected_sources("test")
        ]

        results = check_source_metadata(
            session, "test", ACCOUNT
        )

        self.assertEqual(len(results), 4)
        self.assertTrue(all(results.values()))
        self.assertEqual(client.describe_secret.call_count, 4)
        client.get_secret_value.assert_not_called()

    @patch("secret_sync_aws.validate_aws_session")
    def test_metadata_failure(self, validate_session):
        session = Mock()

        session.client.return_value.describe_secret.side_effect = (
            RuntimeError("FICTITIOUS-ERROR")
        )

        with self.assertRaises(RuntimeError) as context:
            check_source_metadata(
                session, "test", ACCOUNT
            )

        self.assertNotIn(
            "FICTITIOUS-ERROR",
            str(context.exception),
        )

    @patch("secret_sync_aws.validate_aws_session")
    def test_identity_failure(self, validate_session):
        session = Mock()
        validate_session.side_effect = ValueError(
            "Identite non autorisee"
        )

        with self.assertRaises(ValueError):
            check_source_metadata(
                session, "test", ACCOUNT
            )

        session.client.assert_not_called()


if __name__ == "__main__":
    unittest.main()
