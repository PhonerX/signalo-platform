import os
import stat
import subprocess
import tempfile
import unittest

from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]

RENDERER = ROOT / "scripts/render-signalo-prod.sh"

ECR = "123456789012.dkr.ecr.eu-west-3.amazonaws.com/signalo"

BUCKET = "signalo-prod-photos-validation"

DIGEST = "sha256:" + "a" * 64

IMAGE = f"{ECR}@{DIGEST}"


def load_resources(content):

    result = {}

    for resource in yaml.safe_load_all(content):

        metadata = resource["metadata"]

        key = (
            resource["kind"],
            metadata.get("namespace"),
            metadata["name"],
        )

        if key in result:

            raise ValueError("Ressource dupliquee")

        result[key] = resource

    return result


def kustomize(path):

    return subprocess.check_output(
        ["kubectl", "kustomize", str(ROOT / path)],
        text=True,
    )


class ProductionKubernetesTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.temp = tempfile.TemporaryDirectory()

        cls.addClassCleanup(cls.temp.cleanup)

        cls.directory = Path(cls.temp.name)

        cls.output = cls.directory / "nominal"

        subprocess.run(
            [
                str(RENDERER),
                ECR,
                BUCKET,
                DIGEST,
                str(cls.output),
            ],
            check=True,
            capture_output=True,
            text=True,
        )

        cls.resources = {}

        for filename in (
            "migration.yaml",
            "workloads.yaml",
        ):

            resources = load_resources(
                (cls.output / filename).read_text()
            )

            if cls.resources.keys() & resources.keys():

                raise ValueError("Ressource dupliquee")

            cls.resources.update(resources)

        cls.platform = load_resources(
            kustomize("k8s/platform")
        )

        cls.test_resources = load_resources(
            kustomize("k8s/app/overlays/test/workloads")
        )

    def resource(self, kind, name):

        return self.resources[(kind, "prod", name)]

    def deployment(self, component):

        return self.resource(
            "Deployment",
            f"signalo-{component}",
        )

    def pods(self):

        for component in ("web", "worker"):

            yield self.deployment(component)[
                "spec"
            ]["template"]["spec"]

        yield self.resource(
            "Job", "signalo-migrate"
        )["spec"]["template"]["spec"]

    def reject(self, ecr=ECR, bucket=BUCKET, digest=DIGEST):

        with tempfile.TemporaryDirectory() as directory:

            output = Path(directory) / "rejected"

            result = subprocess.run(
                [
                    str(RENDERER),
                    ecr,
                    bucket,
                    digest,
                    str(output),
                ],
                capture_output=True,
                text=True,
            )

            self.assertNotEqual(result.returncode, 0)

            self.assertFalse(output.exists())

            return result.stdout + result.stderr

    def test_inventaire_production(self):

        expected = {
            ("ConfigMap", "signalo-config"),
            ("ConfigMap", "signalo-storage"),
            ("Deployment", "signalo-web"),
            ("Deployment", "signalo-worker"),
            ("Service", "signalo-web"),
            ("Service", "signalo-worker"),
            ("PodDisruptionBudget", "signalo-web"),
            ("PodDisruptionBudget", "signalo-worker"),
            ("Job", "signalo-migrate"),
        }

        self.assertEqual(
            set(self.resources),
            {
                (kind, "prod", name)
                for kind, name in expected
            },
        )

    def test_digest_identique(self):

        for pod in self.pods():

            self.assertEqual(
                len(pod["containers"]),
                1,
            )

            self.assertEqual(
                pod["containers"][0]["image"],
                IMAGE,
            )

            self.assertFalse(
                pod.get("initContainers")
            )

    def test_configuration_production(self):

        config = self.resource(
            "ConfigMap", "signalo-config"
        )

        self.assertEqual(
            config["data"],
            {
                "AWS_REGION": "eu-west-3",
                "LOG_LEVEL": "INFO",
                "MAX_PHOTO_MB": "8",
                "SIGNALO_ENV": "prod",
                "STORAGE_BACKEND": "s3",
                "WORKER_METRICS_PORT": "9101",
            },
        )

    def test_stockage_production(self):

        config = self.resource(
            "ConfigMap", "signalo-storage"
        )

        self.assertEqual(
            config["data"],
            {"S3_BUCKET": BUCKET},
        )

    def test_replicas(self):

        for component in ("web", "worker"):

            self.assertEqual(
                self.deployment(component)["spec"][
                    "replicas"
                ],
                2,
            )

    def test_rolling_update(self):

        for component in ("web", "worker"):

            spec = self.deployment(component)["spec"]

            self.assertEqual(
                spec["strategy"],
                {
                    "type": "RollingUpdate",
                    "rollingUpdate": {
                        "maxUnavailable": 0,
                        "maxSurge": 1,
                    },
                },
            )

            self.assertEqual(
                spec["minReadySeconds"], 10
            )

            self.assertEqual(
                spec["progressDeadlineSeconds"], 300
            )

    def test_repartition_topologique(self):

        for component in ("web", "worker"):

            pod = self.deployment(component)[
                "spec"
            ]["template"]["spec"]

            constraints = pod[
                "topologySpreadConstraints"
            ]

            self.assertEqual(
                len(constraints), 2
            )

            self.assertEqual(
                {
                    item["topologyKey"]
                    for item in constraints
                },
                {
                    "kubernetes.io/hostname",
                    "topology.kubernetes.io/zone",
                },
            )

            for item in constraints:

                self.assertEqual(item["maxSkew"], 1)

                self.assertEqual(
                    item["whenUnsatisfiable"],
                    "ScheduleAnyway",
                )

                self.assertEqual(
                    item["labelSelector"]["matchLabels"],
                    {
                        "app.kubernetes.io/name": "signalo",
                        "app.kubernetes.io/component": component,
                    },
                )

    def test_budgets_disruption(self):

        for component in ("web", "worker"):

            budget = self.resource(
                "PodDisruptionBudget",
                f"signalo-{component}",
            )

            self.assertEqual(
                budget["spec"]["minAvailable"],
                1,
            )

            self.assertEqual(
                budget["spec"]["selector"],
                self.deployment(component)["spec"][
                    "selector"
                ],
            )

    def test_migration_sans_relance(self):

        spec = self.resource(
            "Job", "signalo-migrate"
        )["spec"]

        self.assertEqual(spec["completions"], 1)

        self.assertEqual(spec["parallelism"], 1)

        self.assertEqual(spec["backoffLimit"], 0)

        self.assertEqual(
            spec["activeDeadlineSeconds"], 300
        )

        pod = spec["template"]["spec"]

        self.assertEqual(
            pod["restartPolicy"], "Never"
        )

        self.assertEqual(
            pod["containers"][0]["command"],
            ["python", "-m", "signalo", "migrate"],
        )

    def test_secrets_applicatifs(self):

        for component in ("web", "worker"):

            container = self.deployment(component)[
                "spec"
            ]["template"]["spec"]["containers"][0]

            expected = {
                "DATABASE_URL": "db-app",
                "REDIS_URL": "redis",
            }

            if component == "web":

                expected["AGENT_PASSWORD"] = (
                    "agent-password"
                )

            actual = {}

            for variable in container["env"]:

                name = variable["name"]

                self.assertNotIn(name, actual)

                self.assertEqual(
                    set(variable),
                    {"name", "valueFrom"},
                )

                reference = variable[
                    "valueFrom"
                ]["secretKeyRef"]

                self.assertEqual(
                    reference["key"], name
                )

                actual[name] = reference["name"]

            self.assertEqual(actual, expected)

    def test_secret_migration_exclusif(self):

        pod = self.resource(
            "Job", "signalo-migrate"
        )["spec"]["template"]["spec"]

        container = pod["containers"][0]

        self.assertEqual(
            container["env"],
            [{
                "name": "DATABASE_URL",
                "valueFrom": {
                    "secretKeyRef": {
                        "name": "db-migrate",
                        "key": "DATABASE_URL",
                    },
                },
            }],
        )

        self.assertFalse(container.get("envFrom"))

    def test_securite_conteneurs(self):

        for pod in self.pods():

            self.assertFalse(
                pod["automountServiceAccountToken"]
            )

            security = pod["securityContext"]

            self.assertTrue(security["runAsNonRoot"])

            self.assertEqual(security["runAsUser"], 10001)

            self.assertEqual(security["runAsGroup"], 10001)

            self.assertEqual(
                security["seccompProfile"]["type"],
                "RuntimeDefault",
            )

            container = pod["containers"][0]

            security = container["securityContext"]

            self.assertFalse(
                security["allowPrivilegeEscalation"]
            )

            self.assertTrue(
                security["readOnlyRootFilesystem"]
            )

            self.assertFalse(
                security.get("privileged", False)
            )

            self.assertEqual(
                security["capabilities"]["drop"],
                ["ALL"],
            )

            self.assertFalse(
                security["capabilities"].get("add")
            )

    def test_identites_production(self):

        expected = [
            "signalo-web",
            "signalo-worker",
            "signalo-migrate",
        ]

        for pod, name in zip(self.pods(), expected):

            self.assertEqual(
                pod["serviceAccountName"], name
            )

            self.assertEqual(
                pod["priorityClassName"],
                "signalo-prod",
            )

            account = self.platform[
                ("ServiceAccount", "prod", name)
            ]

            self.assertFalse(
                account["automountServiceAccountToken"]
            )

    def test_certificat_rds(self):

        for pod in self.pods():

            container = pod["containers"][0]

            mount = next(
                item
                for item in container["volumeMounts"]
                if item["name"] == "rds-ca"
            )

            self.assertTrue(mount["readOnly"])

            self.assertEqual(
                mount["mountPath"],
                "/etc/ssl/certs/rds-global-bundle.pem",
            )

            volume = next(
                item
                for item in pod["volumes"]
                if item["name"] == "rds-ca"
            )

            self.assertEqual(
                volume["configMap"]["name"],
                "signalo-rds-ca",
            )

    def test_services_internes(self):

        for component in ("web", "worker"):

            service = self.resource(
                "Service",
                f"signalo-{component}",
            )

            self.assertEqual(
                service["spec"].get("type", "ClusterIP"),
                "ClusterIP",
            )

            self.assertFalse(
                service["spec"].get("externalIPs")
            )

    def test_refus_reseau_par_defaut(self):

        policy = self.platform[
            ("NetworkPolicy", "prod", "default-deny")
        ]["spec"]

        self.assertEqual(policy["podSelector"], {})

        self.assertEqual(
            set(policy["policyTypes"]),
            {"Ingress", "Egress"},
        )

        self.assertFalse(policy.get("ingress"))

        self.assertFalse(policy.get("egress"))

    def test_isolation_bases(self):

        for name, port, components in (
            (
                "allow-postgres",
                5432,
                {"web", "worker", "migration"},
            ),
            (
                "allow-redis",
                6379,
                {"web", "worker"},
            ),
        ):

            for environment, cidrs in (
                (
                    "prod",
                    {
                        "10.20.66.0/24",
                        "10.20.67.0/24",
                    },
                ),
                (
                    "test",
                    {
                        "10.20.64.0/24",
                        "10.20.65.0/24",
                    },
                ),
            ):

                policy = self.platform[
                    ("NetworkPolicy", environment, name)
                ]["spec"]

                self.assertEqual(
                    policy["policyTypes"],
                    ["Egress"],
                )

                self.assertEqual(
                    policy["podSelector"],
                    {
                        "matchExpressions": [{
                            "key": "app.kubernetes.io/component",
                            "operator": "In",
                            "values": policy["podSelector"][
                                "matchExpressions"
                            ][0]["values"],
                        }],
                    },
                )

                expression = policy[
                    "podSelector"
                ]["matchExpressions"][0]

                self.assertEqual(
                    set(expression["values"]),
                    components,
                )

                self.assertEqual(
                    len(policy["egress"]), 1
                )

                rule = policy["egress"][0]

                self.assertEqual(
                    {
                        item["ipBlock"]["cidr"]
                        for item in rule["to"]
                    },
                    cidrs,
                )

                self.assertEqual(
                    rule["ports"],
                    [{"protocol": "TCP", "port": port}],
                )

    def test_ingress_alb(self):

        policy = self.platform[
            ("NetworkPolicy", "prod", "allow-alb-web")
        ]["spec"]

        self.assertEqual(
            policy,
            {
                "podSelector": {
                    "matchLabels": {
                        "app.kubernetes.io/name": "signalo",
                        "app.kubernetes.io/component": "web",
                    },
                },
                "policyTypes": ["Ingress"],
                "ingress": [{
                    "from": [
                        {"ipBlock": {"cidr": "10.20.0.0/24"}},
                        {"ipBlock": {"cidr": "10.20.1.0/24"}},
                    ],
                    "ports": [{
                        "protocol": "TCP",
                        "port": 8000,
                    }],
                }],
            },
        )

    def test_inventaire_politiques_reseau(self):

        names = {
            name
            for kind, namespace, name in self.platform
            if kind == "NetworkPolicy"
            and namespace == "prod"
        }

        self.assertEqual(
            names,
            {
                "default-deny",
                "allow-dns",
                "allow-postgres",
                "allow-redis",
                "allow-s3",
                "allow-pod-identity",
                "allow-alb-web",
            },
        )

    def test_permissions_fichiers(self):

        self.assertEqual(
            stat.S_IMODE(self.output.stat().st_mode),
            0o700,
        )

        self.assertEqual(
            {path.name for path in self.output.iterdir()},
            {"migration.yaml", "workloads.yaml"},
        )

        for path in self.output.iterdir():

            self.assertEqual(
                stat.S_IMODE(path.stat().st_mode),
                0o600,
            )

    def test_absence_parametres_non_resolus(self):

        for path in self.output.iterdir():

            content = path.read_text()

            for forbidden in (
                "registry.invalid",
                "REPLACE_WITH_",
                "signalo-test",
                "SIGNALO_ENV: test",
            ):

                self.assertNotIn(forbidden, content)

    def test_recette_conservee(self):

        for component in ("web", "worker"):

            deployment = self.test_resources[
                (
                    "Deployment",
                    "test",
                    f"signalo-{component}",
                )
            ]

            self.assertEqual(
                deployment["spec"]["replicas"],
                1,
            )

            self.assertEqual(
                deployment["spec"]["template"]["spec"][
                    "priorityClassName"
                ],
                "signalo-test",
            )

        self.assertEqual(
            self.test_resources[
                ("ConfigMap", "test", "signalo-config")
            ]["data"]["SIGNALO_ENV"],
            "test",
        )

    def test_rejet_bucket_recette(self):

        message = self.reject(
            bucket="signalo-test-photos-validation"
        )

        self.assertIn(
            "Bucket S3 de production invalide",
            message,
        )

    def test_rejet_bucket_externe(self):

        message = self.reject(
            bucket="external-photos-bucket"
        )

        self.assertIn(
            "Bucket S3 de production invalide",
            message,
        )

    def test_rejet_bucket_trop_long(self):

        message = self.reject(
            bucket="signalo-prod-photos-" + "a" * 64
        )

        self.assertIn(
            "Bucket S3 de production invalide",
            message,
        )

    def test_rejet_registre_externe(self):

        message = self.reject(
            ecr="docker.io/signalo"
        )

        self.assertIn(
            "URL du registre ECR invalide",
            message,
        )

    def test_rejet_region_incorrecte(self):

        message = self.reject(
            ecr=ECR.replace("eu-west-3", "us-east-1")
        )

        self.assertIn(
            "URL du registre ECR invalide",
            message,
        )

    def test_rejet_depot_incorrect(self):

        message = self.reject(
            ecr=ECR.replace("/signalo", "/other")
        )

        self.assertIn(
            "URL du registre ECR invalide",
            message,
        )

    def test_rejet_tag_mutable(self):

        message = self.reject(digest="latest")

        self.assertIn(
            "Digest de livraison invalide",
            message,
        )

    def test_rejet_digest_incomplet(self):

        message = self.reject(digest="sha256:abcd")

        self.assertIn(
            "Digest de livraison invalide",
            message,
        )

    def test_rejet_digest_non_hexadecimal(self):

        message = self.reject(
            digest="sha256:" + "z" * 64
        )

        self.assertIn(
            "Digest de livraison invalide",
            message,
        )

    def test_rejet_repertoire_existant(self):

        before = {
            path.name: path.read_bytes()
            for path in self.output.iterdir()
        }

        result = subprocess.run(
            [
                str(RENDERER),
                ECR,
                BUCKET,
                DIGEST,
                str(self.output),
            ],
            capture_output=True,
            text=True,
        )

        self.assertNotEqual(result.returncode, 0)

        self.assertIn(
            "Le repertoire de sortie doit etre nouveau",
            result.stdout,
        )

        after = {
            path.name: path.read_bytes()
            for path in self.output.iterdir()
        }

        self.assertEqual(before, after)

    def test_rejet_argument_manquant(self):

        result = subprocess.run(
            [str(RENDERER), ECR, BUCKET, DIGEST],
            capture_output=True,
            text=True,
        )

        self.assertNotEqual(result.returncode, 0)

        self.assertIn("Usage:", result.stdout)

    def test_rendu_deterministe(self):

        output = self.directory / "determinisme"

        subprocess.run(
            [
                str(RENDERER),
                ECR,
                BUCKET,
                DIGEST,
                str(output),
            ],
            check=True,
            capture_output=True,
            text=True,
        )

        for filename in (
            "migration.yaml",
            "workloads.yaml",
        ):

            self.assertEqual(
                (self.output / filename).read_bytes(),
                (output / filename).read_bytes(),
            )


if __name__ == "__main__":

    unittest.main()
