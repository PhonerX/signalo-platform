#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

IMAGE="${1:-signalo:1.0.0}"

TRIVY_IMAGE="$(cat "$ROOT/security/trivy-image.txt")"

WORKDIR="$(mktemp -d)"

trap 'rm -rf -- "$WORKDIR"' EXIT

docker image inspect "$IMAGE" > /dev/null

docker save "$IMAGE" -o "$WORKDIR/image.tar"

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

python3 - "$WORKDIR/report.json" <<'PY'
import json
import sys
from collections import Counter

with open(sys.argv[1]) as f:
    report = json.load(f)

results = report.get("Results")

if not isinstance(results, list) or not results:
    raise SystemExit("FAIL: Rapport Trivy invalide")

counts = Counter()

for result in results:
    for vulnerability in result.get("Vulnerabilities") or []:
        counts[vulnerability["Severity"]] += 1

print("=== Resultats de l'analyse ===")

for severity in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN"):
    print(f"{severity}: {counts[severity]}")

print(f"TOTAL: {sum(counts.values())}")

if counts["CRITICAL"] or counts["HIGH"]:
    print("FAIL: Vulnerabilites HIGH ou CRITICAL non acceptees")
    sys.exit(1)

print("PASS: Politique de securite respectee")
PY
