"""Inventaire autorise des fichiers de livraison."""

MANIFESTS = frozenset({
    "k8s/app/base/configmap.yaml",
    "k8s/app/base/kustomization.yaml",
    "k8s/app/base/services.yaml",
    "k8s/app/base/storage-config.yaml",
    "k8s/app/base/web.yaml",
    "k8s/app/base/worker.yaml",
    "k8s/app/migration/kustomization.yaml",
    "k8s/app/migration/migration.yaml",
    "k8s/app/overlays/prod/migration/kustomization.yaml",
    "k8s/app/overlays/prod/migration/migration-patch.yaml",
    "k8s/app/overlays/prod/workloads/configmap-patch.yaml",
    "k8s/app/overlays/prod/workloads/disruption-budgets.yaml",
    "k8s/app/overlays/prod/workloads/kustomization.yaml",
    "k8s/app/overlays/prod/workloads/storage-patch.yaml",
    "k8s/app/overlays/prod/workloads/web-patch.yaml",
    "k8s/app/overlays/prod/workloads/worker-patch.yaml",
    "k8s/app/overlays/test/migration/kustomization.yaml",
    "k8s/app/overlays/test/workloads/kustomization.yaml",
})

DEPLOYMENT_SCRIPTS = frozenset({
    "scripts/acceptance/test-signalo.py",
    "scripts/acceptance/verify-results.py",
    "scripts/deploy-signalo-test.sh",
    "scripts/postgresql/check-post-migration.py",
    "scripts/postgresql/post-migration.sql",
    "scripts/prepare-signalo-acceptance.py",
    "scripts/prepare-signalo-db-check.py",
    "scripts/prepare-signalo-deployments.py",
    "scripts/prepare-signalo-migration.py",
    "scripts/render-signalo-prod.sh",
    "scripts/render-signalo-test.sh",
    "scripts/run-signalo-acceptance.sh",
    "scripts/run-signalo-cd-test.sh",
    "scripts/run-signalo-migration.sh",
    "scripts/verify-signalo-delivery.py",
})

SOURCE_FILES = MANIFESTS | DEPLOYMENT_SCRIPTS

PACKAGE_METADATA = frozenset({
    "release.json",
    "SHA256SUMS",
})

assert len(MANIFESTS) == 18

assert len(DEPLOYMENT_SCRIPTS) == 15

assert len(SOURCE_FILES) == 33
