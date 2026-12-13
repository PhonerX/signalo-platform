#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

# Vérification des paramètres obligatoires

: "${SIGNALO_VERSION:?Version Signalo obligatoire}"
: "${GITHUB_SHA:?Commit Git obligatoire}"
: "${GITHUB_RUN_ID:?Identifiant execution obligatoire}"
: "${GITHUB_RUN_ATTEMPT:?Tentative execution obligatoire}"
: "${AWS_REGION:?Region AWS obligatoire}"
: "${AWS_ECR_REPOSITORY:?Registre ECR obligatoire}"

# Vérification du périmètre autorisé

test "$AWS_ECR_REPOSITORY" = "signalo"
test "$AWS_REGION" = "eu-west-3"

[[ "$SIGNALO_VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
[[ "$GITHUB_SHA" =~ ^[a-f0-9]{40}$ ]]
[[ "$GITHUB_RUN_ID" =~ ^[0-9]+$ ]]
[[ "$GITHUB_RUN_ATTEMPT" =~ ^[0-9]+$ ]]

DESCRIPTOR="$ROOT/releases/$SIGNALO_VERSION.json"

test -s "$DESCRIPTOR"

python3 - "$DESCRIPTOR" "$SIGNALO_VERSION" <<'PY'
import json
import sys

with open(sys.argv[1]) as f:
    release = json.load(f)

if release.get("application") != "signalo":
    sys.exit("FAIL: Application inattendue")

if release.get("version") != sys.argv[2]:
    sys.exit("FAIL: Version de livraison incoherente")

print("PASS: Descripteur de livraison conforme")
PY

# Vérification de l'image locale

IMAGE="signalo:$SIGNALO_VERSION"

docker image inspect "$IMAGE" > /dev/null

test "$(docker image inspect "$IMAGE" \
    --format '{{.Architecture}}')" = "amd64"

test "$(docker image inspect "$IMAGE" \
    --format '{{.Config.User}}')" = "10001:10001"

echo "PASS: Image locale conforme"

# Identification du registre privé

ACCOUNT_ID="$(aws sts get-caller-identity \
    --query Account --output text)"

[[ "$ACCOUNT_ID" =~ ^[0-9]{12}$ ]]

REGISTRY="$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com"

TAG="${SIGNALO_VERSION}-${GITHUB_SHA:0:12}-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}"

TARGET="$REGISTRY/$AWS_ECR_REPOSITORY:$TAG"

# Authentification temporaire au registre

trap 'docker logout "$REGISTRY" > /dev/null 2>&1 || true' EXIT

aws ecr get-login-password \
    --region "$AWS_REGION" |
docker login \
    --username AWS \
    --password-stdin "$REGISTRY"

echo "PASS: Authentification ECR"

# Publication de l'image

docker tag "$IMAGE" "$TARGET"

docker push "$TARGET"

# Vérification du digest distant

DIGEST="$(aws ecr describe-images \
    --region "$AWS_REGION" \
    --repository-name "$AWS_ECR_REPOSITORY" \
    --image-ids imageTag="$TAG" \
    --query 'imageDetails[0].imageDigest' \
    --output text)"

[[ "$DIGEST" =~ ^sha256:[a-f0-9]{64}$ ]]

IMAGE_REFERENCE="$REGISTRY/$AWS_ECR_REPOSITORY@$DIGEST"

echo "PASS: Publication applicative ECR"
echo "PASS: Digest distant valide"

# Traçabilité de la livraison

echo "=== Tracabilite de la livraison ==="
echo "Application: Signalo"
echo "Version: $SIGNALO_VERSION"
echo "Tag: $TAG"
echo "Digest: $DIGEST"
echo "Reference: $IMAGE_REFERENCE"
echo "Commit: $GITHUB_SHA"
echo "Execution: $GITHUB_RUN_ID"
echo "Tentative: $GITHUB_RUN_ATTEMPT"

# Transmission des résultats aux étapes suivantes

if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    {
        echo "version=$SIGNALO_VERSION"
        echo "tag=$TAG"
        echo "digest=$DIGEST"
        echo "image_reference=$IMAGE_REFERENCE"
    } >> "$GITHUB_OUTPUT"
fi

echo "PASS: Tracabilite de la livraison enregistree"
