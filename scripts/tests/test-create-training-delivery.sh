#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

WORKDIR="$(mktemp -d)"

trap 'rm -rf -- "$WORKDIR"' EXIT

umask 077

COMMIT="$(printf 'a%.0s' {1..40})"
DIGEST="sha256:$(printf 'b%.0s' {1..64})"

TOTAL=0

ARGS=(
    --version 1.0.0
    --commit "$COMMIT"
    --execution 12345
    --attempt 1
    --tag 1.0.0-training-aaaaaaaaaaaa-12345-1
    --digest "$DIGEST"
)

generate() {

    python3 "$ROOT/scripts/create-training-delivery.py" \
        "${ARGS[@]}" "$@"
}

pass() {

    TOTAL=$((TOTAL + 1))

    echo "PASS: $1"
}

reject() {

    local DESCRIPTION="$1"
    shift

    if generate "$@" > "$WORKDIR/error.log" 2>&1
    then
        echo "FAIL: $DESCRIPTION"
        exit 1
    fi

    pass "$DESCRIPTION"
}

generate \
    --scan-status 42 \
    --accept-training-exception \
    --output "$WORKDIR/non-conforme.json"

generate \
    --scan-status 0 \
    --accept-training-exception \
    --output "$WORKDIR/conforme.json"

python3 - "$WORKDIR" <<'PY'
import json
import sys

from pathlib import Path

root = Path(sys.argv[1])

for filename, status, security in (
    ("non-conforme.json", 42, "non_conforme"),
    ("conforme.json", 0, "conforme")
):

    record = json.loads(
        (root / filename).read_text()
    )

    assert record["mode"] == "training"
    assert record["namespace"] == "test"
    assert record["cluster"] == "signalo-eks"
    assert record["production_eligible"] is False
    assert record["scan_status"] == status
    assert record["security_status"] == security
PY

pass "T01 Livraison training non conforme"
pass "T02 Livraison training conforme"

reject \
    "T03 Derogation absente" \
    --scan-status 42 \
    --output "$WORKDIR/rejected.json"

reject \
    "T04 Erreur scanner" \
    --scan-status 1 \
    --accept-training-exception \
    --output "$WORKDIR/rejected.json"

reject \
    "T05 Tag standard interdit" \
    --tag 1.0.0-aaaaaaaaaaaa-12345-1 \
    --scan-status 42 \
    --accept-training-exception \
    --output "$WORKDIR/rejected.json"

reject \
    "T06 Digest invalide" \
    --digest sha256:abc \
    --scan-status 42 \
    --accept-training-exception \
    --output "$WORKDIR/rejected.json"

reject \
    "T07 Commit invalide" \
    --commit abc \
    --scan-status 42 \
    --accept-training-exception \
    --output "$WORKDIR/rejected.json"

reject \
    "T08 Version inconnue" \
    --version 99.99.99 \
    --tag 99.99.99-training-aaaaaaaaaaaa-12345-1 \
    --scan-status 42 \
    --accept-training-exception \
    --output "$WORKDIR/rejected.json"

test ! -e "$WORKDIR/rejected.json"

BEFORE="$(sha256sum "$WORKDIR/non-conforme.json")"

reject \
    "T09 Ecrasement du descripteur interdit" \
    --scan-status 0 \
    --accept-training-exception \
    --output "$WORKDIR/non-conforme.json"

AFTER="$(sha256sum "$WORKDIR/non-conforme.json")"

test "$BEFORE" = "$AFTER"

test "$TOTAL" -eq 9

echo "SUCCESS: $TOTAL/9 tests generation training reussis"
