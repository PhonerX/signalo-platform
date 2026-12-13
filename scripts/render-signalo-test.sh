#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

# Parametres obligatoires de livraison.

ECR_URL="${1:?URL du registre ECR obligatoire}"
S3_BUCKET="${2:?Bucket S3 de recette obligatoire}"
IMAGE_DIGEST="${3:?Digest de livraison obligatoire}"
OUTPUT_DIR="${4:-/tmp/signalo-runtime}"

# Validation du perimetre autorise.

if [[ ! "$ECR_URL" =~ ^[0-9]{12}\.dkr\.ecr\.eu-west-3\.amazonaws\.com/signalo$ ]]; then
    echo "FAIL: URL du registre ECR invalide"
    exit 1
fi

if [[ ! "$S3_BUCKET" =~ ^signalo-test-photos-[a-z0-9-]+$ ]]; then
    echo "FAIL: Bucket S3 de recette invalide"
    exit 1
fi

if [[ ! "$IMAGE_DIGEST" =~ ^sha256:[a-f0-9]{64}$ ]]; then
    echo "FAIL: Digest de livraison invalide"
    exit 1
fi

echo "PASS: Parametres de livraison valides"

IMAGE_REFERENCE="$ECR_URL@$IMAGE_DIGEST"

# Generation dans un repertoire temporaire.

WORKDIR="$(mktemp -d)"

trap 'rm -rf -- "$WORKDIR"' EXIT

kubectl kustomize \
    "$ROOT/k8s/app/overlays/test/migration" \
    > "$WORKDIR/migration.yaml"

kubectl kustomize \
    "$ROOT/k8s/app/overlays/test/workloads" \
    > "$WORKDIR/workloads.yaml"

# Remplacement des references d'image et du bucket.

python3 - \
    "$WORKDIR" \
    "$IMAGE_REFERENCE" \
    "$S3_BUCKET" <<'PY'
import re
import sys
from pathlib import Path

root = Path(sys.argv[1])
image_reference = sys.argv[2]
bucket = sys.argv[3]

pattern = r"registry\.invalid/signalo@sha256:[a-f0-9]{64}"

for filename, expected_count in (
    ("migration.yaml", 1),
    ("workloads.yaml", 2),
):
    path = root / filename
    content = path.read_text(encoding="utf-8")

    content, count = re.subn(
        pattern,
        image_reference,
        content
    )

    if count != expected_count:
        sys.exit(
            f"FAIL: Nombre de references inattendu dans {filename}"
        )

    if filename == "workloads.yaml":
        if content.count("REPLACE_WITH_TEST_BUCKET") != 1:
            sys.exit("FAIL: Parametre S3 inattendu")

        content = content.replace(
            "REPLACE_WITH_TEST_BUCKET",
            bucket
        )

    if (
        "registry.invalid" in content
        or "REPLACE_WITH_TEST_BUCKET" in content
    ):
        sys.exit("FAIL: Parametres non resolus")

    path.write_text(content, encoding="utf-8")

    print(f"PASS: References actualisees dans {filename}")

print("PASS: Trois references d'image actualisees")
PY

# Publication locale des manifests generes.

mkdir -p "$OUTPUT_DIR"

install -m 600 \
    "$WORKDIR/migration.yaml" \
    "$OUTPUT_DIR/migration.yaml"

install -m 600 \
    "$WORKDIR/workloads.yaml" \
    "$OUTPUT_DIR/workloads.yaml"

echo "PASS: Manifest de migration genere"
echo "PASS: Manifest des workloads genere"
echo "PASS: Aucun parametre non resolu"

echo "Digest: $IMAGE_DIGEST"
echo "Repertoire de sortie: $OUTPUT_DIR"
