#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SOURCE="${1:-$HOME/signalo-1.0.0}"
IMAGE="signalo:1.0.0"

if [[ ! -f "$SOURCE/signalo/__main__.py" ]]; then
    echo "FAIL: Source Signalo introuvable"
    exit 1
fi

BASE="$(cat "$ROOT/container/base-image.txt")"

if [[ ! "$BASE" =~ ^python@sha256:[a-f0-9]{64}$ ]]; then
    echo "FAIL: Digest de l'image de base invalide"
    exit 1
fi

CONTEXT="$(mktemp -d /tmp/signalo-build.XXXXXX)"

trap 'rm -rf -- "$CONTEXT"' EXIT

cp "$ROOT/container/Dockerfile" "$CONTEXT/"
cp "$ROOT/container/.dockerignore" "$CONTEXT/"
cp "$ROOT/container/requirements.lock" "$CONTEXT/"

cp -R "$SOURCE/signalo" "$CONTEXT/signalo"

docker build \
    --platform linux/amd64 \
    --build-arg "PYTHON_BASE=$BASE" \
    --tag "$IMAGE" \
    "$CONTEXT"

echo "PASS: Image Signalo construite"

docker image inspect "$IMAGE" \
    --format 'Image ID: {{.Id}} | Architecture: {{.Architecture}} | User: {{.Config.User}}'
