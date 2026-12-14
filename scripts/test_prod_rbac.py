import subprocess
import unittest

from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]

DEPLOY_PROD = "signalo-deploy-prod"
DEPLOY_TEST = "signalo-deploy-test"

SYNC_PROD = "signalo-secret-sync-prod"
SYNC_TEST = "signalo-secret-sync-test"

SECRETS = (
    "db-app",
    "db-migrate",
    "redis",
    "agent-password",
)

WORKLOADS = (
    "signalo-web",
    "signalo-worker",
)

CONFIGMAPS = (
    "signalo-config",
    "signalo-storage",
)

RBAC = "rbac.authorization.k8s.io"


def load_resources(path):

    content = subprocess.check_output(
        [
            "kubectl",
            "kustomize",
            str(ROOT / path),
        ],
        text=True,
    )

    resources = {}

    for document in yaml.safe_load_all(content):

        metadata = document["metadata"]

        key = (
            document["kind"],
            metadata.get("namespace"),
            metadata["name"],
        )

        if key in resources:

            raise ValueError("Ressource dupliquee")

        resources[key] = document

    return resources


class ProductionRBACTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.platform = load_resources(
            "k8s/platform"
        )

        cls.workloads = load_resources(
            "k8s/app/overlays/prod/workloads"
        )

        cls.migration = load_resources(
            "k8s/app/overlays/prod/migration"
        )

    def allowed(
        self,
        identity,
        namespace,
        group,
        verb,
        resource,
        name=None,
    ):

        if namespace is None:

            return False

        for key, binding in self.platform.items():

            kind, scope, _ = key

            if kind != "RoleBinding":

                continue

            if scope != namespace:

                continue

            subjects = binding.get("subjects", [])

            if not any(
                subject.get("kind") == "Group"
                and subject.get("name") == identity
                and subject.get("apiGroup") == RBAC
                for subject in subjects
            ):

                continue

            reference = binding["roleRef"]

            if reference["kind"] != "Role":

                raise ValueError(
                    "Reference RBAC non prise en charge"
                )

            if reference["apiGroup"] != RBAC:

                raise ValueError(
                    "Groupe RBAC inattendu"
                )

            role = self.platform[
                (
                    "Role",
                    namespace,
                    reference["name"],
                )
            ]

            for rule in role["rules"]:

                if group not in rule["apiGroups"]:

                    continue

                if verb not in rule["verbs"]:

                    continue

                if resource not in rule["resources"]:

                    continue

                if (
                    "resourceNames" in rule
                    and name not in rule["resourceNames"]
                ):

                    continue

                return True

        return False

    def assertAllowed(
        self,
        identity,
        namespace,
        group,
        verb,
        resource,
        name=None,
    ):

        case = (
            identity,
            namespace,
            group,
            verb,
            resource,
            name,
        )

        self.assertTrue(
            self.allowed(*case),
            case,
        )

    def assertDenied(
        self,
        identity,
        namespace,
        group,
        verb,
        resource,
        name=None,
    ):

        case = (
            identity,
            namespace,
            group,
            verb,
            resource,
            name,
        )

        self.assertFalse(
            self.allowed(*case),
            case,
        )

    def test_rolebindings(self):

        for namespace, role, identity in (
            (
                "prod",
                "signalo-deployer",
                DEPLOY_PROD,
            ),
            (
                "test",
                "signalo-deployer",
                DEPLOY_TEST,
            ),
            (
                "prod",
                "signalo-secret-sync",
                SYNC_PROD,
            ),
            (
                "test",
                "signalo-secret-sync",
                SYNC_TEST,
            ),
        ):

            binding = self.platform[
                ("RoleBinding", namespace, role)
            ]

            self.assertEqual(
                binding["subjects"],
                [{
                    "kind": "Group",
                    "name": identity,
                    "apiGroup": RBAC,
                }],
            )

            self.assertEqual(
                binding["roleRef"],
                {
                    "kind": "Role",
                    "name": role,
                    "apiGroup": RBAC,
                },
            )

    def test_absence_bindings_supplementaires(self):

        identities = {
            DEPLOY_PROD,
            DEPLOY_TEST,
            SYNC_PROD,
            SYNC_TEST,
        }

        expected = {
            (
                DEPLOY_PROD,
                "prod",
                "signalo-deployer",
            ),
            (
                DEPLOY_TEST,
                "test",
                "signalo-deployer",
            ),
            (
                SYNC_PROD,
                "prod",
                "signalo-secret-sync",
            ),
            (
                SYNC_TEST,
                "test",
                "signalo-secret-sync",
            ),
        }

        actual = set()

        for key, binding in self.platform.items():

            kind, namespace, name = key

            if kind not in (
                "RoleBinding",
                "ClusterRoleBinding",
            ):

                continue

            for subject in binding.get(
                "subjects", []
            ):

                if (
                    subject.get("kind") == "Group"
                    and subject.get("name") in identities
                ):

                    self.assertEqual(
                        kind, "RoleBinding"
                    )

                    actual.add((
                        subject["name"],
                        namespace,
                        name,
                    ))

        self.assertEqual(actual, expected)

    def test_absence_jokers(self):

        for key, role in self.platform.items():

            kind, namespace, name = key

            if kind != "Role":

                continue

            if name not in (
                "signalo-deployer",
                "signalo-secret-sync",
            ):

                continue

            for rule in role["rules"]:

                for field in (
                    "apiGroups",
                    "resources",
                    "verbs",
                ):

                    self.assertFalse(
                        any(
                            "*" in value
                            for value in rule[field]
                        )
                    )

                self.assertFalse(
                    rule.get("nonResourceURLs")
                )

                if "resourceNames" in rule:

                    self.assertNotIn(
                        "create",
                        rule["verbs"],
                    )

    def test_creation_deployments(self):

        self.assertAllowed(
            DEPLOY_PROD,
            "prod",
            "apps",
            "create",
            "deployments",
        )

    def test_modification_deployments(self):

        for name in WORKLOADS:

            for verb in ("update", "patch"):

                self.assertAllowed(
                    DEPLOY_PROD,
                    "prod",
                    "apps",
                    verb,
                    "deployments",
                    name,
                )

    def test_deployment_non_autorise(self):

        for verb in ("update", "patch"):

            self.assertDenied(
                DEPLOY_PROD,
                "prod",
                "apps",
                verb,
                "deployments",
                "other",
            )

    def test_suivi_deployments(self):

        for verb in ("get", "list", "watch"):

            for resource in (
                "deployments",
                "replicasets",
            ):

                self.assertAllowed(
                    DEPLOY_PROD,
                    "prod",
                    "apps",
                    verb,
                    resource,
                )

    def test_creation_jobs(self):

        self.assertAllowed(
            DEPLOY_PROD,
            "prod",
            "batch",
            "create",
            "jobs",
        )

    def test_suivi_jobs(self):

        for verb in ("get", "list", "watch"):

            self.assertAllowed(
                DEPLOY_PROD,
                "prod",
                "batch",
                verb,
                "jobs",
            )

    def test_jobs_non_modifiables(self):

        for verb in (
            "patch",
            "update",
            "delete",
        ):

            self.assertDenied(
                DEPLOY_PROD,
                "prod",
                "batch",
                verb,
                "jobs",
                "signalo-migrate",
            )

    def test_diagnostic(self):

        for resource in (
            "pods",
            "services",
            "events",
        ):

            for verb in (
                "get",
                "list",
                "watch",
            ):

                self.assertAllowed(
                    DEPLOY_PROD,
                    "prod",
                    "",
                    verb,
                    resource,
                )

        self.assertAllowed(
            DEPLOY_PROD,
            "prod",
            "",
            "get",
            "pods/log",
            "signalo-web-validation",
        )

    def test_creation_services(self):

        self.assertAllowed(
            DEPLOY_PROD,
            "prod",
            "",
            "create",
            "services",
        )

    def test_modification_services(self):

        for name in WORKLOADS:

            self.assertAllowed(
                DEPLOY_PROD,
                "prod",
                "",
                "patch",
                "services",
                name,
            )

    def test_service_non_autorise(self):

        self.assertDenied(
            DEPLOY_PROD,
            "prod",
            "",
            "patch",
            "services",
            "other",
        )

    def test_creation_configmaps(self):

        self.assertAllowed(
            DEPLOY_PROD,
            "prod",
            "",
            "create",
            "configmaps",
        )

    def test_modification_configmaps(self):

        for name in CONFIGMAPS:

            for verb in ("get", "patch"):

                self.assertAllowed(
                    DEPLOY_PROD,
                    "prod",
                    "",
                    verb,
                    "configmaps",
                    name,
                )

    def test_certificat_rds_protege(self):

        for verb in (
            "get",
            "patch",
            "update",
            "delete",
        ):

            self.assertDenied(
                DEPLOY_PROD,
                "prod",
                "",
                verb,
                "configmaps",
                "signalo-rds-ca",
            )

    def test_configmaps_non_autorisees(self):

        for verb in ("get", "patch", "update"):

            self.assertDenied(
                DEPLOY_PROD,
                "prod",
                "",
                verb,
                "configmaps",
                "other",
            )

        self.assertDenied(
            DEPLOY_PROD,
            "prod",
            "",
            "list",
            "configmaps",
        )

    def test_creation_pdb(self):

        self.assertAllowed(
            DEPLOY_PROD,
            "prod",
            "policy",
            "create",
            "poddisruptionbudgets",
        )

    def test_modification_pdb(self):

        for name in WORKLOADS:

            for verb in ("get", "patch"):

                self.assertAllowed(
                    DEPLOY_PROD,
                    "prod",
                    "policy",
                    verb,
                    "poddisruptionbudgets",
                    name,
                )

    def test_pdb_non_autorise(self):

        self.assertDenied(
            DEPLOY_PROD,
            "prod",
            "policy",
            "patch",
            "poddisruptionbudgets",
            "other",
        )

    def test_absence_droits_suppression(self):

        for group, resource in (
            ("apps", "deployments"),
            ("apps", "replicasets"),
            ("batch", "jobs"),
            ("", "services"),
            ("", "configmaps"),
            ("", "pods"),
            ("policy", "poddisruptionbudgets"),
        ):

            for verb in (
                "delete",
                "deletecollection",
            ):

                self.assertDenied(
                    DEPLOY_PROD,
                    "prod",
                    group,
                    verb,
                    resource,
                    "signalo-web",
                )

    def test_secrets_interdits_deployeurs(self):

        for identity, namespace in (
            (DEPLOY_PROD, "prod"),
            (DEPLOY_TEST, "test"),
        ):

            for verb in (
                "get",
                "list",
                "watch",
                "create",
                "patch",
                "update",
                "delete",
            ):

                for name in SECRETS:

                    self.assertDenied(
                        identity,
                        namespace,
                        "",
                        verb,
                        "secrets",
                        name,
                    )

    def test_absence_acces_interactif(self):

        for resource in (
            "pods/exec",
            "pods/attach",
            "pods/portforward",
            "pods/proxy",
        ):

            for verb in ("get", "create"):

                self.assertDenied(
                    DEPLOY_PROD,
                    "prod",
                    "",
                    verb,
                    resource,
                    "signalo-web-validation",
                )

    def test_absence_creation_pods(self):

        self.assertDenied(
            DEPLOY_PROD,
            "prod",
            "",
            "create",
            "pods",
        )

    def test_absence_conteneurs_ephemeres(self):

        for verb in ("patch", "update"):

            self.assertDenied(
                DEPLOY_PROD,
                "prod",
                "",
                verb,
                "pods/ephemeralcontainers",
                "signalo-web-validation",
            )

    def test_absence_modification_scale(self):

        for verb in ("patch", "update"):

            self.assertDenied(
                DEPLOY_PROD,
                "prod",
                "apps",
                verb,
                "deployments/scale",
                "signalo-web",
            )

    def test_absence_modification_identites(self):

        for verb in (
            "create",
            "patch",
            "update",
            "delete",
        ):

            self.assertDenied(
                DEPLOY_PROD,
                "prod",
                "",
                verb,
                "serviceaccounts",
                "signalo-web",
            )

        self.assertDenied(
            DEPLOY_PROD,
            "prod",
            "",
            "create",
            "serviceaccounts/token",
            "signalo-web",
        )

    def test_absence_modification_reseau(self):

        for verb in (
            "create",
            "patch",
            "update",
            "delete",
        ):

            self.assertDenied(
                DEPLOY_PROD,
                "prod",
                "networking.k8s.io",
                verb,
                "networkpolicies",
                "default-deny",
            )

    def test_absence_escalade_rbac(self):

        for resource in (
            "roles",
            "rolebindings",
            "clusterroles",
            "clusterrolebindings",
        ):

            for verb in (
                "create",
                "patch",
                "update",
                "delete",
                "bind",
                "escalate",
            ):

                self.assertDenied(
                    DEPLOY_PROD,
                    "prod",
                    RBAC,
                    verb,
                    resource,
                    "signalo-deployer",
                )

    def test_absence_autorisations_cluster(self):

        for group, verb, resource in (
            ("", "get", "nodes"),
            ("", "list", "nodes"),
            ("", "create", "namespaces"),
            ("", "delete", "namespaces"),
            ("", "impersonate", "users"),
            ("", "impersonate", "groups"),
            (RBAC, "create", "clusterroles"),
        ):

            self.assertDenied(
                DEPLOY_PROD,
                None,
                group,
                verb,
                resource,
            )

    def test_deployeur_prod_interdit_recette(self):

        for group, verb, resource in (
            ("apps", "create", "deployments"),
            ("apps", "patch", "deployments"),
            ("batch", "create", "jobs"),
            ("", "get", "pods"),
            ("", "get", "pods/log"),
        ):

            self.assertDenied(
                DEPLOY_PROD,
                "test",
                group,
                verb,
                resource,
                "signalo-web",
            )

    def test_deployeur_recette_interdit_prod(self):

        for group, verb, resource in (
            ("apps", "create", "deployments"),
            ("apps", "patch", "deployments"),
            ("batch", "create", "jobs"),
            ("", "get", "pods"),
            ("", "get", "pods/log"),
        ):

            self.assertDenied(
                DEPLOY_TEST,
                "prod",
                group,
                verb,
                resource,
                "signalo-web",
            )

    def test_identite_inconnue(self):

        for namespace in ("prod", "test"):

            self.assertDenied(
                "unknown-group",
                namespace,
                "apps",
                "create",
                "deployments",
            )

            self.assertDenied(
                "unknown-group",
                namespace,
                "",
                "get",
                "secrets",
                "db-app",
            )

    def test_sync_creation_secrets(self):

        for identity, namespace in (
            (SYNC_PROD, "prod"),
            (SYNC_TEST, "test"),
        ):

            self.assertAllowed(
                identity,
                namespace,
                "",
                "create",
                "secrets",
            )

    def test_sync_modification_secrets(self):

        for identity, namespace in (
            (SYNC_PROD, "prod"),
            (SYNC_TEST, "test"),
        ):

            for name in SECRETS:

                self.assertAllowed(
                    identity,
                    namespace,
                    "",
                    "patch",
                    "secrets",
                    name,
                )

    def test_sync_secret_non_autorise(self):

        for identity, namespace in (
            (SYNC_PROD, "prod"),
            (SYNC_TEST, "test"),
        ):

            self.assertDenied(
                identity,
                namespace,
                "",
                "patch",
                "secrets",
                "other",
            )

    def test_sync_lecture_suppression_interdites(self):

        for identity, namespace in (
            (SYNC_PROD, "prod"),
            (SYNC_TEST, "test"),
        ):

            for verb in (
                "get",
                "list",
                "watch",
                "update",
                "delete",
                "deletecollection",
            ):

                self.assertDenied(
                    identity,
                    namespace,
                    "",
                    verb,
                    "secrets",
                    "db-app",
                )

    def test_sync_inter_environnements(self):

        for identity, namespace in (
            (SYNC_PROD, "test"),
            (SYNC_TEST, "prod"),
        ):

            for verb in ("create", "patch"):

                self.assertDenied(
                    identity,
                    namespace,
                    "",
                    verb,
                    "secrets",
                    "db-app",
                )

    def test_sync_deploiement_interdit(self):

        for identity, namespace in (
            (SYNC_PROD, "prod"),
            (SYNC_TEST, "test"),
        ):

            for group, verb, resource in (
                ("apps", "create", "deployments"),
                ("apps", "patch", "deployments"),
                ("batch", "create", "jobs"),
                ("", "create", "pods"),
                ("", "create", "pods/exec"),
                ("", "patch", "configmaps"),
                (RBAC, "create", "rolebindings"),
            ):

                self.assertDenied(
                    identity,
                    namespace,
                    group,
                    verb,
                    resource,
                    "signalo-web",
                )

    def test_recette_conservee(self):

        for verb in (
            "get",
            "list",
            "watch",
            "create",
            "update",
            "patch",
        ):

            self.assertAllowed(
                DEPLOY_TEST,
                "test",
                "apps",
                verb,
                "deployments",
                "signalo-web",
            )

        self.assertAllowed(
            DEPLOY_TEST,
            "test",
            "batch",
            "create",
            "jobs",
        )

    def test_autorisations_manifests_livraison(self):

        mapping = {
            "Deployment": ("apps", "deployments"),
            "ConfigMap": ("", "configmaps"),
            "Service": ("", "services"),
            "PodDisruptionBudget": (
                "policy",
                "poddisruptionbudgets",
            ),
        }

        self.assertEqual(len(self.workloads), 8)

        for kind, namespace, name in self.workloads:

            self.assertEqual(namespace, "prod")

            group, resource = mapping[kind]

            for verb in ("get", "patch"):

                self.assertAllowed(
                    DEPLOY_PROD,
                    namespace,
                    group,
                    verb,
                    resource,
                    name,
                )

            self.assertAllowed(
                DEPLOY_PROD,
                namespace,
                group,
                "create",
                resource,
            )

        self.assertEqual(
            set(self.migration),
            {
                (
                    "Job",
                    "prod",
                    "signalo-migrate",
                ),
            },
        )

        self.assertAllowed(
            DEPLOY_PROD,
            "prod",
            "batch",
            "create",
            "jobs",
        )

    def test_lecture_parametre_admission(self):

        self.assertAllowed(
            DEPLOY_PROD,
            "prod",
            "",
            "get",
            "configmaps",
            "signalo-release-authorization",
        )

    def test_modification_parametre_admission_interdite(self):

        for verb in (
            "patch",
            "update",
            "delete",
        ):

            with self.subTest(verb=verb):

                self.assertDenied(
                    DEPLOY_PROD,
                    "prod",
                    "",
                    verb,
                    "configmaps",
                    "signalo-release-authorization",
                )

    def test_lecture_parametre_interdite_recette(self):

        self.assertDenied(
            DEPLOY_TEST,
            "prod",
            "",
            "get",
            "configmaps",
            "signalo-release-authorization",
        )

    def test_configuration_rbac_existante(self):

        for filename in (
            "k8s/platform/rbac-test.yaml",
            "k8s/platform/rbac-secrets.yaml",
        ):

            expected = subprocess.check_output(
                [
                    "git",
                    "-C",
                    str(ROOT),
                    "show",
                    f"56f12f3:{filename}",
                ],
                text=True,
            )

            for resource in yaml.safe_load_all(expected):

                metadata = resource["metadata"]

                key = (
                    resource["kind"],
                    metadata["namespace"],
                    metadata["name"],
                )

                self.assertEqual(
                    self.platform[key],
                    resource,
                )


if __name__ == "__main__":

    unittest.main()
