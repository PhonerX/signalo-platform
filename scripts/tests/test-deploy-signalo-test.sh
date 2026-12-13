#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

cd "$ROOT"

WORKDIR="$(mktemp -d)"

trap 'rm -rf -- "$WORKDIR"' EXIT

mkdir -p "$WORKDIR/bin"

ECR_URL="123456789012.dkr.ecr.eu-west-3.amazonaws.com/signalo"

DIGEST="sha256:$(printf 'a%.0s' {1..64})"

export MOCK_REFERENCE="$ECR_URL@$DIGEST"

export MOCK_CONTEXT="arn:aws:eks:eu-west-3:123456789012:cluster/signalo-eks"

export MOCK_TRACE="$WORKDIR/trace.log"

export MOCK_SCENARIO="success"

bash scripts/render-signalo-test.sh \
    "$ECR_URL" \
    "signalo-test-photos-validation" \
    "$DIGEST" \
    "$WORKDIR/runtime" > /dev/null

cat > "$WORKDIR/bin/aws" <<'MOCK'
#!/usr/bin/env bash

set -euo pipefail

[[ "$1 $2" == "sts get-caller-identity" ]]

echo "123456789012"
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
reference = os.environ["MOCK_REFERENCE"]

if args == ["config", "current-context"]:
    print(os.environ["MOCK_CONTEXT"])
    sys.exit(0)

assert args[args.index("--namespace") + 1] == "test"

assert args[args.index("--context") + 1] == (
    os.environ["MOCK_CONTEXT"]
)


def record(event):
    with open(os.environ["MOCK_TRACE"], "a") as file:
        file.write(event + "\n")


if "apply" in args:

    filename = args[args.index("-f") + 1]

    documents = list(
        yaml.safe_load_all(
            Path(filename).read_text()
        )
    )

    assert len(documents) == 2

    assert {
        item["metadata"]["name"]
        for item in documents
    } == {"signalo-web", "signalo-worker"}

    for item in documents:

        assert item["kind"] == "Deployment"
        assert item["metadata"]["namespace"] == "test"

        containers = item["spec"]["template"]["spec"][
            "containers"
        ]

        assert containers[0]["image"] == reference

    record("apply")

    if scenario == "apply_failure":
        sys.exit(1)

    print("PASS: Deployments simules appliques")

elif "rollout" in args:

    name = next(
        item for item in args
        if item.startswith("deployment/")
    )

    record(f"rollout:{name}")

    if (
        scenario == "web_failure"
        and name == "deployment/signalo-web"
    ):
        sys.exit(1)

    if (
        scenario == "worker_failure"
        and name == "deployment/signalo-worker"
    ):
        sys.exit(1)

    print(f"PASS: Rollout simule {name}")

elif "get" in args:

    name = args[args.index("deployment") + 1]

    record(f"get:{name}")

    if scenario == "api_failure":
        sys.exit(1)

    image = reference
    namespace = "test"

    status = {
        "observedGeneration": 2,
        "replicas": 1,
        "updatedReplicas": 1,
        "readyReplicas": 1,
        "availableReplicas": 1,
        "unavailableReplicas": 0
    }

    if scenario == "wrong_digest":
        image = reference.split("@")[0] + "@sha256:" + "b" * 64

    if scenario == "not_ready":
        status["readyReplicas"] = 0

    if scenario == "stale_generation":
        status["observedGeneration"] = 1

    if scenario == "wrong_namespace":
        namespace = "prod"

    print(json.dumps({
        "metadata": {
            "name": name,
            "namespace": namespace,
            "generation": 2
        },
        "spec": {
            "replicas": 1,
            "template": {
                "spec": {
                    "containers": [{
                        "image": image
                    }]
                }
            }
        },
        "status": status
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

run_deployment() {

    bash scripts/deploy-signalo-test.sh \
        "$WORKDIR/runtime/workloads.yaml" \
        "$MOCK_REFERENCE"
}

expect_failure() {

    if run_deployment > "$WORKDIR/result.log" 2>&1
    then
        echo "FAIL: Deploiement errone accepte"
        exit 1
    fi

    if grep -q \
        "SUCCESS: Deployments de recette valides" \
        "$WORKDIR/result.log"
    then
        echo "FAIL: Succes annonce apres echec"
        exit 1
    fi
}

: > "$MOCK_TRACE"

run_deployment > "$WORKDIR/result.log" 2>&1

EXPECTED="$(printf '%s\n' \
    'apply' \
    'rollout:deployment/signalo-web' \
    'rollout:deployment/signalo-worker' \
    'get:signalo-web' \
    'get:signalo-worker')"

test "$(cat "$MOCK_TRACE")" = "$EXPECTED"

grep -q \
    "SUCCESS: Deployments de recette valides" \
    "$WORKDIR/result.log"

pass "T01 Deploiement complet reussi"

: > "$MOCK_TRACE"

MOCK_SCENARIO="apply_failure"

expect_failure

test "$(cat "$MOCK_TRACE")" = "apply"

pass "T02 Echec application bloque les rollouts"

: > "$MOCK_TRACE"

MOCK_SCENARIO="web_failure"

expect_failure

test "$(cat "$MOCK_TRACE")" = "$(printf '%s\n' \
    'apply' \
    'rollout:deployment/signalo-web')"

pass "T03 Echec rollout web detecte"

: > "$MOCK_TRACE"

MOCK_SCENARIO="worker_failure"

expect_failure

test "$(cat "$MOCK_TRACE")" = "$(printf '%s\n' \
    'apply' \
    'rollout:deployment/signalo-web' \
    'rollout:deployment/signalo-worker')"

pass "T04 Echec rollout worker detecte"

for SCENARIO in \
    wrong_digest \
    not_ready \
    stale_generation \
    wrong_namespace \
    api_failure
do

    : > "$MOCK_TRACE"

    MOCK_SCENARIO="$SCENARIO"

    expect_failure

    grep -Fxq "get:signalo-web" "$MOCK_TRACE"

    pass "Rejet du scenario $SCENARIO"

done

: > "$MOCK_TRACE"

MOCK_SCENARIO="success"

MOCK_CONTEXT="arn:aws:eks:eu-west-3:123456789012:cluster/autre-cluster"

expect_failure

test ! -s "$MOCK_TRACE"

pass "T10 Cluster non autorise rejete"

test "$TOTAL" -eq 10

echo "SUCCESS: $TOTAL/10 tests de deploiement reussis"
