#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

ECR_URL="${1:?ECR repository URL required}"
S3_BUCKET="${2:?Test S3 bucket name required}"
OUTPUT_DIR="${3:-/tmp/signalo-runtime}"

if [[ ! "$ECR_URL" =~ ^[0-9]{12}\.dkr\.ecr\.eu-west-3\.amazonaws\.com/signalo$ ]]; then
    echo "ERROR: Invalid Signalo ECR repository URL"
    exit 1
fi

if [[ ! "$S3_BUCKET" =~ ^signalo-test-photos-[a-z0-9-]+$ ]]; then
    echo "ERROR: Invalid test photo bucket name"
    exit 1
fi

mkdir -p "$OUTPUT_DIR"

kubectl kustomize \
    "$ROOT/k8s/app/overlays/test/migration" \
    | sed "s|registry.invalid/signalo|$ECR_URL|g" \
    > "$OUTPUT_DIR/migration.yaml"

kubectl kustomize \
    "$ROOT/k8s/app/overlays/test/workloads" \
    | sed \
        -e "s|registry.invalid/signalo|$ECR_URL|g" \
        -e "s|REPLACE_WITH_TEST_BUCKET|$S3_BUCKET|g" \
    > "$OUTPUT_DIR/workloads.yaml"

if grep -Eq 'registry\.invalid|REPLACE_WITH_TEST_BUCKET' \
    "$OUTPUT_DIR/migration.yaml" \
    "$OUTPUT_DIR/workloads.yaml"; then
    echo "ERROR: Unresolved placeholders"
    exit 1
fi

echo "PASS: Runtime migration manifest generated"
echo "PASS: Runtime workloads manifest generated"
echo "PASS: No unresolved placeholders"
echo "Output directory: $OUTPUT_DIR"
