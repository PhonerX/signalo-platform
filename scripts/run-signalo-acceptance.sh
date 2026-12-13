#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

VERSION="${1:?Version obligatoire}"
EXECUTION="${2:?Identifiant execution obligatoire}"
REFERENCE="${3:?Reference image obligatoire}"

NAMESPACE="test"
CLUSTER="signalo-eks"
TIMEOUT=660

[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
[[ "$EXECUTION" =~ ^[a-z0-9][a-z0-9-]{0,39}$ ]]
[[ "$EXECUTION" != *- ]]

JOB="signalo-acceptance-$EXECUTION"

umask 077

WORKDIR="$(mktemp -d)"

trap 'rm -rf -- "$WORKDIR"' EXIT

echo "=== Verification du contexte Kubernetes ==="

CONTEXT="$(kubectl config current-context)"

ACCOUNT_ID="$(aws sts get-caller-identity \
    --query Account --output text)"

[[ "$ACCOUNT_ID" =~ ^[0-9]{12}$ ]]

test "$CONTEXT" = \
    "arn:aws:eks:eu-west-3:$ACCOUNT_ID:cluster/$CLUSTER"

[[ "$REFERENCE" =~ ^${ACCOUNT_ID}\.dkr\.ecr\.eu-west-3\.amazonaws\.com/signalo@sha256:[a-f0-9]{64}$ ]]

echo "PASS: Cluster et registre conformes"
echo "PASS: Namespace de recette impose"

kube() {

    kubectl \
        --context "$CONTEXT" \
        --namespace "$NAMESPACE" \
        "$@"
}

echo
echo "=== Preparation du Job de recette ==="

python3 "$ROOT/scripts/prepare-signalo-acceptance.py" \
    "$VERSION" \
    "$EXECUTION" \
    "$REFERENCE" \
    "$WORKDIR/acceptance.yaml"

echo
echo "=== Execution de la recette ==="

kube \
    --request-timeout=30s \
    create -f "$WORKDIR/acceptance.yaml"

START="$SECONDS"

RESULT="running"

while true
do

    kube \
        --request-timeout=15s \
        get job "$JOB" \
        -o json > "$WORKDIR/status.json"

    RESULT="$(
        python3 - \
            "$WORKDIR/status.json" \
            "$JOB" \
            "$REFERENCE" <<'PY'
import json
import sys

from pathlib import Path

job = json.loads(
    Path(sys.argv[1]).read_text()
)

metadata = job["metadata"]

if (
    metadata["name"] != sys.argv[2]
    or metadata["namespace"] != "test"
):
    raise SystemExit(
        "FAIL: Identite du Job incoherente"
    )

containers = job["spec"]["template"]["spec"][
    "containers"
]

if (
    len(containers) != 1
    or containers[0]["image"] != sys.argv[3]
):
    raise SystemExit(
        "FAIL: Digest du Job incoherent"
    )

conditions = {
    item["type"]
    for item in job.get("status", {}).get(
        "conditions", []
    )
    if item.get("status") == "True"
}

if conditions & {"Failed", "FailureTarget"}:
    print("failed")

elif "Complete" in conditions:
    print("complete")

else:
    print("running")
PY
    )"

    case "$RESULT" in

        complete|failed)
            break
            ;;

        running)

            if (( SECONDS - START >= TIMEOUT )); then

                echo "FAIL: Delai de recette depasse"

                exit 1

            fi

            echo "INFO: Recette fonctionnelle en cours"

            sleep 5

            ;;

        *)

            echo "FAIL: Etat du Job inattendu"

            exit 1

            ;;

    esac

done

echo
echo "=== Recuperation des resultats ==="

kube \
    --request-timeout=30s \
    logs "job/$JOB" \
    --container acceptance \
    > "$WORKDIR/acceptance.log"

python3 \
    "$ROOT/scripts/acceptance/verify-results.py" \
    "$WORKDIR/acceptance.log" \
    "$RESULT"

test "$RESULT" = "complete"

echo
echo "=== Resultat de la recette ==="

echo "Version: $VERSION"
echo "Execution: $EXECUTION"
echo "Job: $JOB"
echo "Namespace: $NAMESPACE"
echo "Image: $REFERENCE"
echo "Duree: $((SECONDS - START)) secondes"

echo "SUCCESS: Recette fonctionnelle validee"
