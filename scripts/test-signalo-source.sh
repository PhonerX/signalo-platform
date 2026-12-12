#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

SOURCE="${1:?Source directory required}"

test -d "$SOURCE/signalo"
test -d "$SOURCE/tests"
test -f "$SOURCE/requirements-dev.txt"

BASE="$(cat "$ROOT/container/base-image.txt")"

LOG="$(mktemp)"

trap 'rm -f -- "$LOG"' EXIT

if docker run --rm \
  --platform linux/amd64 \
  -v "$SOURCE:/app:ro" \
  -w /app \
  "$BASE" \
  sh -c '
    python -m pip install -q -r requirements-dev.txt &&
    PYTHONDONTWRITEBYTECODE=1 python -m pytest \
      -q -p no:cacheprovider
  ' > "$LOG" 2>&1
then
  echo "PASS: Tests unitaires Signalo"
  grep -E '^[0-9]+ passed' "$LOG" | tail -1 || true
else
  echo "FAIL: Tests unitaires Signalo"
  echo "Les details sont masques pour proteger les sources."
  exit 1
fi
