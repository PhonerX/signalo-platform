#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

cd "$ROOT"

WORKDIR="$(mktemp -d)"

trap 'rm -rf -- "$WORKDIR"' EXIT

mkdir -p "$WORKDIR/bin"

export MOCK_ROOT="$ROOT"
export MOCK_TRACE="$WORKDIR/trace.log"

export MOCK_CONTEXT="arn:aws:eks:eu-west-3:123456789012:cluster/signalo-eks"

export MOCK_REFERENCE="123456789012.dkr.ecr.eu-west-3.amazonaws.com/signalo@sha256:$(printf 'a%.0s' {1..64})"

export MOCK_SCENARIO="success"

export PYTHONDONTWRITEBYTECODE=1

cat > "$WORKDIR/bin/aws" <<'MOCK'
#!/usr/bin/env bash

set -euo pipefail

[[ "$1 $2" == "sts get-caller-identity" ]]

echo "123456789012"
MOCK

cat > "$WORKDIR/bin/kubectl" <<'MOCK'
#!/usr/bin/env python3

import importlib.util
import json
import os
import sys

from pathlib import Path

import yaml


args = sys.argv[1:]

scenario = os.environ["MOCK_SCENARIO"]

reference = os.environ["MOCK_REFERENCE"]

context = os.environ["MOCK_CONTEXT"]

job_name = "signalo-acceptance-training-validation-1"


def record(event):

    with open(os.environ["MOCK_TRACE"], "a") as file:

        file.write(event + "\n")


if args == ["config", "current-context"]:

    print(context)

    sys.exit(0)


assert args[args.index("--namespace") + 1] == "test"

assert args[args.index("--context") + 1] == context


if "create" in args:

    filename = args[args.index("-f") + 1]

    job = yaml.safe_load(
        Path(filename).read_text()
    )

    assert job["metadata"]["name"] == job_name

    assert job["metadata"]["namespace"] == "test"

    pod = job["spec"]["template"]["spec"]

    assert pod["serviceAccountName"] == (
        "signalo-acceptance"
    )

    assert pod["containers"][0]["image"] == reference

    record("create")

    if scenario == "create_failure":

        sys.exit(1)

    print("PASS: Job simule cree")


elif "get" in args:

    assert args[args.index("job") + 1] == job_name

    record("get")

    if scenario == "api_failure":

        sys.exit(1)

    condition = "Complete"

    namespace = "test"

    image = reference

    if scenario == "job_failure":

        condition = "Failed"

    if scenario == "failure_target":

        condition = "FailureTarget"

    if scenario == "wrong_namespace":

        namespace = "prod"

    if scenario == "wrong_digest":

        image = (
            reference.split("@")[0]
            + "@sha256:"
            + "b" * 64
        )

    print(json.dumps({

        "metadata": {
            "name": job_name,
            "namespace": namespace
        },

        "spec": {
            "template": {
                "spec": {
                    "containers": [{
                        "image": image
                    }]
                }
            }
        },

        "status": {
            "conditions": [{
                "type": condition,
                "status": "True"
            }]
        }
    }))


elif "logs" in args:

    assert f"job/{job_name}" in args

    record("logs")

    if scenario == "logs_failure":

        sys.exit(1)

    root = Path(os.environ["MOCK_ROOT"])

    spec = importlib.util.spec_from_file_location(

        "results",

        root / "scripts/acceptance/verify-results.py"
    )

    module = importlib.util.module_from_spec(spec)

    spec.loader.exec_module(module)

    lines = [

        f"PASS: {identifier} {message}"

        for identifier, message
        in module.EXPECTED.items()
    ]

    lines.insert(4, "Reference: SIG-ABC123")

    lines.append(module.SUCCESS)

    if scenario == "missing_result":

        lines.pop(0)

    if scenario == "functional_failure":

        lines.insert(
            0,
            "FAIL: Dependance indisponible"
        )

    if scenario == "missing_confirmation":

        lines.pop()

    if scenario == "unexpected_output":

        lines.insert(
            0,
            "DONNEE-SIMULEE-A-NE-PAS-PUBLIER"
        )

    print("\n".join(lines))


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

run_acceptance() {

    bash scripts/run-signalo-acceptance.sh \
        1.0.0 \
        training-validation-1 \
        "$MOCK_REFERENCE"
}

expect_failure() {

    if run_acceptance > "$WORKDIR/result.log" 2>&1
    then

        echo "FAIL: Recette erronee acceptee"

        exit 1

    fi

    if grep -Fq \
        "SUCCESS: Recette fonctionnelle validee" \
        "$WORKDIR/result.log"
    then

        echo "FAIL: Succes annonce apres echec"

        exit 1

    fi
}

echo "=== Tests execution de la recette ==="

# T01 : execution complete.

: > "$MOCK_TRACE"

run_acceptance > "$WORKDIR/result.log" 2>&1

EXPECTED="$(printf '%s\n' create get logs)"

test "$(cat "$MOCK_TRACE")" = "$EXPECTED"

grep -Fq \
    "SUCCESS: Recette fonctionnelle validee" \
    "$WORKDIR/result.log"

pass "T01 Recette complete reussie"

# T02 a T06 : erreurs apres creation.

for SCENARIO in \
    job_failure \
    failure_target \
    missing_result \
    functional_failure \
    missing_confirmation
do

    : > "$MOCK_TRACE"

    MOCK_SCENARIO="$SCENARIO"

    expect_failure

    test "$(cat "$MOCK_TRACE")" = "$EXPECTED"

    pass "Rejet du scenario $SCENARIO"

done

# T07 a T09 : erreurs de controle Kubernetes.

for SCENARIO in \
    wrong_digest \
    wrong_namespace \
    api_failure
do

    : > "$MOCK_TRACE"

    MOCK_SCENARIO="$SCENARIO"

    expect_failure

    test "$(cat "$MOCK_TRACE")" = \
        "$(printf '%s\n' create get)"

    pass "Rejet du scenario $SCENARIO"

done

# T10 : echec de creation.

: > "$MOCK_TRACE"

MOCK_SCENARIO="create_failure"

expect_failure

test "$(cat "$MOCK_TRACE")" = "create"

pass "T10 Echec de creation detecte"

# T11 : echec de recuperation des resultats.

: > "$MOCK_TRACE"

MOCK_SCENARIO="logs_failure"

expect_failure

test "$(cat "$MOCK_TRACE")" = "$EXPECTED"

pass "T11 Resultats indisponibles rejetes"

# T12 : filtrage des sorties inattendues.

: > "$MOCK_TRACE"

MOCK_SCENARIO="unexpected_output"

run_acceptance > "$WORKDIR/result.log" 2>&1

if grep -Fq \
    "DONNEE-SIMULEE-A-NE-PAS-PUBLIER" \
    "$WORKDIR/result.log"
then

    echo "FAIL: Sortie inattendue publiee"

    exit 1

fi

grep -Fq \
    "SUCCESS: Recette fonctionnelle validee" \
    "$WORKDIR/result.log"

pass "T12 Sorties inattendues filtrees"

# T13 : cluster non autorise.

: > "$MOCK_TRACE"

MOCK_SCENARIO="success"

MOCK_CONTEXT="arn:aws:eks:eu-west-3:123456789012:cluster/autre-cluster"

expect_failure

test ! -s "$MOCK_TRACE"

pass "T13 Cluster non autorise rejete"

test "$TOTAL" -eq 13

echo "SUCCESS: $TOTAL/13 tests execution recette reussis"
