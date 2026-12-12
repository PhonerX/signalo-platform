#!/usr/bin/env bash

set -euo pipefail

: "${GITHUB_SHA:?Commit SHA required}"
: "${GITHUB_RUN_ID:?Workflow run ID required}"
: "${GITHUB_RUN_ATTEMPT:?Workflow attempt required}"
: "${AWS_REGION:?AWS region required}"
: "${AWS_ECR_REPOSITORY:?ECR repository required}"

test "$AWS_ECR_REPOSITORY" = "signalo"
test "$AWS_REGION" = "eu-west-3"

IMAGE="signalo:ci-validation"

ACCOUNT_ID="$(aws sts get-caller-identity \
  --query Account --output text)"

REGISTRY="$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com"

TAG="ci-validation-${GITHUB_SHA:0:12}-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}"

TARGET="$REGISTRY/$AWS_ECR_REPOSITORY:$TAG"

docker image inspect "$IMAGE" > /dev/null

trap 'docker logout "$REGISTRY" > /dev/null 2>&1 || true' EXIT

aws ecr get-login-password \
  --region "$AWS_REGION" \
  | docker login \
    --username AWS \
    --password-stdin "$REGISTRY"

echo "PASS: Authentification ECR"

docker tag "$IMAGE" "$TARGET"

docker push "$TARGET"

DIGEST="$(aws ecr describe-images \
  --repository-name "$AWS_ECR_REPOSITORY" \
  --image-ids imageTag="$TAG" \
  --query 'imageDetails[0].imageDigest' \
  --output text)"

[[ "$DIGEST" =~ ^sha256:[a-f0-9]{64}$ ]]

echo "PASS: Publication ECR"
echo "PASS: Digest distant valide"

echo "=== Tracabilite ==="
echo "Type: Validation technique uniquement"
echo "Tag: $TAG"
echo "Digest: $DIGEST"
echo "Commit: $GITHUB_SHA"
echo "Execution: $GITHUB_RUN_ID"
echo "Tentative: $GITHUB_RUN_ATTEMPT"
