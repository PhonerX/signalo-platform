#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

MODE="${1:?Mode de livraison obligatoire}"
VERSION="${2:?Version obligatoire}"

export AWS_REGION=eu-west-3
export AWS_DEFAULT_REGION=eu-west-3
export AWS_PAGER=""

umask 077

WORKDIR="$(mktemp -d)"

trap 'rm -rf -- "$WORKDIR"' EXIT

[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]

case "$MODE" in

    standard)

        test "$#" -eq 6

        RUN="${3}"
        ATTEMPT="${4}"
        PHOTO_BUCKET="${5}"
        CI_BUCKET="${6}"

        [[ "$RUN" =~ ^[1-9][0-9]*$ ]]
        [[ "$ATTEMPT" =~ ^[1-9][0-9]*$ ]]

        EXECUTION="ci-$RUN-$ATTEMPT"

        ;;

    training)

        case "$#" in

            5)

                TRAINING_SOURCE="retained"

                EXECUTION="${3}"
                PHOTO_BUCKET="${4}"

                test "$5" = "--accept-training-exception"

                [[ "$EXECUTION" == training-* ]]

                ;;

            7)

                TRAINING_SOURCE="ci"

                RUN="${3}"
                ATTEMPT="${4}"
                PHOTO_BUCKET="${5}"
                CI_BUCKET="${6}"

                test "$7" = "--accept-training-exception"

                [[ "$RUN" =~ ^[1-9][0-9]*$ ]]
                [[ "$ATTEMPT" =~ ^[1-9][0-9]*$ ]]

                EXECUTION="training-$RUN-$ATTEMPT"

                ;;

            *)

                echo "FAIL: Arguments training invalides"

                exit 1

                ;;

        esac

        ;;

    *)

        echo "FAIL: Mode de livraison inconnu"
        exit 1

        ;;

esac

[[ "$EXECUTION" =~ ^[a-z0-9][a-z0-9-]{0,39}$ ]]
[[ "$EXECUTION" != *- ]]

[[ "$PHOTO_BUCKET" =~ ^signalo-test-photos-[a-z0-9-]+$ ]]

echo "=== Identification de la livraison ==="

echo "Mode: $MODE"
echo "Version: $VERSION"
echo "Execution: $EXECUTION"
echo "Environnement: test"

echo
echo "=== 1. Autorisation de livraison ==="

case "$MODE" in

    standard)

        python3 "$ROOT/scripts/verify-signalo-delivery.py" \
            --bucket "$CI_BUCKET" \
            --version "$VERSION" \
            --execution "$RUN" \
            --attempt "$ATTEMPT" \
            --output "$WORKDIR/reference.txt"

        REFERENCE="$(cat "$WORKDIR/reference.txt")"

        ;;

    training)

        if [[ "$TRAINING_SOURCE" == "ci" ]]; then

            python3 "$ROOT/scripts/verify-signalo-training-ci.py" \
                --bucket "$CI_BUCKET" \
                --version "$VERSION" \
                --execution "$RUN" \
                --attempt "$ATTEMPT" \
                --namespace test \
                --accept-training-exception \
                --output "$WORKDIR/delivery.json"

        else

            python3 "$ROOT/scripts/verify-signalo-training-delivery.py" \
                --version "$VERSION" \
                --namespace test \
                --accept-training-exception \
                --output "$WORKDIR/delivery.json"

        fi

        REFERENCE="$(
            python3 - "$WORKDIR/delivery.json" "$VERSION" <<'PY'
import json
import sys

from pathlib import Path

record = json.loads(
    Path(sys.argv[1]).read_text()
)

assert record["version"] == sys.argv[2]
assert record["mode"] == "training"
assert record["cluster"] == "signalo-eks"
assert record["namespace"] == "test"
assert record["security_status"] in (
    "non_conforme",
    "conforme"
)
assert record["production_eligible"] is False

print(record["image_reference"])
PY
        )"

        echo "WARNING: Derogation pedagogique active"

        echo "WARNING: Promotion en production interdite"

        ;;

esac

ACCOUNT_ID="$(aws sts get-caller-identity \
    --query Account --output text)"

[[ "$ACCOUNT_ID" =~ ^[0-9]{12}$ ]]

[[ "$REFERENCE" =~ ^${ACCOUNT_ID}\.dkr\.ecr\.eu-west-3\.amazonaws\.com/signalo@sha256:[a-f0-9]{64}$ ]]

ECR_URL="${REFERENCE%@*}"
DIGEST="${REFERENCE##*@}"

echo "PASS: Reference de livraison autorisee"

echo
echo "=== 2. Rendu des manifests ==="

bash "$ROOT/scripts/render-signalo-test.sh" \
    "$ECR_URL" \
    "$PHOTO_BUCKET" \
    "$DIGEST" \
    "$WORKDIR/runtime"

echo
echo "=== 3. Validation prealable des manifests ==="

python3 "$ROOT/scripts/prepare-signalo-migration.py" \
    "$WORKDIR/runtime/migration.yaml" \
    "$EXECUTION" \
    "$REFERENCE" \
    "$WORKDIR/preflight-migration.yaml"

python3 "$ROOT/scripts/prepare-signalo-db-check.py" \
    "$WORKDIR/runtime/migration.yaml" \
    "$EXECUTION" \
    "$REFERENCE" \
    "$WORKDIR/preflight-db-check.yaml"

python3 "$ROOT/scripts/prepare-signalo-deployments.py" \
    "$WORKDIR/runtime/workloads.yaml" \
    "$REFERENCE" \
    "$WORKDIR/preflight-deployments.yaml"

python3 "$ROOT/scripts/prepare-signalo-acceptance.py" \
    "$VERSION" \
    "$EXECUTION" \
    "$REFERENCE" \
    "$WORKDIR/preflight-acceptance.yaml"

echo "PASS: Tous les manifests valides"

echo
echo "=== 4. Connexion au cluster EKS ==="

export KUBECONFIG="$WORKDIR/kubeconfig"

aws eks update-kubeconfig \
    --region eu-west-3 \
    --name signalo-eks \
    --kubeconfig "$KUBECONFIG"

CONTEXT="$(kubectl config current-context)"

test "$CONTEXT" = \
    "arn:aws:eks:eu-west-3:$ACCOUNT_ID:cluster/signalo-eks"

echo "PASS: Contexte Kubernetes conforme"

echo
echo "=== 5. Verification des Jobs existants ==="

kubectl \
    --context "$CONTEXT" \
    --namespace test \
    --request-timeout=15s \
    get jobs \
    -l 'app.kubernetes.io/component in (migration,acceptance)' \
    -o json > "$WORKDIR/jobs.json"

python3 - "$WORKDIR/jobs.json" <<'PY'
import json
import sys

from pathlib import Path

payload = json.loads(
    Path(sys.argv[1]).read_text()
)

for job in payload["items"]:

    conditions = job.get("status", {}).get(
        "conditions", []
    )

    terminal = any(
        item.get("type") in ("Complete", "Failed")
        and item.get("status") == "True"
        for item in conditions
    )

    if not terminal:

        raise SystemExit(
            "FAIL: Job de migration ou recette non termine"
        )

print("PASS: Aucun Job de migration ou recette non termine")
PY

echo
echo "=== 6. Migration et controle PostgreSQL ==="

bash "$ROOT/scripts/run-signalo-migration.sh" \
    "$WORKDIR/runtime/migration.yaml" \
    "$EXECUTION" \
    "$REFERENCE"

echo
echo "=== 7. Deploiement applicatif ==="

bash "$ROOT/scripts/deploy-signalo-test.sh" \
    "$WORKDIR/runtime/workloads.yaml" \
    "$REFERENCE"

echo
echo "=== 8. Recette fonctionnelle automatisee ==="

bash "$ROOT/scripts/run-signalo-acceptance.sh" \
    "$VERSION" \
    "$EXECUTION" \
    "$REFERENCE"

echo
echo "=== Resultat de la livraison ==="

echo "Mode: $MODE"
echo "Version: $VERSION"
echo "Execution: $EXECUTION"
echo "Namespace: test"
echo "Image: $REFERENCE"

echo "SUCCESS: Livraison et recette fonctionnelle validees"

echo "INFO: Aucune autorisation de production delivree"
