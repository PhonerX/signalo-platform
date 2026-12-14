#!/usr/bin/env python3
"""Tests reels des politiques admission sur un cluster kind."""

import copy
import json
import os
import subprocess
import tempfile
import time

from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]

CONTEXT = "kind-signalo-admission"

IDENTITY = [
    "--as=signalo-admission-validation",
    "--as-group=signalo-deploy-prod",
    "--as-group=system:authenticated",
]

IMAGE_REPOSITORY = (
    "123456789012.dkr.ecr.eu-west-3.amazonaws.com/signalo"
)

DIGEST = "sha256:" + "a" * 64

BUCKET = "signalo-prod-photos-validation"


def kubectl(arguments, document=None, impersonate=False):

    command = [
        "kubectl",
        "--kubeconfig",
        os.environ["KUBECONFIG"],
        "--context",
        CONTEXT,
        "--request-timeout=30s",
    ]

    if impersonate:
        command.extend(IDENTITY)

    command.extend(arguments)

    return subprocess.run(
        command,
        input=(
            yaml.safe_dump(document)
            if document is not None
            else None
        ),
        text=True,
        capture_output=True,
        timeout=45,
    )


def require_success(result):

    if result.returncode != 0:

        raise AssertionError(
            result.stdout + result.stderr
        )

    return result.stdout


def verify_cluster():

    result = subprocess.check_output(
        [
            "kubectl",
            "--kubeconfig",
            os.environ["KUBECONFIG"],
            "config",
            "current-context",
        ],
        text=True,
    ).strip()

    assert result == CONTEXT

    config = yaml.safe_load(
        require_success(
            kubectl([
                "config", "view", "--minify", "-o", "yaml"
            ])
        )
    )

    server = config["clusters"][0]["cluster"]["server"]

    assert server.startswith("https://127.0.0.1:")

    nodes = yaml.safe_load(
        require_success(
            kubectl(["get", "nodes", "-o", "yaml"])
        )
    )

    assert len(nodes["items"]) == 1

    assert nodes["items"][0]["metadata"]["name"] == (
        "signalo-admission-control-plane"
    )

    version = yaml.safe_load(
        require_success(
            kubectl(["version", "-o", "yaml"])
        )
    )

    assert version["serverVersion"]["gitVersion"] == "v1.36.1"

    print("PASS: Cluster kind local verifie")


def load_resources():

    with tempfile.TemporaryDirectory() as temporary:

        directory = Path(temporary) / "rendered"

        subprocess.run(
            [
                str(ROOT / "scripts/render-signalo-prod.sh"),
                IMAGE_REPOSITORY,
                BUCKET,
                DIGEST,
                str(directory),
            ],
            check=True,
        )

        resources = {}

        for filename in sorted(directory.glob("*.yaml")):

            for document in yaml.safe_load_all(
                filename.read_text()
            ):

                if document is None:
                    continue

                metadata = document["metadata"]

                key = (
                    document["kind"],
                    metadata["name"],
                )

                assert metadata["namespace"] == "prod"
                assert key not in resources

                resources[key] = document

        assert len(resources) == 9

        return resources


def wait_for_policies():

    deadline = time.monotonic() + 90

    while time.monotonic() < deadline:

        result = yaml.safe_load(
            require_success(
                kubectl([
                    "get",
                    "validatingadmissionpolicies",
                    "-o", "yaml",
                ])
            )
        )

        items = result["items"]

        assert len(items) == 5

        if all(
            item.get("status", {}).get(
                "observedGeneration"
            ) == item["metadata"]["generation"]
            and "typeChecking" in item.get("status", {})
            for item in items
        ):

            for item in items:

                warnings = item["status"][
                    "typeChecking"
                ].get("expressionWarnings", [])

                assert not warnings, (
                    item["metadata"]["name"],
                    warnings,
                )

                print(
                    "PASS: Verification CEL:",
                    item["metadata"]["name"],
                )

            return

        time.sleep(2)

    raise AssertionError(
        "Verification CEL non terminee"
    )


def dry_run(document):

    return kubectl(
        [
            "create",
            "--dry-run=server",
            "-f", "-",
            "-o", "name",
        ],
        document,
        impersonate=True,
    )


def accepted(label, document):

    result = dry_run(document)

    require_success(result)

    print("PASS: Autorise:", label)


def rejected(label, original, mutate, policy, message):

    document = copy.deepcopy(original)

    mutate(document)

    result = dry_run(document)

    output = result.stdout + result.stderr

    assert result.returncode != 0, (
        "Requete non conforme acceptee", label
    )

    assert policy in output, (
        "Refus non attribuable a la politique attendue",
        label,
        output,
    )

    assert message in output, (
        "Motif de refus inattendu",
        label,
        output,
    )

    print("PASS: Refuse:", label)


def pod(document):

    return document["spec"]["template"]["spec"]


def container(document):

    return pod(document)["containers"][0]


def main():

    verify_cluster()

    resources = load_resources()

    wait_for_policies()

    web = resources[("Deployment", "signalo-web")]

    worker = resources[("Deployment", "signalo-worker")]

    migration = resources[("Job", "signalo-migrate")]

    service = resources[("Service", "signalo-web")]

    config = resources[("ConfigMap", "signalo-config")]

    storage = resources[("ConfigMap", "signalo-storage")]

    pdb = resources[
        ("PodDisruptionBudget", "signalo-web")
    ]

    print("\n=== Requetes conformes ===")

    for key, document in resources.items():

        accepted(" / ".join(key), document)

    print("\n=== Requetes non conformes ===")

    deployment_policy = "signalo-prod-deployments"

    job_policy = "signalo-prod-jobs"

    cases = [
        (
            "Deployment non autorise",
            web,
            lambda d: d["metadata"].update(
                name="signalo-inconnu"
            ),
            deployment_policy,
            "Deployment de production non autorise.",
        ),
        (
            "Tag mutable",
            web,
            lambda d: container(d).update(
                image=IMAGE_REPOSITORY + ":latest"
            ),
            deployment_policy,
            "Une image ECR Signalo par digest est obligatoire.",
        ),
        (
            "Registre externe",
            web,
            lambda d: container(d).update(
                image="registry.invalid/signalo@" + DIGEST
            ),
            deployment_policy,
            "Une image ECR Signalo par digest est obligatoire.",
        ),
        (
            "ServiceAccount non autorise",
            web,
            lambda d: pod(d).update(
                serviceAccountName="signalo-migrate"
            ),
            deployment_policy,
            "Identite ou commande web non autorisee.",
        ),
        (
            "Secret de migration dans le web",
            web,
            lambda d: container(d)["env"][0][
                "valueFrom"
            ]["secretKeyRef"].update(name="db-migrate"),
            deployment_policy,
            "References de secrets web non autorisees.",
        ),
        (
            "Secret agent dans le worker",
            worker,
            lambda d: container(d)["env"].append({
                "name": "AGENT_PASSWORD",
                "valueFrom": {
                    "secretKeyRef": {
                        "name": "agent-password",
                        "key": "AGENT_PASSWORD",
                    },
                },
            }),
            deployment_policy,
            "References de secrets worker non autorisees.",
        ),
        (
            "Conteneur supplementaire",
            web,
            lambda d: pod(d)["containers"].append(
                dict(
                    copy.deepcopy(container(d)),
                    name="validation",
                )
            ),
            deployment_policy,
            "Un seul conteneur applicatif est autorise.",
        ),
        (
            "Commande web non autorisee",
            web,
            lambda d: container(d).update(
                command=["/bin/true"]
            ),
            deployment_policy,
            "Identite ou commande web non autorisee.",
        ),
        (
            "Arguments supplementaires",
            worker,
            lambda d: container(d).update(
                args=["validation"]
            ),
            deployment_policy,
            "Les arguments supplementaires sont interdits.",
        ),
        (
            "Sonde executable",
            web,
            lambda d: container(d).update(
                livenessProbe={
                    "exec": {
                        "command": ["/bin/true"],
                    },
                }
            ),
            deployment_policy,
            "Les sondes applicatives HTTP sont obligatoires.",
        ),
        (
            "Volume secret supplementaire",
            web,
            lambda d: pod(d)["volumes"].append({
                "name": "validation",
                "secret": {
                    "secretName": "db-migrate",
                },
            }),
            deployment_policy,
            "Seuls les volumes RDS CA et temporaires sont autorises.",
        ),
        (
            "Systeme de fichiers racine modifiable",
            web,
            lambda d: container(d)[
                "securityContext"
            ].update(readOnlyRootFilesystem=False),
            deployment_policy,
            "Le contexte de securite du conteneur est obligatoire.",
        ),
        (
            "Replica unique",
            web,
            lambda d: d["spec"].update(replicas=1),
            deployment_policy,
            "Deux replicas sont obligatoires.",
        ),
        (
            "Job non autorise",
            migration,
            lambda d: d["metadata"].update(
                name="signalo-job-inconnu"
            ),
            job_policy,
            "Seuls les jobs de migration sont autorises.",
        ),
        (
            "Commande de migration non autorisee",
            migration,
            lambda d: container(d).update(
                command=["/bin/true"]
            ),
            job_policy,
            "Identite ou commande de migration non autorisee.",
        ),
        (
            "Relances automatiques de migration",
            migration,
            lambda d: d["spec"].update(backoffLimit=2),
            job_policy,
            "Les parametres de migration doivent rester conformes.",
        ),
        (
            "Service NodePort",
            service,
            lambda d: d["spec"].update(type="NodePort"),
            "signalo-prod-services",
            "Seuls les services internes ClusterIP sont autorises.",
        ),
        (
            "Service LoadBalancer",
            service,
            lambda d: d["spec"].update(type="LoadBalancer"),
            "signalo-prod-services",
            "Seuls les services internes ClusterIP sont autorises.",
        ),
        (
            "ConfigMap non autorisee",
            config,
            lambda d: d["metadata"].update(
                name="signalo-inconnu"
            ),
            "signalo-prod-configmaps",
            "ConfigMap de production non autorisee.",
        ),
        (
            "Configuration de recette",
            config,
            lambda d: d["data"].update(SIGNALO_ENV="test"),
            "signalo-prod-configmaps",
            "La configuration applicative doit rester conforme.",
        ),
        (
            "Bucket de recette",
            storage,
            lambda d: d["data"].update(
                S3_BUCKET="signalo-test-photos-validation"
            ),
            "signalo-prod-configmaps",
            "Un bucket de production est obligatoire.",
        ),
        (
            "Budget de disruption incorrect",
            pdb,
            lambda d: d["spec"].update(minAvailable=0),
            "signalo-prod-pdb",
            "Un replica disponible est obligatoire.",
        ),
    ]

    cases.extend([
        (
            "Digest non autorise",
            web,
            lambda d: container(d).update(
                image=IMAGE_REPOSITORY + "@sha256:" + "b" * 64
            ),
            deployment_policy,
            "L'image doit correspondre a la livraison autorisee.",
        ),
        (
            "Compte ECR non autorise",
            web,
            lambda d: container(d).update(
                image=(
                    "999999999999.dkr.ecr.eu-west-3.amazonaws.com"
                    "/signalo@" + DIGEST
                )
            ),
            deployment_policy,
            "L'image doit correspondre a la livraison autorisee.",
        ),
        (
            "Digest de migration non autorise",
            migration,
            lambda d: container(d).update(
                image=IMAGE_REPOSITORY + "@sha256:" + "c" * 64
            ),
            job_policy,
            "L'image doit correspondre a la livraison autorisee.",
        ),
        (
            "Bucket production non autorise",
            storage,
            lambda d: d["data"].update(
                S3_BUCKET="signalo-prod-photos-autre"
            ),
            "signalo-prod-configmaps",
            "Le bucket doit correspondre au stockage autorise.",
        ),
    ])

    cases.extend([
        (
            "Annotation de pod non autorisee",
            web,
            lambda d: d["spec"]["template"]["metadata"].update(
                annotations={"validation.example/injection": "true"}
            ),
            deployment_policy,
            "Les annotations du pod sont interdites.",
        ),
        (
            "Annotation de Service non autorisee",
            service,
            lambda d: d["metadata"].update(
                annotations={"validation.example/exposure": "true"}
            ),
            "signalo-prod-services",
            "Les nouvelles annotations sont interdites.",
        ),
        (
            "Alias de l'hote",
            web,
            lambda d: pod(d).update(
                hostAliases=[{
                    "ip": "192.0.2.10",
                    "hostnames": ["validation.example"],
                }]
            ),
            deployment_policy,
            "Les alias de l'hote sont interdits.",
        ),
        (
            "Politique DNS non autorisee",
            web,
            lambda d: pod(d).update(dnsPolicy="Default"),
            deployment_policy,
            "La configuration DNS personnalisee est interdite.",
        ),
        (
            "Scheduler non autorise",
            web,
            lambda d: pod(d).update(
                schedulerName="validation-scheduler"
            ),
            deployment_policy,
            "Le scheduler standard est obligatoire.",
        ),
        (
            "Port applicatif non autorise",
            web,
            lambda d: container(d)["ports"][0].update(
                containerPort=8080
            ),
            deployment_policy,
            "Ports applicatifs web non conformes.",
        ),
        (
            "Sonde HTTP modifiee",
            web,
            lambda d: container(d)["readinessProbe"][
                "httpGet"
            ].update(path="/validation"),
            deployment_policy,
            "Sonde readinessProbe web non conforme.",
        ),
        (
            "Suspension du Deployment",
            web,
            lambda d: d["spec"].update(paused=True),
            deployment_policy,
            "La suspension du Deployment est interdite.",
        ),
        (
            "Finalizer non autorise",
            config,
            lambda d: d["metadata"].update(
                finalizers=["validation.example/protection"]
            ),
            "signalo-prod-configmaps",
            "Les finalizers supplementaires sont interdits.",
        ),
        (
            "Label supplementaire",
            web,
            lambda d: d["spec"]["template"]["metadata"][
                "labels"
            ].update({"validation.example/label": "true"}),
            deployment_policy,
            "Labels supplementaires web interdits.",
        ),
    ])

    cases.extend([
        (
            "CPU web non conforme",
            web,
            lambda d: container(d)["resources"]["requests"].update(
                cpu="300m"
            ),
            deployment_policy,
            "Ressources requests web non conformes.",
        ),
        (
            "Memoire worker non conforme",
            worker,
            lambda d: container(d)["resources"]["limits"].update(
                memory="1024Mi"
            ),
            deployment_policy,
            "Ressources limits worker non conformes.",
        ),
        (
            "CPU migration non conforme",
            migration,
            lambda d: container(d)["resources"]["limits"].update(
                cpu="500m"
            ),
            job_policy,
            "Ressources limits migration non conformes.",
        ),
        (
            "Selecteur de noeud non autorise",
            web,
            lambda d: pod(d).update(
                nodeSelector={"validation.example/node": "true"}
            ),
            deployment_policy,
            "Les contraintes de placement supplementaires sont interdites.",
        ),
        (
            "Toleration supplementaire",
            worker,
            lambda d: pod(d).update(
                tolerations=[{
                    "key": "validation.example/dedicated",
                    "operator": "Exists",
                    "effect": "NoSchedule",
                }]
            ),
            deployment_policy,
            "Les tolerations supplementaires sont interdites.",
        ),
        (
            "Repartition topologique absente",
            web,
            lambda d: pod(d).pop("topologySpreadConstraints"),
            deployment_policy,
            "Deux contraintes de repartition web obligatoires.",
        ),
        (
            "Repartition topologique modifiee",
            web,
            lambda d: pod(d)["topologySpreadConstraints"][0].update(
                maxSkew=2
            ),
            deployment_policy,
            "Repartition web non conforme:",
        ),
        (
            "Volume temporaire web augmente",
            web,
            lambda d: next(
                v for v in pod(d)["volumes"]
                if v["name"] == "tmp"
            )["emptyDir"].update(sizeLimit="256Mi"),
            deployment_policy,
            "Taille du volume temporaire web non conforme.",
        ),
        (
            "Volume temporaire migration augmente",
            migration,
            lambda d: next(
                v for v in pod(d)["volumes"]
                if v["name"] == "tmp"
            )["emptyDir"].update(sizeLimit="128Mi"),
            job_policy,
            "Taille du volume temporaire migration non conforme.",
        ),
        (
            "Permissions volume RDS CA modifiees",
            web,
            lambda d: next(
                v for v in pod(d)["volumes"]
                if v["name"] == "rds-ca"
            )["configMap"].update(defaultMode=420),
            deployment_policy,
            "La configuration du volume RDS CA doit rester conforme.",
        ),
        (
            "Volume temporaire en memoire",
            worker,
            lambda d: next(
                v for v in pod(d)["volumes"]
                if v["name"] == "tmp"
            )["emptyDir"].update(medium="Memory"),
            deployment_policy,
            "Le volume temporaire doit utiliser le stockage standard.",
        ),
        (
            "Profil seccomp conteneur non conforme",
            web,
            lambda d: container(d)["securityContext"].update(
                seccompProfile={"type": "Unconfined"}
            ),
            deployment_policy,
            "Le profil seccomp du conteneur doit rester conforme.",
        ),
        (
            "Partage des processus",
            web,
            lambda d: pod(d).update(
                shareProcessNamespace=True
            ),
            deployment_policy,
            "Le partage des processus est interdit.",
        ),
        (
            "Suspension migration",
            migration,
            lambda d: d["spec"].update(suspend=True),
            job_policy,
            "La suspension et le selecteur manuel sont interdits.",
        ),
        (
            "Suppression automatique migration",
            migration,
            lambda d: d["spec"].update(
                ttlSecondsAfterFinished=0
            ),
            job_policy,
            "La suppression automatique du job est interdite.",
        ),
        (
            "Delai de progression modifie",
            web,
            lambda d: d["spec"].update(
                progressDeadlineSeconds=600
            ),
            deployment_policy,
            "Les delais Deployment doivent rester conformes.",
        ),
        (
            "Politique image non conforme",
            web,
            lambda d: container(d).update(
                imagePullPolicy="Never"
            ),
            deployment_policy,
            "La politique de recuperation image doit rester conforme.",
        ),
    ])

    for case in cases:

        rejected(*case)

    print()
    print("=== Validation des operations UPDATE ===")

    fixture = copy.deepcopy(web)

    fixture["spec"]["replicas"] = 0

    # Aucun pod applicatif ne doit demarrer.
    stored = yaml.safe_load(
        require_success(
            kubectl(
                ["create", "-f", "-", "-o", "yaml"],
                fixture,
            )
        )
    )

    candidate = copy.deepcopy(web)

    def update_dry_run(document):

        patch = {
            "spec": document["spec"],
        }

        return kubectl(
            [
                "-n", "prod",
                "patch", "deployment", "signalo-web",
                "--type=merge",
                "--dry-run=server",
                "--patch", json.dumps(patch),
                "-o", "name",
            ],
            impersonate=True,
        )

    require_success(update_dry_run(candidate))

    print("PASS: UPDATE Deployment conforme")

    invalid = copy.deepcopy(candidate)

    container(invalid)["image"] = (
        IMAGE_REPOSITORY + "@sha256:" + "d" * 64
    )

    result = update_dry_run(invalid)

    output = result.stdout + result.stderr

    assert result.returncode != 0, output
    assert deployment_policy in output, output
    assert (
        "L'image doit correspondre a la livraison autorisee."
        in output
    ), output

    print("PASS: UPDATE digest non autorise refuse")

    invalid = copy.deepcopy(candidate)

    container(invalid)["env"][0][
        "valueFrom"
    ]["secretKeyRef"]["name"] = "db-migrate"

    result = update_dry_run(invalid)

    output = result.stdout + result.stderr

    assert result.returncode != 0, output
    assert deployment_policy in output, output
    assert (
        "References de secrets web non autorisees."
        in output
    ), output

    print("PASS: UPDATE secret non autorise refuse")

    require_success(
        kubectl([
            "-n", "prod",
            "delete", "deployment", "signalo-web",
            "--wait=true",
        ])
    )

    print("PASS: Fixture UPDATE supprimee")

    print()
    print("=== Protection du parametre admission ===")

    for verb in ("patch", "update", "delete"):

        result = kubectl(
            [
                "auth", "can-i", verb,
                "configmaps/signalo-release-authorization",
                "-n", "prod",
            ],
            impersonate=True,
        )

        assert result.returncode == 1
        assert result.stdout.strip() == "no"

        print("PASS: Modification du parametre interdite:", verb)

    # Suppression exclusivement sur le cluster kind de validation.
    require_success(
        kubectl([
            "-n", "prod",
            "delete", "configmap",
            "signalo-release-authorization",
        ])
    )

    deadline = time.monotonic() + 30

    while time.monotonic() < deadline:

        result = dry_run(web)

        output = result.stdout + result.stderr

        if (
            result.returncode != 0
            and deployment_policy in output
            and "param" in output.lower()
        ):
            break

        time.sleep(2)

    else:

        raise AssertionError(
            "Refus sans parametre admission non confirme"
        )

    print("PASS: Absence de parametre admission bloquante")

    forbidden = copy.deepcopy(config)

    forbidden["metadata"]["name"] = (
        "signalo-release-authorization"
    )

    result = dry_run(forbidden)

    output = result.stdout + result.stderr

    assert result.returncode != 0
    assert "signalo-prod-configmaps" in output
    assert "param" in output.lower()

    print(
        "PASS: Creation du parametre par le deployeur interdite"
    )

    print("\n=== Resultats ===")

    print(f"Requetes autorisees : {len(resources) + 1}")
    print(f"Requetes refusees : {len(cases) + 4}")
    print(f"Total des scenarios : {len(resources) + len(cases) + 5}")

    print("SUCCESS: Admission Kubernetes production validee")


if __name__ == "__main__":

    main()
