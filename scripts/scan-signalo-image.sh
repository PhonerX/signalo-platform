#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

IMAGE="${1:-signalo:1.0.0}"

TRIVY_IMAGE="$(cat "$ROOT/security/trivy-image.txt")"

WORKDIR="$(mktemp -d)"

trap 'rm -rf -- "$WORKDIR"' EXIT

if ! docker image inspect "$IMAGE" > /dev/null
then
  echo "FAIL: Inspection de l'image Docker"
  exit 1
fi

if ! docker save "$IMAGE" -o "$WORKDIR/image.tar"
then
  echo "FAIL: Export de l'image Docker"
  exit 1
fi

echo "PASS: Image exportee pour analyse"

if docker run --rm \
  -v "$WORKDIR:/scan" \
  "$TRIVY_IMAGE" image \
  --input /scan/image.tar \
  --scanners vuln \
  --format json \
  --output /scan/report.json \
  --exit-code 0 \
  --timeout 15m \
  > "$WORKDIR/trivy.log" 2>&1
then
  echo "PASS: Analyse Trivy terminee"
else
  echo "FAIL: Execution du scanner Trivy"
  exit 1
fi

python3 "$ROOT/scripts/check-trivy-report.py" "$WORKDIR/report.json"
