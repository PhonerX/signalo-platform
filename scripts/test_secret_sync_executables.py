"""Verification du perimetre des coordinateurs D-11."""

import ast
import unittest

from pathlib import Path


DIRECTORY = Path(__file__).parent


class SecretSyncExecutableTests(unittest.TestCase):

    def source(self, environment):

        path = DIRECTORY / (
            f"sync-signalo-{environment}-secrets.py"
        )

        source = path.read_text()

        ast.parse(source)

        return source

    def test_perimetre_recette(self):

        source = self.source("test")

        self.assertIn(
            'ENVIRONMENT = "test"', source
        )

        for resource in (
            "postgres",
            "redis",
            "secret-sync",
        ):

            self.assertIn(
                f"signalo-test-{resource}",
                source,
            )

            self.assertNotIn(
                f"signalo-prod-{resource}",
                source,
            )

    def test_perimetre_production(self):

        source = self.source("prod")

        self.assertIn(
            'ENVIRONMENT = "prod"', source
        )

        for resource in (
            "postgres",
            "redis",
            "secret-sync",
        ):

            self.assertIn(
                f"signalo-prod-{resource}",
                source,
            )

            self.assertNotIn(
                f"signalo-test-{resource}",
                source,
            )

    def test_simulation_par_defaut(self):

        for environment in ("test", "prod"):

            with self.subTest(environment=environment):

                tree = ast.parse(
                    self.source(environment)
                )

                arguments = [
                    node
                    for node in ast.walk(tree)
                    if isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "add_argument"
                    and node.args
                    and isinstance(
                        node.args[0], ast.Constant
                    )
                    and node.args[0].value == "--apply"
                ]

                self.assertEqual(len(arguments), 1)

                keywords = {
                    item.arg: item.value
                    for item in arguments[0].keywords
                }

                self.assertEqual(
                    keywords["action"].value,
                    "store_true",
                )

                if "default" in keywords:

                    self.assertIs(
                        keywords["default"].value,
                        False,
                    )

    def test_controles_de_securite_conserves(self):

        for environment in ("test", "prod"):

            with self.subTest(environment=environment):

                source = self.source(environment)

                for marker in (
                    "check_source_metadata",
                    "get_caller_identity",
                    "assume_role",
                    "validate_destination_object",
                    "prepare_objects",
                    "AWSCURRENT",
                    "TemporaryDirectory",
                    "KUBECONFIG",
                    "current-context",
                    "--server-side",
                    "--dry-run=server",
                    "if not args.apply:",
                ):

                    self.assertIn(marker, source)

    def test_equivalence_des_coordinateurs(self):

        test_source = self.source("test")

        prod_source = self.source("prod")

        replacements = (
            (
                'ENVIRONMENT = "prod"',
                'ENVIRONMENT = "test"',
            ),
            (
                "signalo-prod-postgres",
                "signalo-test-postgres",
            ),
            (
                "signalo-prod-redis",
                "signalo-test-redis",
            ),
            (
                "signalo-prod-secret-sync",
                "signalo-test-secret-sync",
            ),
            (
                "signalo-synchronisation-prod",
                "signalo-restauration",
            ),
            (
                "production",
                "recette",
            ),
        )

        for old, new in replacements:

            prod_source = prod_source.replace(
                old, new
            )

        self.assertEqual(
            ast.dump(ast.parse(test_source)),
            ast.dump(ast.parse(prod_source)),
        )


if __name__ == "__main__":
    unittest.main()
