"""Tests de coordination et de reprise des identifiants."""

import copy
import unittest

from contextlib import contextmanager

from credential_generation import generate_password
from credential_coordinator import initialize_credentials


HOST = "signalo-prod-postgres.example"


class FakeSecrets:

    def __init__(self):

        self.values = {
            "redis": {
                "auth_token": generate_password()
            }
        }

        self.writes = []

    def read(self, component):

        return copy.deepcopy(
            self.values.get(component)
        )

    def initialize(self, component, payload):

        if component in self.values:

            raise RuntimeError(
                "Remplacement interdit"
            )

        self.values[component] = copy.deepcopy(
            payload
        )

        self.writes.append(component)

        return True


class FakeDatabase:

    def __init__(self, redis_token):

        self.roles = {}
        self.creations = []
        self.locked = False
        self.fail_creation = False
        self.redis_token = redis_token

    @contextmanager
    def lock(self):

        if self.locked:

            raise RuntimeError("Verrou indisponible")

        self.locked = True

        try:

            yield

        finally:

            self.locked = False

    def inspect(self, role):

        return role in self.roles

    def authenticate(self, role, password):

        return self.roles.get(role) == password

    def create(self, role, password):

        if not self.locked:

            raise RuntimeError("Verrou absent")

        if self.fail_creation:

            raise RuntimeError(
                "Interruption controlee"
            )

        if role in self.roles:

            raise RuntimeError(
                "Compte existant"
            )

        self.roles[role] = password

        self.creations.append(role)

    def verify_redis(self, token):

        if token != self.redis_token:

            raise ValueError(
                "Authentification Redis refusee"
            )

        return True


class CredentialCoordinatorTests(unittest.TestCase):

    def setUp(self):

        self.secrets = FakeSecrets()

        self.database = FakeDatabase(
            self.secrets.values["redis"]["auth_token"]
        )

    def run_init(self, apply=False):

        return initialize_credentials(
            self.secrets,
            self.database,
            HOST,
            apply=apply,
        )

    def assert_no_changes(self):

        self.assertEqual(self.secrets.writes, [])
        self.assertEqual(self.database.creations, [])

    def test_simulation(self):

        result = self.run_init()

        self.assertEqual(
            result["postgres-application"],
            "initialiser",
        )

        self.assertEqual(
            result["postgres-migration"],
            "initialiser",
        )

        self.assertEqual(
            result["agent-password"],
            "initialiser",
        )

        self.assertEqual(
            result["redis"],
            "conserver",
        )

        self.assert_no_changes()

    def test_initialisation_complete(self):

        self.run_init(apply=True)

        self.assertEqual(
            len(self.secrets.values), 4
        )

        self.assertEqual(
            len(self.database.roles), 2
        )

        self.assertEqual(
            len(self.secrets.writes), 3
        )

        self.assertEqual(
            len(self.database.creations), 2
        )

    def test_execution_repetee(self):

        self.run_init(apply=True)

        before = copy.deepcopy(
            self.secrets.values
        )

        roles = copy.deepcopy(
            self.database.roles
        )

        result = self.run_init(apply=True)

        self.assertTrue(
            all(
                action == "conserver"
                for action in result.values()
            )
        )

        self.assertTrue(
            self.secrets.values == before
        )

        self.assertTrue(
            self.database.roles == roles
        )

        self.assertEqual(
            len(self.secrets.writes), 3
        )

    def test_reprise_apres_interruption(self):

        self.database.fail_creation = True

        with self.assertRaises(RuntimeError):

            self.run_init(apply=True)

        self.assertFalse(self.database.locked)

        self.assertIn(
            "postgres-application",
            self.secrets.values,
        )

        self.assertEqual(
            self.database.roles, {}
        )

        initial = self.secrets.read(
            "postgres-application"
        )

        self.database.fail_creation = False

        result = self.run_init(apply=True)

        self.assertEqual(
            result["postgres-application"],
            "reprendre",
        )

        self.assertTrue(
            self.secrets.read(
                "postgres-application"
            ) == initial
        )

        self.assertEqual(
            self.secrets.writes.count(
                "postgres-application"
            ),
            1,
        )

        self.assertEqual(
            len(self.database.roles),
            2,
        )

    def test_compte_sans_secret(self):

        self.database.roles["signalo_migrate"] = (
            generate_password()
        )

        with self.assertRaises(ValueError):

            self.run_init(apply=True)

        self.assert_no_changes()

    def test_identifiants_incoherents(self):

        self.run_init(apply=True)

        self.database.roles["signalo_app"] = (
            generate_password()
        )

        self.secrets.writes.clear()
        self.database.creations.clear()

        with self.assertRaises(ValueError):

            self.run_init(apply=True)

        self.assert_no_changes()

    def test_endpoint_incorrect(self):

        self.run_init(apply=True)

        self.secrets.values[
            "postgres-migration"
        ]["host"] = "signalo-test-postgres.example"

        self.secrets.writes.clear()
        self.database.creations.clear()

        with self.assertRaises(ValueError):

            self.run_init(apply=True)

        self.assert_no_changes()

    def test_redis_absent(self):

        del self.secrets.values["redis"]

        with self.assertRaises(ValueError):

            self.run_init(apply=True)

        self.assert_no_changes()

    def test_redis_incoherent(self):

        self.secrets.values["redis"][
            "auth_token"
        ] = generate_password()

        with self.assertRaises(ValueError):

            self.run_init(apply=True)

        self.assert_no_changes()

    def test_agent_invalide(self):

        self.secrets.values["agent-password"] = {
            "password": "invalide"
        }

        with self.assertRaises(ValueError):

            self.run_init(apply=True)

        self.assert_no_changes()

    def test_verrou_indisponible(self):

        self.database.locked = True

        with self.assertRaises(RuntimeError):

            self.run_init(apply=True)

        self.assert_no_changes()

    def test_mode_invalide(self):

        for mode in (None, 0, 1, "true"):

            with self.subTest():

                with self.assertRaises(ValueError):

                    self.run_init(apply=mode)

        self.assert_no_changes()


if __name__ == "__main__":
    unittest.main()
