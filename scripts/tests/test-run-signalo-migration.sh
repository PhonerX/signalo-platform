#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

cd "$ROOT"

WORKDIR="$(mktemp -d)"

trap 'rm -rf -- "$WORKDIR"' EXIT

mkdir -p "$WORKDIR/bin"

ECR_URL="123456789012.dkr.ecr.eu-west-3.amazonaws.com/signalo"

DIGEST="sha256:$(printf 'a%.0s' {1..64})"

REFERENCE="$ECR_URL@$DIGEST"

bash scripts/render-signalo-test.sh \
    "$ECR_URL" \
    "signalo-test-photos-validation" \
    "$DIGEST" \
    "$WORKDIR/runtime" > /dev/null

export MOCK_TRACE="$WORKDIR/trace.log"

export MOCK_CONTEXT="arn:aws:eks:eu-west-3:123456789012:cluster/signalo-eks"

export MOCK_SCENARIO="success"

cat > "$WORKDIR/bin/aws" <<'MOCK'
#!/usr/bin/env bash

set -euo pipefail

if [[ "$1 $2" == "sts get-caller-identity" ]]; then
    echo "123456789012"
else
    exit 99
fi
MOCK

cat > "$WORKDIR/bin/kubectl" <<'MOCK'
#!/usr/bin/env python3

import json
import os
import sys

from pathlib import Path

import yaml


args = sys.argv[1:]
scenario = os.environ["MOCK_SCENARIO"]
trace = Path(os.environ["MOCK_TRACE"])

if args == ["config", "current-context"]:
    print(os.environ["MOCK_CONTEXT"])
    sys.exit(0)

assert args[args.index("--namespace") + 1] == "test"

assert args[args.index("--context") + 1] == (
    os.environ["MOCK_CONTEXT"]
)


def record(event):
    with trace.open("a") as file:
        file.write(event + "\n")


if "create" in args:

    filename = args[args.index("-f") + 1]

    job = yaml.safe_load(
        Path(filename).read_text()
    )

    name = job["metadata"]["name"]

    assert job["metadata"]["namespace"] == "test"

    record(f"create:{name}")

    if scenario == "create_failure":
        sys.exit(1)

    print(f"job.batch/{name} created")

elif "get" in args:

    name = args[args.index("job") + 1]

    record(f"get:{name}")

    if scenario == "api_failure":
        sys.exit(1)

    condition = "Complete"

    if (
        scenario == "migration_failure"
        and name.startswith("signalo-migrate-")
    ):
        condition = "Failed"

    if (
        scenario == "failure_target"
        and name.startswith("signalo-migrate-")
    ):
        condition = "FailureTarget"

    if (
        scenario == "db_failure"
        and name.startswith("signalo-db-check-")
    ):
        condition = "Failed"

    namespace = "test"

    if scenario == "wrong_namespace":
        namespace = "prod"

    print(json.dumps({
        "metadata": {
            "name": name,
            "namespace": namespace
        },
        "status": {
            "conditions": [{
                "type": condition,
                "status": "True"
            }]
        }
    }))

else:
    sys.exit(99)
MOCK

chmod +x \
    "$WORKDIR/bin/aws" \
    "$WORKDIR/bin/kubectl"

export PATH="$WORKDIR/bin:$PATH"

TOTAL=0

pass() {
    TOTAL=$((TOTAL + 1))
    echo "PASS: $1"
}

run_sequence() {

    bash scripts/run-signalo-migration.sh \
        "$WORKDIR/runtime/migration.yaml" \
        "validation-1" \
        "$REFERENCE"
}

expect_failure() {

    if run_sequence > "$WORKDIR/result.log" 2>&1
    then
        echo "FAIL: Execution erronee acceptee"
        exit 1
    fi

    if grep -q \
        "SUCCESS: Sequence de migration validee" \
        "$WORKDIR/result.log"
    then
        echo "FAIL: Succes annonce apres echec"
        exit 1
    fi
}

echo "=== Tests de la sequence de migration ==="

# T01 : sequence complete.

: > "$MOCK_TRACE"

MOCK_SCENARIO="success"

run_sequence > "$WORKDIR/result.log" 2>&1

EXPECTED="$(printf '%s\n' \
    'create:signalo-migrate-validation-1' \
    'get:signalo-migrate-validation-1' \
    'create:signalo-db-check-validation-1' \
    'get:signalo-db-check-validation-1')"

test "$(cat "$MOCK_TRACE")" = "$EXPECTED"

grep -q \
    "SUCCESS: Sequence de migration validee" \
    "$WORKDIR/result.log"

pass "T01 Enchainement correct des deux Jobs"

# T02 : migration en echec.

: > "$MOCK_TRACE"

MOCK_SCENARIO="migration_failure"

expect_failure

if grep -q "signalo-db-check-" "$MOCK_TRACE"; then
    echo "FAIL: Job PostgreSQL cree apres echec"
    exit 1
fi

pass "T02 Echec migration bloque le controle PostgreSQL"

# T03 : condition FailureTarget.

: > "$MOCK_TRACE"

MOCK_SCENARIO="failure_target"

expect_failure

if grep -q "signalo-db-check-" "$MOCK_TRACE"; then
    echo "FAIL: Job PostgreSQL cree apres echec"
    exit 1
fi

pass "T03 Condition FailureTarget detectee"

# T04 : echec du controle PostgreSQL.

: > "$MOCK_TRACE"

MOCK_SCENARIO="db_failure"

expect_failure

test "$(cat "$MOCK_TRACE")" = "$EXPECTED"

pass "T04 Echec PostgreSQL bloque la sequence"

# T05 : erreur de creation du Job.

: > "$MOCK_TRACE"

MOCK_SCENARIO="create_failure"

expect_failure

test "$(cat "$MOCK_TRACE")" = \
    "create:signalo-migrate-validation-1"

pass "T05 Echec de creation bloque la sequence"

# T06 : erreur API Kubernetes.

: > "$MOCK_TRACE"

MOCK_SCENARIO="api_failure"

expect_failure

if grep -q "signalo-db-check-" "$MOCK_TRACE"; then
    echo "FAIL: Job PostgreSQL cree apres echec"
    exit 1
fi

pass "T06 Erreur API bloque la sequence"

# T07 : cluster incorrect.

: > "$MOCK_TRACE"

MOCK_SCENARIO="success"

MOCK_CONTEXT="arn:aws:eks:eu-west-3:123456789012:cluster/autre-cluster"

expect_failure

test ! -s "$MOCK_TRACE"

pass "T07 Cluster non autorise rejete"

# T08 : namespace inattendu dans la reponse API.

: > "$MOCK_TRACE"

MOCK_CONTEXT="arn:aws:eks:eu-west-3:123456789012:cluster/signalo-eks"

MOCK_SCENARIO="wrong_namespace"

expect_failure

if grep -q "signalo-db-check-" "$MOCK_TRACE"; then
    echo "FAIL: Job PostgreSQL cree apres echec"
    exit 1
fi

pass "T08 Identite Kubernetes incoherente rejetee"

test "$TOTAL" -eq 8

echo "SUCCESS: $TOTAL/8 tests de migration reussis"
