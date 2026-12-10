from pathlib import Path

import yaml


EXPECTED = {
    "web": {
        "DATABASE_URL": "db-app",
        "REDIS_URL": "redis",
        "AGENT_PASSWORD": "agent-password",
    },
    "worker": {
        "DATABASE_URL": "db-app",
        "REDIS_URL": "redis",
    },
    "migration": {
        "DATABASE_URL": "db-migrate",
    },
}

ACCOUNTS = {
    "web": "signalo-web",
    "worker": "signalo-worker",
    "migration": "signalo-migrate",
}

ROOT = Path(__file__).resolve().parents[1]

for component, expected in EXPECTED.items():
    path = (
        ROOT / "k8s" / "templates"
        / f"{component}-secret-references.yaml"
    )

    config = yaml.safe_load(path.read_text())

    assert config["serviceAccountName"] == ACCOUNTS[component]

    actual = {}

    for entry in config["containers"][0]["env"]:
        reference = entry["valueFrom"]["secretKeyRef"]

        assert "value" not in entry
        assert reference["key"] == entry["name"]
        assert entry["name"] not in actual

        actual[entry["name"]] = reference["name"]

    assert actual == expected

    print(f"PASS: {component}")

print("PASS: all secret reference configurations")
