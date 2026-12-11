#!/usr/bin/env python3

from pathlib import Path
import yaml

documents = []

for filename in (
    "/tmp/signalo-migration-test.yaml",
    "/tmp/signalo-workloads-test.yaml",
):
    documents.extend(
        d for d in yaml.safe_load_all(
            Path(filename).read_text()
        ) if d
    )

assert len(documents) == 7
print("PASS: Seven Kubernetes resources")

assert all(
    d["metadata"]["namespace"] == "test"
    for d in documents
)
print("PASS: Test namespace")

workloads = [
    d for d in documents
    if d["kind"] in ("Job", "Deployment")
]

assert len(workloads) == 3
print("PASS: Three workloads")

expected_secrets = {
    "signalo-migrate": {
        "DATABASE_URL": "db-migrate"
    },
    "signalo-web": {
        "DATABASE_URL": "db-app",
        "REDIS_URL": "redis",
        "AGENT_PASSWORD": "agent-password",
    },
    "signalo-worker": {
        "DATABASE_URL": "db-app",
        "REDIS_URL": "redis",
    },
}

for workload in workloads:
    name = workload["metadata"]["name"]
    pod = workload["spec"]["template"]["spec"]
    container = pod["containers"][0]

    assert pod["serviceAccountName"] == name
    assert pod["automountServiceAccountToken"] is False
    assert pod["priorityClassName"] == "signalo-test"

    security = pod["securityContext"]

    assert security["runAsNonRoot"] is True
    assert security["runAsUser"] == 10001
    assert security["runAsGroup"] == 10001
    assert security["fsGroup"] == 10001
    assert security["seccompProfile"]["type"] == "RuntimeDefault"

    security = container["securityContext"]

    assert security["allowPrivilegeEscalation"] is False
    assert security["readOnlyRootFilesystem"] is True
    assert "ALL" in security["capabilities"]["drop"]

    assert container["image"] == (
        "registry.invalid/signalo@sha256:"
        "fd47c76cf9fb6f554bfd3729223af513315"
        "dff263aede4dee8ff852d2813ff3d"
    )

    actual_secrets = {}

    for env in container.get("env", []):
        ref = env["valueFrom"]["secretKeyRef"]
        assert ref["key"] == env["name"]
        assert env["name"] not in actual_secrets
        actual_secrets[env["name"]] = ref["name"]

    assert actual_secrets == expected_secrets[name]

    if workload["kind"] == "Deployment":
        for probe in (
            "startupProbe",
            "readinessProbe",
            "livenessProbe",
        ):
            assert probe in container

        assert len(container["envFrom"]) == 2

        configs = {
            e["configMapRef"]["name"]
            for e in container["envFrom"]
        }

        assert configs == {
            "signalo-config",
            "signalo-storage",
        }

    print(f"PASS: {name}")

services = [
    d for d in documents if d["kind"] == "Service"
]

assert len(services) == 2

assert all(
    d["spec"]["type"] == "ClusterIP"
    for d in services
)

print("PASS: Internal services only")

storage = [
    d for d in documents
    if d["kind"] == "ConfigMap"
    and d["metadata"]["name"] == "signalo-storage"
]

assert len(storage) == 1
assert storage[0]["data"]["S3_BUCKET"] == "REPLACE_WITH_TEST_BUCKET"

print("PASS: Intentional S3 placeholder preserved")

assert not any(
    d["kind"] in ("Secret", "Ingress")
    for d in documents
)

print("PASS: No embedded Secrets or public ingress")

print("SUCCESS: Offline manifest checks passed")
