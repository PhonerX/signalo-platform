#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

MANIFEST="${1:?Manifest applicatif obligatoire}"
REFERENCE="${2:?Reference image obligatoire}"

NAMESPACE="test"
CLUSTER="signalo-eks"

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

echo "PASS: Cluster EKS autorise"
echo "PASS: Compte AWS et registre conformes"
echo "PASS: Namespace de recette impose"

kube() {

    kubectl \
        --context "$CONTEXT" \
        --namespace "$NAMESPACE" \
        "$@"
}

echo
echo "=== Preparation des deployments ==="

python3 "$ROOT/scripts/prepare-signalo-deployments.py" \
    "$MANIFEST" \
    "$REFERENCE" \
    "$WORKDIR/deployments.yaml"

echo
echo "=== Application des deployments ==="

kube \
    --request-timeout=30s \
    apply -f "$WORKDIR/deployments.yaml"

echo "PASS: Deployments appliques"

echo
echo "=== Controle des rollouts ==="

for COMPONENT in web worker
do

    NAME="signalo-$COMPONENT"

    kube \
        --request-timeout=310s \
        rollout status \
        "deployment/$NAME" \
        --timeout=300s

    echo "PASS: Rollout $NAME termine"

done

echo
echo "=== Verification finale des deployments ==="

for COMPONENT in web worker
do

    NAME="signalo-$COMPONENT"

    kube \
        --request-timeout=15s \
        get deployment "$NAME" \
        -o json > "$WORKDIR/$NAME.json"

    python3 - \
        "$WORKDIR/$NAME.json" \
        "$NAME" \
        "$REFERENCE" <<'PY'
import json
import sys

from pathlib import Path


def require(condition, message):
    if not condition:
        raise SystemExit(f"FAIL: {message}")


deployment = json.loads(
    Path(sys.argv[1]).read_text()
)

name = sys.argv[2]
reference = sys.argv[3]

metadata = deployment["metadata"]
spec = deployment["spec"]
status = deployment.get("status", {})

require(
    metadata["name"] == name
    and metadata["namespace"] == "test",
    "Identite du deployment incoherente"
)

containers = spec["template"]["spec"]["containers"]

require(
    len(containers) == 1
    and containers[0]["image"] == reference,
    "Digest du deployment inattendu"
)

desired = spec.get("replicas", 1)

require(
    desired > 0,
    "Nombre de replicas invalide"
)

require(
    status.get("observedGeneration", 0)
    >= metadata["generation"],
    "Generation du deployment non observee"
)

for field in (
    "replicas",
    "updatedReplicas",
    "readyReplicas",
    "availableReplicas"
):

    require(
        status.get(field, 0) == desired,
        f"Nombre de replicas non conforme : {field}"
    )

require(
    status.get("unavailableReplicas", 0) == 0,
    "Replicas indisponibles"
)

print(f"PASS: {name} - digest conforme")

print(
    f"PASS: {name} - "
    f"{desired}/{desired} replicas disponibles"
)
PY

done

echo
echo "=== Resultat du deploiement ==="

echo "Namespace: $NAMESPACE"
echo "Image: $REFERENCE"

echo "SUCCESS: Deployments de recette valides"
echo "INFO: Tests fonctionnels encore obligatoires"
