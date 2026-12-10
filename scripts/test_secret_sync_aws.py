import unittest

from unittest.mock import Mock

from secret_sync_aws import (
    validate_aws_session,
    expected_sources,
    create_session,
)


ACCOUNT = "000000000000"


def fake_session(environment="test"):

    session = Mock()
    session.region_name = "eu-west-3"

    sts = session.client.return_value

    sts.get_caller_identity.return_value = {
        "Account": ACCOUNT,
        "Arn": (
            f"arn:aws:sts::{ACCOUNT}:"
            f"assumed-role/signalo-{environment}-secret-sync/"
            "demo-session"
        ),
    }

    return session


class AWSIntegrationTests(unittest.TestCase):

    def test_test_session(self):
        session = fake_session("test")

        self.assertTrue(
            validate_aws_session(session, "test", ACCOUNT)
        )

    def test_prod_session(self):
        session = fake_session("prod")

        self.assertTrue(
            validate_aws_session(session, "prod", ACCOUNT)
        )

    def test_cross_environment_rejected(self):
        session = fake_session("prod")

        with self.assertRaises(ValueError):
            validate_aws_session(session, "test", ACCOUNT)

    def test_wrong_region_rejected(self):
        session = fake_session()
        session.region_name = "us-east-1"

        with self.assertRaises(ValueError):
            validate_aws_session(session, "test", ACCOUNT)

        session.client.assert_not_called()

    def test_sts_failure(self):
        session = fake_session()

        session.client.return_value.get_caller_identity.side_effect = (
            RuntimeError("FICTITIOUS-ERROR")
        )

        with self.assertRaises(RuntimeError) as context:
            validate_aws_session(session, "test", ACCOUNT)

        self.assertNotIn(
            "FICTITIOUS-ERROR",
            str(context.exception),
        )

    def test_test_sources(self):
        sources = expected_sources("test")

        self.assertEqual(len(sources), 4)

        for name in sources.values():
            self.assertTrue(name.startswith("signalo/test/"))

    def test_prod_sources(self):
        sources = expected_sources("prod")

        self.assertEqual(len(sources), 4)

        for name in sources.values():
            self.assertTrue(name.startswith("signalo/prod/"))

    def test_source_isolation(self):
        test_sources = set(expected_sources("test").values())
        prod_sources = set(expected_sources("prod").values())

        self.assertFalse(test_sources & prod_sources)

    def test_invalid_environment(self):
        with self.assertRaises(ValueError):
            expected_sources("default")

    def test_sts_region(self):
        session = fake_session()

        validate_aws_session(session, "test", ACCOUNT)

        session.client.assert_called_once_with(
            "sts",
            region_name="eu-west-3",
        )


if __name__ == "__main__":
    unittest.main()
