"""Tests hors ligne de la reconciliation PostgreSQL."""

import copy
import json
import unittest

from contextlib import contextmanager
from unittest.mock import Mock

from credential_generation import generate_password
from credential_endpoint_reconciliation import (
    COMPONENTS,
    STAGE,
    prepare_payload,
    reconcile_endpoints,
)


OLD = (
    "signalo-prod-postgres.old."
    "eu-west-3.rds.amazonaws.com"
)

NEW = (
    "signalo-prod-postgres.new."
    "eu-west-3.rds.amazonaws.com"
)


class FakeSecrets:

    def __init__(self):

        self.payloads = {
            component: {
                "username": (
                    "signalo_app"
                    if component == "postgres-application"
                    else "signalo_migrate"
                ),
                "password": generate_password(),
                "host": OLD,
                "port": 5432,
                "dbname": "signalo",
            }
            for component in COMPONENTS
        }

        self.versions = {
            component: "version-initiale"
            for component in COMPONENTS
        }

        self.staged = {}

        self.labels = {}

        self.client = Mock()

        self.client.put_secret_value.side_effect = (
            self.put
        )

        self.client.get_secret_value.side_effect = (
            self.get
        )

        self.client.update_secret_version_stage.side_effect = (
            self.promote
        )

    def arn(self, component):

        return (
            "arn:aws:secretsmanager:eu-west-3:"
            "123456789012:secret:signalo/prod/"
            + component + "-ABC123"
        )

    def component(self, arn):

        return next(
            item
            for item in COMPONENTS
            if self.arn(item) == arn
        )

    def metadata(self, component):

        stages = {
            self.versions[component]: ["AWSCURRENT"]
        }

        if component in self.labels:

            token = self.labels[component]

            stages.setdefault(token, []).append(STAGE)

        return {
            "ARN": self.arn(component),
            "VersionIdsToStages": stages,
        }

    def read(self, component):

        return copy.deepcopy(
            self.payloads[component]
        )

    def put(self, **kwargs):

        component = self.component(
            kwargs["SecretId"]
        )

        assert kwargs["VersionStages"] == [STAGE]

        token = kwargs["ClientRequestToken"]

        self.labels[component] = token

        self.staged[(component, token)] = (
            json.loads(kwargs["SecretString"])
        )

        return {
            "ARN": kwargs["SecretId"],
            "VersionId": token,
        }

    def get(self, **kwargs):

        component = self.component(
            kwargs["SecretId"]
        )

        token = kwargs["VersionId"]

        return {
            "ARN": kwargs["SecretId"],
            "VersionId": token,
            "VersionStages": [STAGE],
            "SecretString": json.dumps(
                self.staged[(component, token)]
            ),
        }

    def promote(self, **kwargs):

        component = self.component(
            kwargs["SecretId"]
        )

        if kwargs["VersionStage"] == STAGE:

            assert (
                self.labels[component]
                == kwargs["RemoveFromVersionId"]
            )

            del self.labels[component]

            return {}

        assert kwargs["VersionStage"] == "AWSCURRENT"

        if (
            kwargs["RemoveFromVersionId"]
            != self.versions[component]
        ):

            raise RuntimeError(
                "Version source modifiee"
            )

        token = kwargs["MoveToVersionId"]

        self.payloads[component] = copy.deepcopy(
            self.staged[(component, token)]
        )

        self.versions[component] = token

        return {}


class FakeDatabase:

    def __init__(self, secrets):

        self.passwords = {
            payload["username"]: payload["password"]
            for payload in secrets.payloads.values()
        }

        self.locked = False

        self.authentications = []

    @contextmanager
    def lock(self):

        assert not self.locked

        self.locked = True

        try:

            yield

        finally:

            self.locked = False

    def inspect(self, role):

        assert self.locked

        return role in self.passwords

    def authenticate(self, role, password):

        assert self.locked

        self.authentications.append(role)

        return (
            self.passwords.get(role) == password
        )


class EndpointTests(unittest.TestCase):

    def setUp(self):

        self.secrets = FakeSecrets()

        self.database = FakeDatabase(
            self.secrets
        )

        self.original = copy.deepcopy(
            self.secrets.payloads
        )

    def execute(self, apply=False):

        return reconcile_endpoints(
            self.secrets,
            self.database,
            NEW,
            apply=apply,
        )

    def test_simulation(self):

        result = self.execute()

        self.assertEqual(
            set(result.values()),
            {"reconcilier"},
        )

        self.assertEqual(
            self.secrets.payloads,
            self.original,
        )

        self.secrets.client.assert_not_called()

    def test_application(self):

        result = self.execute(True)

        self.assertEqual(
            set(result.values()),
            {"reconcilier"},
        )

        for component in COMPONENTS:

            expected = copy.deepcopy(
                self.original[component]
            )

            expected["host"] = NEW

            self.assertEqual(
                self.secrets.payloads[component],
                expected,
            )

        self.assertEqual(
            self.secrets.client.put_secret_value.call_count,
            2,
        )

        self.assertEqual(
            self.secrets.client.update_secret_version_stage.call_count,
            4,
        )

    def test_reexecution(self):

        self.execute(True)

        self.secrets.client.reset_mock()

        result = self.execute(True)

        self.assertEqual(
            set(result.values()),
            {"conserver"},
        )

        self.secrets.client.assert_not_called()

    def test_endpoint_inchange(self):

        result = reconcile_endpoints(
            self.secrets,
            self.database,
            OLD,
            apply=True,
        )

        self.assertEqual(
            set(result.values()),
            {"conserver"},
        )

        self.secrets.client.assert_not_called()

    def test_authentification_invalide(self):

        self.database.passwords[
            "signalo_migrate"
        ] = "mot-de-passe-invalide"

        with self.assertRaises(ValueError):

            self.execute(True)

        self.secrets.client.assert_not_called()

        self.assertEqual(
            self.secrets.payloads,
            self.original,
        )

    def test_compte_absent(self):

        del self.database.passwords[
            "signalo_migrate"
        ]

        with self.assertRaises(ValueError):

            self.execute(True)

        self.secrets.client.assert_not_called()

    def test_endpoint_recette(self):

        with self.assertRaises(ValueError):

            reconcile_endpoints(
                self.secrets,
                self.database,
                "signalo-test-postgres.new."
                "eu-west-3.rds.amazonaws.com",
                apply=True,
            )

        self.secrets.client.assert_not_called()

    def test_endpoint_externe(self):

        with self.assertRaises(ValueError):

            reconcile_endpoints(
                self.secrets,
                self.database,
                "signalo-prod-postgres.example.com",
                apply=True,
            )

        self.secrets.client.assert_not_called()

    def test_champ_supplementaire(self):

        self.secrets.payloads[
            "postgres-application"
        ]["autre"] = "invalide"

        with self.assertRaises(ValueError):

            self.execute(True)

        self.secrets.client.assert_not_called()

    def test_composant_interdit(self):

        with self.assertRaises(ValueError):

            prepare_payload(
                "redis",
                {"auth_token": "validation"},
                NEW,
            )

    def test_compte_incorrect(self):

        self.secrets.payloads[
            "postgres-application"
        ]["username"] = "signalo_admin"

        with self.assertRaises(ValueError):

            self.execute(True)

        self.secrets.client.assert_not_called()

    def test_mode_invalide(self):

        with self.assertRaises(ValueError):

            self.execute("true")

        self.secrets.client.assert_not_called()

    def test_interruption_publication(self):

        original_put = self.secrets.put

        def interrupted(**kwargs):

            if "postgres-migration" in kwargs["SecretId"]:

                raise RuntimeError("Interruption")

            return original_put(**kwargs)

        self.secrets.client.put_secret_value.side_effect = (
            interrupted
        )

        with self.assertRaises(RuntimeError):

            self.execute(True)

        self.assertEqual(
            self.secrets.payloads[
                "postgres-application"
            ]["host"],
            NEW,
        )

        self.assertEqual(
            self.secrets.payloads[
                "postgres-migration"
            ]["host"],
            OLD,
        )

        self.secrets.client.put_secret_value.side_effect = (
            original_put
        )

        result = self.execute(True)

        self.assertEqual(
            result["postgres-application"],
            "conserver",
        )

        self.assertEqual(
            result["postgres-migration"],
            "reconcilier",
        )

    def test_version_concurrente(self):

        original_put = self.secrets.put

        def concurrent(**kwargs):

            result = original_put(**kwargs)

            self.secrets.versions[
                "postgres-application"
            ] = "version-externe"

            return result

        self.secrets.client.put_secret_value.side_effect = (
            concurrent
        )

        with self.assertRaises(ValueError):

            self.execute(True)

        self.secrets.client.update_secret_version_stage \
            .assert_not_called()

    def test_verrou_libere_apres_erreur(self):

        self.database.passwords.clear()

        with self.assertRaises(ValueError):

            self.execute(True)

        self.assertFalse(self.database.locked)

    def test_deux_authentifications_avant_publication(self):

        original_put = self.secrets.put

        def checked_put(**kwargs):

            self.assertEqual(
                self.database.authentications,
                ["signalo_app", "signalo_migrate"],
            )

            return original_put(**kwargs)

        self.secrets.client.put_secret_value.side_effect = (
            checked_put
        )

        self.execute(True)


    def test_reprise_version_preparee(self):

        original_promote = self.secrets.promote

        def interrupted(**kwargs):

            raise RuntimeError("Interruption avant promotion")

        self.secrets.client.update_secret_version_stage.side_effect = (
            interrupted
        )

        with self.assertRaises(RuntimeError):

            self.execute(True)

        self.assertEqual(
            self.secrets.payloads,
            self.original,
        )

        self.assertIn(
            "postgres-application",
            self.secrets.labels,
        )

        self.secrets.client.update_secret_version_stage.side_effect = (
            original_promote
        )

        self.secrets.client.reset_mock()

        result = self.execute(True)

        self.assertEqual(
            set(result.values()),
            {"reconcilier"},
        )

        self.assertEqual(
            self.secrets.client.put_secret_value.call_count,
            1,
        )

        self.assertEqual(self.secrets.labels, {})

    def test_reprise_apres_promotion(self):

        original_promote = self.secrets.promote

        def interrupted(**kwargs):

            if kwargs["VersionStage"] == STAGE:

                raise RuntimeError("Interruption avant nettoyage")

            return original_promote(**kwargs)

        self.secrets.client.update_secret_version_stage.side_effect = (
            interrupted
        )

        with self.assertRaises(RuntimeError):

            self.execute(True)

        self.assertEqual(
            self.secrets.payloads[
                "postgres-application"
            ]["host"],
            NEW,
        )

        self.secrets.client.update_secret_version_stage.side_effect = (
            original_promote
        )

        result = self.execute(True)

        self.assertEqual(
            result["postgres-application"],
            "nettoyer",
        )

        self.assertEqual(
            result["postgres-migration"],
            "reconcilier",
        )

        self.assertEqual(self.secrets.labels, {})

    def test_version_temporaire_inconnue(self):

        self.secrets.labels[
            "postgres-migration"
        ] = "version-inconnue"

        with self.assertRaises(ValueError):

            self.execute(True)

        self.secrets.client.assert_not_called()

    def test_simulation_nettoyage(self):

        self.secrets.payloads[
            "postgres-application"
        ]["host"] = NEW

        self.secrets.labels[
            "postgres-application"
        ] = self.secrets.versions[
            "postgres-application"
        ]

        result = self.execute(False)

        self.assertEqual(
            result["postgres-application"],
            "nettoyer",
        )

        self.secrets.client.assert_not_called()

        self.assertIn(
            "postgres-application",
            self.secrets.labels,
        )


if __name__ == "__main__":

    unittest.main()
