#!/usr/bin/env bash

set -euo pipefail

umask 077

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

# Parametres obligatoires de livraison.

if [[ "$#" -ne 4 ]]; then

    echo "Usage: $0 ECR_URL S3_BUCKET IMAGE_DIGEST OUTPUT_DIR"

    exit 1

fi

ECR_URL="$1"
S3_BUCKET="$2"
IMAGE_DIGEST="$3"
OUTPUT_DIR="$4"

# Validation du perimetre de production.

if [[ ! "$ECR_URL" =~ ^[0-9]{12}\.dkr\.ecr\.eu-west-3\.amazonaws\.com/signalo$ ]]; then

    echo "FAIL: URL du registre ECR invalide"

    exit 1

fi

if [[ ! "$S3_BUCKET" =~ ^signalo-prod-photos-[a-z0-9]+(-[a-z0-9]+)*$ ]] \
    || [[ "${#S3_BUCKET}" -gt 63 ]]; then

    echo "FAIL: Bucket S3 de production invalide"

    exit 1

fi

if [[ ! "$IMAGE_DIGEST" =~ ^sha256:[a-f0-9]{64}$ ]]; then

    echo "FAIL: Digest de livraison invalide"

    exit 1

fi

if [[ -z "$OUTPUT_DIR" ]]; then

    echo "FAIL: Repertoire de sortie obligatoire"

    exit 1

fi

if [[ -e "$OUTPUT_DIR" || -L "$OUTPUT_DIR" ]]; then

    echo "FAIL: Le repertoire de sortie doit etre nouveau"

    exit 1

fi

echo "PASS: Parametres de livraison production valides"

IMAGE_REFERENCE="$ECR_URL@$IMAGE_DIGEST"

# Generation locale dans un repertoire temporaire.

WORKDIR="$(mktemp -d)"

trap 'rm -rf -- "$WORKDIR"' EXIT

kubectl kustomize \
    "$ROOT/k8s/app/overlays/prod/migration" \
    > "$WORKDIR/migration.yaml"

kubectl kustomize \
    "$ROOT/k8s/app/overlays/prod/workloads" \
    > "$WORKDIR/workloads.yaml"

# Validation structurelle et substitution des parametres.

python3 - \
    "$WORKDIR" \
    "$IMAGE_REFERENCE" \
    "$S3_BUCKET" <<'PY'
import re
import sys
import yaml

from pathlib import Path


root = Path(sys.argv[1])

image_reference = sys.argv[2]

bucket = sys.argv[3]


def require(condition, message):

    if not condition:

        sys.exit(f"FAIL: {message}")


def load_resources(filename):

    path = root / filename

    documents = list(
        yaml.safe_load_all(
            path.read_text(encoding="utf-8")
        )
    )

    resources = {}

    for document in documents:

        require(
            isinstance(document, dict),
            "Document Kubernetes invalide",
        )

        metadata = document["metadata"]

        require(
            metadata.get("namespace") == "prod",
            "Namespace non autorise",
        )

        key = (
            document["kind"],
            metadata["name"],
        )

        require(
            key not in resources,
            "Ressource Kubernetes dupliquee",
        )

        resources[key] = document

    return resources


def replace_image(resource, container_name):

    pod = resource["spec"]["template"]["spec"]

    containers = pod["containers"]

    require(
        len(containers) == 1,
        "Nombre de conteneurs inattendu",
    )

    require(
        not pod.get("initContainers"),
        "Conteneur supplementaire non autorise",
    )

    container = containers[0]

    require(
        container["name"] == container_name,
        "Identite du conteneur inattendue",
    )

    require(
        re.fullmatch(
            r"registry\.invalid/signalo@sha256:[a-f0-9]{64}",
            container["image"],
        ) is not None,
        "Reference d'image initiale inattendue",
    )

    require(
        pod.get("priorityClassName") == "signalo-prod",
        "Priorite production absente",
    )

    container["image"] = image_reference


migration = load_resources("migration.yaml")

workloads = load_resources("workloads.yaml")

require(
    set(migration) == {
        ("Job", "signalo-migrate"),
    },
    "Inventaire des migrations inattendu",
)

require(
    set(workloads) == {
        ("ConfigMap", "signalo-config"),
        ("ConfigMap", "signalo-storage"),
        ("Service", "signalo-web"),
        ("Service", "signalo-worker"),
        ("Deployment", "signalo-web"),
        ("Deployment", "signalo-worker"),
        ("PodDisruptionBudget", "signalo-web"),
        ("PodDisruptionBudget", "signalo-worker"),
    },
    "Inventaire des workloads inattendu",
)

print("PASS: Inventaires Kubernetes production conformes")

job = migration[("Job", "signalo-migrate")]

require(
    job["spec"]["backoffLimit"] == 0,
    "Relance automatique de migration interdite",
)

replace_image(job, "migrate")

for component in ("web", "worker"):

    deployment = workloads[
        ("Deployment", f"signalo-{component}")
    ]

    require(
        deployment["spec"]["replicas"] == 2,
        "Nombre de replicas production incorrect",
    )

    replace_image(deployment, component)

print("PASS: Trois references d'image actualisees")

config = workloads[
    ("ConfigMap", "signalo-config")
]

require(
    config["data"].get("SIGNALO_ENV") == "prod",
    "Configuration applicative non autorisee",
)

storage = workloads[
    ("ConfigMap", "signalo-storage")
]

require(
    storage["data"] == {
        "S3_BUCKET": "REPLACE_WITH_PROD_BUCKET"
    },
    "Parametre de stockage initial inattendu",
)

storage["data"]["S3_BUCKET"] = bucket

print("PASS: Bucket S3 production actualise")

for filename, resources in (
    ("migration.yaml", migration),
    ("workloads.yaml", workloads),
):

    content = yaml.safe_dump_all(
        resources.values(),
        sort_keys=False,
    )

    require(
        "registry.invalid" not in content,
        "Reference de registre non resolue",
    )

    require(
        "REPLACE_WITH_" not in content,
        "Parametre non resolu",
    )

    require(
        "signalo-test-photos-" not in content,
        "Bucket recette interdit",
    )

    require(
        "SIGNALO_ENV: test" not in content,
        "Configuration recette interdite",
    )

    require(
        "signalo-test" not in content,
        "Reference recette interdite",
    )

    (root / filename).write_text(
        content,
        encoding="utf-8",
    )

    print(f"PASS: Manifest valide: {filename}")

print("PASS: Aucun parametre non resolu")
PY

# Publication locale apres validation des deux manifests.
# Refuser la reutilisation d'un ancien repertoire.

mkdir -m 700 -- "$OUTPUT_DIR"

install -m 600 \
    "$WORKDIR/migration.yaml" \
    "$OUTPUT_DIR/migration.yaml"

install -m 600 \
    "$WORKDIR/workloads.yaml" \
    "$OUTPUT_DIR/workloads.yaml"

echo "PASS: Manifest de migration genere"

echo "PASS: Manifest des workloads genere"

echo "Digest: $IMAGE_DIGEST"

echo "Repertoire de sortie: $OUTPUT_DIR"

echo "SUCCESS: Manifests de production generes"
