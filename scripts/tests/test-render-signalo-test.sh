#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

SCRIPT="$ROOT/scripts/render-signalo-test.sh"

WORKDIR="$(mktemp -d)"

trap 'rm -rf -- "$WORKDIR"' EXIT

ECR_URL="123456789012.dkr.ecr.eu-west-3.amazonaws.com/signalo"

S3_BUCKET="signalo-test-photos-validation"

DIGEST="sha256:$(printf 'a%.0s' {1..64})"

SECOND_DIGEST="sha256:$(printf 'b%.0s' {1..64})"

REFERENCE="$ECR_URL@$DIGEST"

REFERENCE_DIGEST="sha256:fd47c76cf9fb6f554bfd3729223af513315dff263aede4dee8ff852d2813ff3d"

TOTAL=0

pass() {
    TOTAL=$((TOTAL + 1))
    echo "PASS: $1"
}

expect_failure() {
    local DESCRIPTION="$1"
    shift

    if bash "$SCRIPT" "$@" \
        > "$WORKDIR/rejection.log" 2>&1
    then
        echo "FAIL: $DESCRIPTION"
        exit 1
    fi

    pass "$DESCRIPTION"
}

# T01 : generation des deux manifests.

bash "$SCRIPT" \
    "$ECR_URL" \
    "$S3_BUCKET" \
    "$DIGEST" \
    "$WORKDIR/valid" > /dev/null

test -s "$WORKDIR/valid/migration.yaml"
test -s "$WORKDIR/valid/workloads.yaml"

pass "T01 Generation des manifests"

# T02 : meme digest pour les trois workloads.

test "$(grep -Fc \
    "image: $REFERENCE" \
    "$WORKDIR/valid/migration.yaml")" -eq 1

test "$(grep -Fc \
    "image: $REFERENCE" \
    "$WORKDIR/valid/workloads.yaml")" -eq 2

pass "T02 Digest identique pour les trois workloads"

# T03 : substitution du bucket de recette.

grep -Fq \
    "S3_BUCKET: $S3_BUCKET" \
    "$WORKDIR/valid/workloads.yaml"

pass "T03 Bucket de recette conforme"

# T04 : absence de parametres non resolus.

if grep -Eq \
    'registry\.invalid|REPLACE_WITH_TEST_BUCKET' \
    "$WORKDIR/valid/migration.yaml" \
    "$WORKDIR/valid/workloads.yaml"
then
    echo "FAIL: Parametres non resolus"
    exit 1
fi

pass "T04 Aucun parametre non resolu"

# T05 : verification de la preservation des manifests.

kubectl kustomize \
    "$ROOT/k8s/app/overlays/test/migration" \
    > "$WORKDIR/original-migration.yaml"

kubectl kustomize \
    "$ROOT/k8s/app/overlays/test/workloads" \
    > "$WORKDIR/original-workloads.yaml"

python3 - \
    "$WORKDIR" \
    "$REFERENCE" \
    "$REFERENCE_DIGEST" \
    "$S3_BUCKET" <<'PY'
import sys
from pathlib import Path

root = Path(sys.argv[1])
reference = sys.argv[2]
original_digest = sys.argv[3]
bucket = sys.argv[4]

for name in ("migration", "workloads"):

    original = (
        root / f"original-{name}.yaml"
    ).read_text()

    generated = (
        root / "valid" / f"{name}.yaml"
    ).read_text()

    restored = generated.replace(
        reference,
        f"registry.invalid/signalo@{original_digest}"
    )

    if name == "workloads":
        restored = restored.replace(
            bucket,
            "REPLACE_WITH_TEST_BUCKET"
        )

    if restored != original:
        sys.exit(
            f"FAIL: Modification inattendue de {name}"
        )
PY

pass "T05 Configuration Kubernetes originale preservee"

# T06 : nouvelle livraison avec un autre digest.

bash "$SCRIPT" \
    "$ECR_URL" \
    "$S3_BUCKET" \
    "$SECOND_DIGEST" \
    "$WORKDIR/second" > /dev/null

test "$(grep -Fc \
    "image: $ECR_URL@$SECOND_DIGEST" \
    "$WORKDIR/second/migration.yaml")" -eq 1

test "$(grep -Fc \
    "image: $ECR_URL@$SECOND_DIGEST" \
    "$WORKDIR/second/workloads.yaml")" -eq 2

pass "T06 Nouvelle livraison avec un digest different"

# T07 a T13 : rejet des parametres invalides.

expect_failure \
    "T07 Digest absent rejete" \
    "$ECR_URL" "$S3_BUCKET"

expect_failure \
    "T08 Tag mutable rejete" \
    "$ECR_URL" "$S3_BUCKET" \
    "latest" "$WORKDIR/rejected"

expect_failure \
    "T09 Digest incomplet rejete" \
    "$ECR_URL" "$S3_BUCKET" \
    "sha256:abc" "$WORKDIR/rejected"

expect_failure \
    "T10 Registre externe rejete" \
    "docker.io/signalo" "$S3_BUCKET" \
    "$DIGEST" "$WORKDIR/rejected"

expect_failure \
    "T11 Region AWS incorrecte rejetee" \
    "123456789012.dkr.ecr.us-east-1.amazonaws.com/signalo" \
    "$S3_BUCKET" "$DIGEST" "$WORKDIR/rejected"

expect_failure \
    "T12 Bucket de production rejete" \
    "$ECR_URL" "signalo-prod-photos-validation" \
    "$DIGEST" "$WORKDIR/rejected"

expect_failure \
    "T13 Registre applicatif incorrect rejete" \
    "123456789012.dkr.ecr.eu-west-3.amazonaws.com/autre" \
    "$S3_BUCKET" "$DIGEST" "$WORKDIR/rejected"

# T14 : absence de manifests apres rejet.

test ! -e "$WORKDIR/rejected"

pass "T14 Aucun manifest genere apres rejet"

test "$TOTAL" -eq 14

echo
echo "SUCCESS: $TOTAL/14 tests de rendu reussis"
