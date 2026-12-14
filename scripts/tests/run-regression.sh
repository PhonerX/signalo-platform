#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

cd "$ROOT"

export PYTHONDONTWRITEBYTECODE=1

TOTAL=0

run_suite() {

    local DESCRIPTION="$1"
    local COUNT="$2"

    shift 2

    echo
    echo "=== $DESCRIPTION ==="

    "$@"

    TOTAL=$((TOTAL + COUNT))

    echo "PASS: Suite validee"
}

command -v python3
command -v kubectl

python3 -c 'import yaml; import hcl2'

echo "=== Verification de la syntaxe Bash ==="

while IFS= read -r -d '' FILE
do
    bash -n "$FILE"
done < <(
    find scripts -type f -name '*.sh' -print0
)

echo "PASS: Syntaxe Bash valide"

echo "=== Verification de la syntaxe Python ==="

python3 - <<'PY'
import ast

from pathlib import Path

for path in sorted(Path("scripts").rglob("*.py")):

    ast.parse(
        path.read_text(encoding="utf-8"),
        filename=str(path)
    )

print("PASS: Syntaxe Python valide")
PY

run_suite \
    "Publication ECR" 26 \
    python3 scripts/tests/test_publish_signalo_image.py

run_suite \
    "Rendu Kubernetes" 14 \
    bash scripts/tests/test-render-signalo-test.sh

run_suite \
    "Autorisation standard" 26 \
    python3 scripts/tests/test_verify_signalo_delivery.py

run_suite \
    "Migration PostgreSQL" 8 \
    bash scripts/tests/test-run-signalo-migration.sh

run_suite \
    "Deploiement Kubernetes" 10 \
    bash scripts/tests/test-deploy-signalo-test.sh

run_suite \
    "Verification des resultats de recette" 15 \
    python3 scripts/tests/test_verify_acceptance_results.py

run_suite \
    "Execution de la recette" 13 \
    bash scripts/tests/test-run-signalo-acceptance.sh

run_suite \
    "Integration de l'orchestrateur CD" 24 \
    bash scripts/tests/test-run-signalo-cd-test.sh

run_suite \
    "Delais d'expiration" 2 \
    bash scripts/tests/test-signalo-timeouts.sh

run_suite \
    "Classification Trivy" 15 \
    python3 scripts/tests/test_check_trivy_report.py

run_suite \
    "Politique CI" 15 \
    bash scripts/tests/test-ci-policy.sh

run_suite \
    "Generation des descripteurs training" 9 \
    bash scripts/tests/test-create-training-delivery.sh

run_suite \
    "Autorisation CI training" 16 \
    python3 scripts/tests/test_training_ci_delivery.py

run_suite \
    "Lanceur CodeBuild" 8 \
    bash scripts/tests/test-run-signalo-codebuild.sh

run_suite \
    "Autorisations IAM production" 34 \
    python3 scripts/test_prod_iam.py

run_suite \
    "Autorisations RBAC production" 46 \
    python3 scripts/test_prod_rbac.py

run_suite \
    "Configuration Kubernetes production" 34 \
    python3 scripts/test_prod_kubernetes.py

run_suite \
    "Generation deterministe admission" 1 \
    python3 scripts/generate-prod-admission.py --check

run_suite \
    "Stockage des artefacts CD" 18 \
    python3 scripts/test_cd_artifacts.py

run_suite \
    "Metadonnees de livraison" 25 \
    python3 scripts/test_release_package_metadata.py

run_suite \
    "Securite des packages de livraison" 32 \
    python3 scripts/test_release_package_security.py

test "$TOTAL" -eq 391

echo
echo "SUCCESS: 21 suites de non-regression validees"
echo "SUCCESS: $TOTAL scenarios de reference couverts"
