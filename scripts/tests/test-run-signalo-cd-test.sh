#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

WORKDIR="$(mktemp -d)"

trap 'rm -rf -- "$WORKDIR"' EXIT

mkdir -p \
    "$WORKDIR/bin" \
    "$WORKDIR/repository/scripts"

cp \
    "$ROOT/scripts/run-signalo-cd-test.sh" \
    "$WORKDIR/repository/scripts/"

export MOCK_TRACE="$WORKDIR/trace.log"

export MOCK_SCENARIO="success"

export MOCK_ACCOUNT="123456789012"

export MOCK_REFERENCE="123456789012.dkr.ecr.eu-west-3.amazonaws.com/signalo@sha256:$(printf 'a%.0s' {1..64})"

export MOCK_CONTEXT="arn:aws:eks:eu-west-3:123456789012:cluster/signalo-eks"

export PYTHONDONTWRITEBYTECODE=1

# Simulation des scripts appeles par l'orchestrateur.

cat > "$WORKDIR/component.py" <<'PY'
#!/usr/bin/env python3

import json
import os
import sys

from pathlib import Path


name = Path(sys.argv[0]).name

args = sys.argv[1:]

scenario = os.environ["MOCK_SCENARIO"]

reference = os.environ["MOCK_REFERENCE"]


def record(event):

    with open(os.environ["MOCK_TRACE"], "a") as file:

        file.write(event + "\n")

    if scenario == event:

        raise SystemExit(1)


def option(key):

    return args[args.index(key) + 1]


if name == "verify-signalo-delivery.py":

    record("authorize-standard")

    assert option("--version") == "1.0.0"

    assert option("--execution") == "123456"

    assert option("--attempt") == "1"

    assert option("--bucket") == "signalo-ci-sources-validation"

    if scenario == "wrong-account":

        reference = reference.replace(
            "123456789012",
            "999999999999"
        )

    Path(option("--output")).write_text(
        reference + "\n"
    )


elif name == "verify-signalo-training-ci.py":

    record("authorize-training-ci")

    assert option("--version") == "1.0.0"

    assert option("--execution") == "123456"

    assert option("--attempt") == "1"

    assert option("--bucket") == "signalo-ci-sources-validation"

    assert option("--namespace") == "test"

    assert "--accept-training-exception" in args

    security_status = (
        "conforme"
        if scenario == "training-compliant"
        else "non_conforme"
    )

    Path(option("--output")).write_text(
        json.dumps({
            "version": "1.0.0",
            "mode": "training",
            "cluster": "signalo-eks",
            "namespace": "test",
            "security_status": security_status,
            "production_eligible": (
                scenario == "training-production"
            ),
            "image_reference": reference
        })
    )


elif name == "verify-signalo-training-delivery.py":

    record("authorize-training")

    assert option("--version") == "1.0.0"

    assert option("--namespace") == "test"

    assert "--accept-training-exception" in args

    Path(option("--output")).write_text(

        json.dumps({

            "version": "1.0.0",
            "mode": "training",
            "cluster": "signalo-eks",
            "namespace": "test",
            "security_status": "non_conforme",
            "production_eligible": False,
            "image_reference": reference
        })
    )


elif name == "render-signalo-test.sh":

    record("render")

    assert args[0] == reference.split("@")[0]

    assert args[1] == "signalo-test-photos-validation"

    assert args[2] == reference.split("@")[1]

    output = Path(args[3])

    output.mkdir(parents=True, exist_ok=True)

    for filename in (
        "migration.yaml",
        "workloads.yaml"
    ):

        (output / filename).write_text(
            "manifest-simule\n"
        )


elif name == "prepare-signalo-migration.py":

    record("preflight-migration")

    assert args[2] == reference

    Path(args[3]).write_text("migration\n")


elif name == "prepare-signalo-db-check.py":

    record("preflight-db")

    assert args[2] == reference

    Path(args[3]).write_text("postgresql\n")


elif name == "prepare-signalo-deployments.py":

    record("preflight-deployment")

    assert args[1] == reference

    Path(args[2]).write_text("deployment\n")


elif name == "prepare-signalo-acceptance.py":

    record("preflight-acceptance")

    assert args[0] == "1.0.0"

    assert args[2] == reference

    Path(args[3]).write_text("acceptance\n")


elif name == "run-signalo-migration.sh":

    record("migration")

    assert args[2] == reference


elif name == "deploy-signalo-test.sh":

    record("deployment")

    assert args[1] == reference


elif name == "run-signalo-acceptance.sh":

    record("acceptance")

    assert args[0] == "1.0.0"

    assert args[2] == reference


else:

    raise SystemExit(99)
PY

for NAME in \
    verify-signalo-delivery.py \
    verify-signalo-training-delivery.py \
    verify-signalo-training-ci.py \
    prepare-signalo-migration.py \
    prepare-signalo-db-check.py \
    prepare-signalo-deployments.py \
    prepare-signalo-acceptance.py
do

    cp \
        "$WORKDIR/component.py" \
        "$WORKDIR/repository/scripts/$NAME"

done

# Adaptateurs Bash pour les composants simules.

for NAME in \
    render-signalo-test.sh \
    run-signalo-migration.sh \
    deploy-signalo-test.sh \
    run-signalo-acceptance.sh
do

    cp \
        "$WORKDIR/component.py" \
        "$WORKDIR/repository/scripts/$NAME.py"

    cat > "$WORKDIR/repository/scripts/$NAME" <<'MOCK'
#!/usr/bin/env bash

set -euo pipefail

exec python3 - "$0" "$@" <<'PY'
import os
import sys

from pathlib import Path

target = sys.argv[1]

source = Path(target + ".py").read_text()

sys.argv = [target] + sys.argv[2:]

exec(compile(source, target, "exec"))
PY
MOCK

done

# Simulation stricte des commandes AWS.

cat > "$WORKDIR/bin/aws" <<'MOCK'
#!/usr/bin/env bash

set -euo pipefail

case "$1 $2" in

    "sts get-caller-identity")

        echo "$MOCK_ACCOUNT"

        ;;

    "eks update-kubeconfig")

        echo "connect" >> "$MOCK_TRACE"

        if [[ "$MOCK_SCENARIO" == "connect" ]]; then

            exit 1

        fi

        [[ "$*" == *"--name signalo-eks"* ]]

        [[ "$*" == *"--region eu-west-3"* ]]

        echo "PASS: Connexion EKS simulee"

        ;;

    *)

        exit 99

        ;;

esac
MOCK

# Simulation stricte de Kubernetes.

cat > "$WORKDIR/bin/kubectl" <<'MOCK'
#!/usr/bin/env python3

import json
import os
import sys

args = sys.argv[1:]

scenario = os.environ["MOCK_SCENARIO"]

if args == ["config", "current-context"]:

    if scenario == "wrong-context":

        print(
            "arn:aws:eks:eu-west-3:"
            "123456789012:cluster/autre-cluster"
        )

    else:

        print(os.environ["MOCK_CONTEXT"])

    sys.exit(0)

assert args[args.index("--namespace") + 1] == "test"

assert args[args.index("--context") + 1] == (
    os.environ["MOCK_CONTEXT"]
)

assert "get" in args

assert "jobs" in args

assert args[args.index("-l") + 1] == (
    "app.kubernetes.io/component in "
    "(migration,acceptance)"
)

with open(os.environ["MOCK_TRACE"], "a") as file:

    file.write("check-jobs\n")

if scenario == "api-failure":

    sys.exit(1)

items = []

if scenario == "unfinished-job":

    items.append({

        "metadata": {
            "name": "signalo-migrate-en-cours"
        },

        "status": {
            "active": 1
        }
    })

else:

    items.append({

        "metadata": {
            "name": "signalo-migrate-termine"
        },

        "status": {
            "conditions": [{
                "type": "Complete",
                "status": "True"
            }]
        }
    })

print(json.dumps({"items": items}))
MOCK

chmod +x \
    "$WORKDIR/bin/aws" \
    "$WORKDIR/bin/kubectl"

export PATH="$WORKDIR/bin:$PATH"

ORCHESTRATOR="$WORKDIR/repository/scripts/run-signalo-cd-test.sh"

TOTAL=0

pass() {

    TOTAL=$((TOTAL + 1))

    echo "PASS: $1"
}

run_standard() {

    bash "$ORCHESTRATOR" \
        standard \
        1.0.0 \
        123456 \
        1 \
        signalo-test-photos-validation \
        signalo-ci-sources-validation
}

run_training() {

    bash "$ORCHESTRATOR" \
        training \
        1.0.0 \
        training-validation-1 \
        signalo-test-photos-validation \
        --accept-training-exception
}

expect_failure() {

    if "$@" > "$WORKDIR/result.log" 2>&1
    then

        echo "FAIL: Livraison erronee acceptee"

        exit 1

    fi

    if grep -Fq \
        "SUCCESS: Livraison et recette fonctionnelle validees" \
        "$WORKDIR/result.log"
    then

        echo "FAIL: Succes annonce apres echec"

        exit 1

    fi
}

check_trace() {

    local EXPECTED="$1"

    if [[ "$(cat "$MOCK_TRACE")" != "$EXPECTED" ]]; then

        echo "FAIL: Sequence inattendue"

        echo "Sequence attendue :"

        printf '%s\n' "$EXPECTED"

        echo "Sequence obtenue :"

        cat "$MOCK_TRACE"

        exit 1

    fi
}

SEQUENCE=(

    authorize-standard

    render

    preflight-migration

    preflight-db

    preflight-deployment

    preflight-acceptance

    connect

    check-jobs

    migration

    deployment

    acceptance
)

SUCCESS_MESSAGE="SUCCESS: Livraison et recette fonctionnelle validees"

echo "=== Tests integration de l'orchestrateur CD ==="

# T01 : livraison standard.

: > "$MOCK_TRACE"

run_standard > "$WORKDIR/result.log" 2>&1

check_trace "$(printf '%s\n' "${SEQUENCE[@]}")"

grep -Fq "$SUCCESS_MESSAGE" "$WORKDIR/result.log"

pass "T01 Livraison standard complete"

# T02 : livraison training.

: > "$MOCK_TRACE"

run_training > "$WORKDIR/result.log" 2>&1

check_trace "$(printf '%s\n' \
    authorize-training "${SEQUENCE[@]:1}")"

grep -Fq "$SUCCESS_MESSAGE" "$WORKDIR/result.log"

grep -Fq \
    "Promotion en production interdite" \
    "$WORKDIR/result.log"

pass "T02 Livraison training complete"

# T03 : derogation absente.

: > "$MOCK_TRACE"

expect_failure \
    bash "$ORCHESTRATOR" \
    training \
    1.0.0 \
    training-validation-1 \
    signalo-test-photos-validation

test ! -s "$MOCK_TRACE"

pass "T03 Derogation obligatoire"

# T04 : mode inconnu.

: > "$MOCK_TRACE"

expect_failure \
    bash "$ORCHESTRATOR" \
    production \
    1.0.0

test ! -s "$MOCK_TRACE"

pass "T04 Mode non autorise rejete"

# T05 a T11 : blocage aux etapes prealables.

for INDEX in 0 1 2 3 4 5 6
do

    : > "$MOCK_TRACE"

    MOCK_SCENARIO="${SEQUENCE[$INDEX]}"

    expect_failure run_standard

    check_trace "$(printf '%s\n' \
        "${SEQUENCE[@]:0:$((INDEX + 1))}")"

    pass "Echec bloquant : $MOCK_SCENARIO"

done

# T12 : mauvais contexte Kubernetes.

: > "$MOCK_TRACE"

MOCK_SCENARIO="wrong-context"

expect_failure run_standard

check_trace "$(printf '%s\n' "${SEQUENCE[@]:0:7}")"

pass "T12 Contexte Kubernetes incorrect rejete"

# T13 et T14 : controles des Jobs existants.

for SCENARIO in \
    unfinished-job \
    api-failure
do

    : > "$MOCK_TRACE"

    MOCK_SCENARIO="$SCENARIO"

    expect_failure run_standard

    check_trace "$(printf '%s\n' "${SEQUENCE[@]:0:8}")"

    pass "Echec bloquant : $SCENARIO"

done

# T15 a T17 : blocage des etapes de livraison.

for INDEX in 8 9 10
do

    : > "$MOCK_TRACE"

    MOCK_SCENARIO="${SEQUENCE[$INDEX]}"

    expect_failure run_standard

    check_trace "$(printf '%s\n' \
        "${SEQUENCE[@]:0:$((INDEX + 1))}")"

    pass "Echec bloquant : $MOCK_SCENARIO"

done

# T18 : image issue d'un autre compte AWS.

: > "$MOCK_TRACE"

MOCK_SCENARIO="wrong-account"

expect_failure run_standard

check_trace "authorize-standard"

pass "T18 Compte AWS incorrect rejete"


run_training_ci() {

    bash "$ORCHESTRATOR" \
        training \
        1.0.0 \
        123456 \
        1 \
        signalo-test-photos-validation \
        signalo-ci-sources-validation \
        --accept-training-exception
}

# T19 : livraison CI training non conforme.

: > "$MOCK_TRACE"

MOCK_SCENARIO="success"

run_training_ci > "$WORKDIR/result.log" 2>&1

check_trace "$(printf '%s\n' \
    authorize-training-ci "${SEQUENCE[@]:1}")"

grep -Fq "$SUCCESS_MESSAGE" "$WORKDIR/result.log"

grep -Fq \
    "Promotion en production interdite" \
    "$WORKDIR/result.log"

pass "T19 Livraison CI training non conforme"

# T20 : livraison CI training conforme.

: > "$MOCK_TRACE"

MOCK_SCENARIO="training-compliant"

run_training_ci > "$WORKDIR/result.log" 2>&1

check_trace "$(printf '%s\n' \
    authorize-training-ci "${SEQUENCE[@]:1}")"

grep -Fq "$SUCCESS_MESSAGE" "$WORKDIR/result.log"

grep -Fq \
    "Promotion en production interdite" \
    "$WORKDIR/result.log"

pass "T20 Livraison CI training conforme"

# T21 : derogation absente.

: > "$MOCK_TRACE"

MOCK_SCENARIO="success"

expect_failure \
    bash "$ORCHESTRATOR" \
    training \
    1.0.0 \
    123456 \
    1 \
    signalo-test-photos-validation \
    signalo-ci-sources-validation

test ! -s "$MOCK_TRACE"

pass "T21 Derogation CI training obligatoire"

# T22 : autorisation CI en echec.

: > "$MOCK_TRACE"

MOCK_SCENARIO="authorize-training-ci"

expect_failure run_training_ci

check_trace "authorize-training-ci"

pass "T22 Echec autorisation CI training bloquant"

# T23 : promotion production interdite.

: > "$MOCK_TRACE"

MOCK_SCENARIO="training-production"

expect_failure run_training_ci

check_trace "authorize-training-ci"

pass "T23 Eligibilite production training rejetee"

# T24 : identifiant CI invalide.

: > "$MOCK_TRACE"

MOCK_SCENARIO="success"

expect_failure \
    bash "$ORCHESTRATOR" \
    training \
    1.0.0 \
    invalid \
    1 \
    signalo-test-photos-validation \
    signalo-ci-sources-validation \
    --accept-training-exception

test ! -s "$MOCK_TRACE"

pass "T24 Identifiant CI training invalide rejete"

test "$TOTAL" -eq 24

echo "SUCCESS: $TOTAL/24 tests integration CD reussis"
