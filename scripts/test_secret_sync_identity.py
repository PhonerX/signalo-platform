import unittest

from secret_sync_identity import (
    expected_role_name,
    validate_identity,
    validate_region,
    validate_cluster,
)


ACCOUNT = "000000000000"


def fake_identity(environment):
    return {
        "Account": ACCOUNT,
        "Arn": (
            f"arn:aws:sts::{ACCOUNT}:"
            f"assumed-role/signalo-{environment}-secret-sync/"
            "demo-session"
        ),
    }


class IdentityTests(unittest.TestCase):

    def test_test_role(self):
        self.assertEqual(
            expected_role_name("test"),
            "signalo-test-secret-sync",
        )

    def test_prod_role(self):
        self.assertEqual(
            expected_role_name("prod"),
            "signalo-prod-secret-sync",
        )

    def test_test_identity(self):
        self.assertTrue(
            validate_identity(
                "test", ACCOUNT, fake_identity("test")
            )
        )

    def test_prod_identity(self):
        self.assertTrue(
            validate_identity(
                "prod", ACCOUNT, fake_identity("prod")
            )
        )

    def test_cross_environment_test(self):
        with self.assertRaises(ValueError):
            validate_identity(
                "test", ACCOUNT, fake_identity("prod")
            )

    def test_cross_environment_prod(self):
        with self.assertRaises(ValueError):
            validate_identity(
                "prod", ACCOUNT, fake_identity("test")
            )

    def test_wrong_account(self):
        identity = fake_identity("test")
        identity["Account"] = "111111111111"

        with self.assertRaises(ValueError):
            validate_identity("test", ACCOUNT, identity)

    def test_wrong_arn_account(self):
        identity = fake_identity("test")
        identity["Arn"] = identity["Arn"].replace(
            ACCOUNT, "111111111111"
        )

        with self.assertRaises(ValueError):
            validate_identity("test", ACCOUNT, identity)

    def test_iam_user_rejected(self):
        identity = {
            "Account": ACCOUNT,
            "Arn": f"arn:aws:iam::{ACCOUNT}:user/demo",
        }

        with self.assertRaises(ValueError):
            validate_identity("test", ACCOUNT, identity)

    def test_invalid_environment(self):
        with self.assertRaises(ValueError):
            expected_role_name("default")

    def test_invalid_account(self):
        with self.assertRaises(ValueError):
            validate_identity(
                "test", "invalid", fake_identity("test")
            )

    def test_missing_arn(self):
        with self.assertRaises(ValueError):
            validate_identity(
                "test", ACCOUNT, {"Account": ACCOUNT}
            )

    def test_empty_session(self):
        identity = fake_identity("test")
        identity["Arn"] = identity["Arn"].replace(
            "demo-session", ""
        )

        with self.assertRaises(ValueError):
            validate_identity("test", ACCOUNT, identity)

    def test_region(self):
        validate_region("eu-west-3")

    def test_wrong_region(self):
        with self.assertRaises(ValueError):
            validate_region("us-east-1")

    def test_cluster(self):
        validate_cluster("signalo-eks")

    def test_wrong_cluster(self):
        with self.assertRaises(ValueError):
            validate_cluster("other-cluster")


if __name__ == "__main__":
    unittest.main()
