#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

MANIFEST="${1:?Manifest de migration obligatoire}"
EXECUTION="${2:?Identifiant execution obligatoire}"
REFERENCE="${3:?Reference image obligatoire}"

NAMESPACE="test"
CLUSTER="signalo-eks"
TIMEOUT=360

[[ "$EXECUTION" =~ ^[a-z0-9][a-z0-9-]{0,39}$ ]]
[[ "$EXECUTION" != *- ]]

MIGRATION_JOB="signalo-migrate-$EXECUTION"
DB_CHECK_JOB="signalo-db-check-$EXECUTION"

umask 077

WORKDIR="$(mktemp -d)"

trap 'rm -rf -- "$WORKDIR"' EXIT

echo "=== Verification du contexte Kubernetes ==="

CONTEXT="$(kubectl config current-context)"

[[ "$CONTEXT" =~ ^arn:aws:eks:eu-west-3:[0-9]{12}:cluster/signalo-eks$ ]]

ACCOUNT_ID="$(aws sts get-caller-identity \
    --query Account --output text)"

[[ "$ACCOUNT_ID" =~ ^[0-9]{12}$ ]]

test "$CONTEXT" = \
    "arn:aws:eks:eu-west-3:$ACCOUNT_ID:cluster/$CLUSTER"

[[ "$REFERENCE" =~ ^${ACCOUNT_ID}\.dkr\.ecr\.eu-west-3\.amazonaws\.com/signalo@sha256:[a-f0-9]{64}$ ]]

echo "PASS: Cluster EKS autorise"
echo "PASS: Compte AWS et registre conformes"
echo "PASS: Namespace de recette impose"

echo
echo "=== Preparation des deux Jobs ==="

python3 "$ROOT/scripts/prepare-signalo-migration.py" \
    "$MANIFEST" \
    "$EXECUTION" \
    "$REFERENCE" \
    "$WORKDIR/migration.yaml"

python3 "$ROOT/scripts/prepare-signalo-db-check.py" \
    "$MANIFEST" \
    "$EXECUTION" \
    "$REFERENCE" \
    "$WORKDIR/db-check.yaml"

echo "PASS: Deux manifests prepares avant execution"

kube() {
    kubectl \
        --context "$CONTEXT" \
        --namespace "$NAMESPACE" \
        "$@"
}

run_job() {

    local JOB="$1"
    local FILE="$2"
    local START
    local STATUS

    echo
    echo "=== Execution du Job : $JOB ==="

    kube \
        --request-timeout=30s \
        create -f "$FILE"

    echo "PASS: Job cree"

    START="$SECONDS"

    while true
    do

        kube \
            --request-timeout=15s \
            get job "$JOB" \
            -o json > "$WORKDIR/status.json"

        STATUS="$(
            python3 - "$WORKDIR/status.json" "$JOB" <<'PY'
import json
import sys

with open(sys.argv[1]) as file:
    job = json.load(file)

metadata = job.get("metadata", {})

if (
    metadata.get("name") != sys.argv[2]
    or metadata.get("namespace") != "test"
):
    raise SystemExit("FAIL: Identite du Job incoherente")

conditions = job.get("status", {}).get(
    "conditions", []
)

active = {
    condition["type"]
    for condition in conditions
    if condition.get("status") == "True"
}

if "Failed" in active or "FailureTarget" in active:
    print("failed")
elif "Complete" in active:
    print("complete")
else:
    print("running")
PY
        )"

        case "$STATUS" in

            complete)
                echo "PASS: Job termine avec succes"
                echo "Job: $JOB"
                echo "Duree: $((SECONDS - START)) secondes"
                return 0
                ;;

            failed)
                echo "FAIL: Job en echec"
                echo "Job: $JOB"
                exit 1
                ;;

            running)
                if (( SECONDS - START >= TIMEOUT )); then
                    echo "FAIL: Delai execution depasse"
                    echo "Job: $JOB"
                    exit 1
                fi

                echo "INFO: Job en cours"
                sleep 5
                ;;

            *)
                echo "FAIL: Etat du Job inattendu"
                exit 1
                ;;

        esac

    done
}

echo
echo "=== 1. Migration applicative ==="

run_job \
    "$MIGRATION_JOB" \
    "$WORKDIR/migration.yaml"

echo "PASS: Migration applicative validee"

echo
echo "=== 2. Controle des permissions PostgreSQL ==="

run_job \
    "$DB_CHECK_JOB" \
    "$WORKDIR/db-check.yaml"

echo "PASS: Permissions PostgreSQL validees"

echo
echo "=== Resultat de la sequence ==="

echo "Migration: $MIGRATION_JOB"
echo "Controle PostgreSQL: $DB_CHECK_JOB"
echo "Namespace: $NAMESPACE"
echo "Image: $REFERENCE"

echo "SUCCESS: Sequence de migration validee"
