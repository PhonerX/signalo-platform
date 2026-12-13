#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

WORKDIR="$(mktemp -d)"

trap 'rm -rf -- "$WORKDIR"' EXIT

mkdir -p \
    "$WORKDIR/bin" \
    "$WORKDIR/repository"

cp -a \
    "$ROOT/scripts" \
    "$WORKDIR/repository/"

export MOCK_TRACE="$WORKDIR/trace.log"

export MOCK_REFERENCE="123456789012.dkr.ecr.eu-west-3.amazonaws.com/signalo@sha256:$(printf 'a%.0s' {1..64})"

export MOCK_CONTEXT="arn:aws:eks:eu-west-3:123456789012:cluster/signalo-eks"

export PYTHONDONTWRITEBYTECODE=1

# Reduction des delais uniquement dans les copies temporaires.

python3 - "$WORKDIR/repository/scripts" <<'PY'
import re
import sys

from pathlib import Path

root = Path(sys.argv[1])

targets = {

    "run-signalo-migration.sh": 360,

    "run-signalo-acceptance.sh": 660
}

for filename, timeout in targets.items():

    path = root / filename

    content = path.read_text()

    content, count = re.subn(

        rf"(?m)^TIMEOUT={timeout}$",

        "TIMEOUT=2",

        content
    )

    assert count == 1, filename

    content, count = re.subn(

        r"(?m)^(\s*)sleep 5\s*$",

        r"\1sleep 1",

        content
    )

    assert count == 1, filename

    path.write_text(content)

    print(
        f"PASS: Delai de simulation reduit : {filename}"
    )
PY

# Simulation AWS.

cat > "$WORKDIR/bin/aws" <<'MOCK'
#!/usr/bin/env bash

set -euo pipefail

[[ "$1 $2" == "sts get-caller-identity" ]]

echo "123456789012"
MOCK

# Simulation d'un Job qui ne se termine jamais.

cat > "$WORKDIR/bin/kubectl" <<'MOCK'
#!/usr/bin/env python3

import json
import os
import sys

from pathlib import Path

import yaml


args = sys.argv[1:]

reference = os.environ["MOCK_REFERENCE"]

trace = Path(os.environ["MOCK_TRACE"])


def record(event):

    with trace.open("a") as file:

        file.write(event + "\n")


if args == ["config", "current-context"]:

    print(os.environ["MOCK_CONTEXT"])

    sys.exit(0)

if args[0] == "kustomize":

    raise SystemExit(99)

assert args[args.index("--namespace") + 1] == "test"

assert args[args.index("--context") + 1] == (
    os.environ["MOCK_CONTEXT"]
)

if "create" in args:

    filename = args[args.index("-f") + 1]

    job = yaml.safe_load(
        Path(filename).read_text()
    )

    record("create:" + job["metadata"]["name"])

    print("PASS: Job simule cree")

elif "get" in args:

    name = args[args.index("job") + 1]

    record("get:" + name)

    print(json.dumps({

        "metadata": {

            "name": name,

            "namespace": "test"
        },

        "spec": {

            "template": {

                "spec": {

                    "containers": [{

                        "image": reference
                    }]
                }
            }
        },

        "status": {

            "active": 1,

            "conditions": []
        }
    }))

else:

    sys.exit(99)
MOCK

chmod +x \
    "$WORKDIR/bin/aws" \
    "$WORKDIR/bin/kubectl"

# Rendu local reel avant activation des commandes simulees.

bash "$ROOT/scripts/render-signalo-test.sh" \
    "${MOCK_REFERENCE%@*}" \
    signalo-test-photos-validation \
    "${MOCK_REFERENCE##*@}" \
    "$WORKDIR/runtime"

export PATH="$WORKDIR/bin:$PATH"

cd "$WORKDIR/repository"

echo
echo "=== T01 Expiration de la migration ==="

: > "$MOCK_TRACE"

if timeout 15s bash scripts/run-signalo-migration.sh \
    "$WORKDIR/runtime/migration.yaml" \
    training-timeout-1 \
    "$MOCK_REFERENCE" \
    > "$WORKDIR/migration.log" 2>&1
then

    echo "FAIL: Migration non terminee acceptee"

    exit 1

else

    STATUS="$?"

fi

test "$STATUS" -ne 124

if ! grep -qiE \
    'FAIL:.*(delai|timeout|expiration)' \
    "$WORKDIR/migration.log"
then

    cat "$WORKDIR/migration.log"

    echo "FAIL: Expiration migration non confirmee"

    exit 1

fi

grep -Fxq \
    "create:signalo-migrate-training-timeout-1" \
    "$MOCK_TRACE"

grep -Fxq \
    "get:signalo-migrate-training-timeout-1" \
    "$MOCK_TRACE"

if grep -Fq "create:signalo-db-check-" "$MOCK_TRACE"
then

    echo "FAIL: Controle PostgreSQL cree apres expiration"

    exit 1

fi

echo "PASS: Expiration migration detectee"

echo "PASS: Controle PostgreSQL bloque"

echo
echo "=== T02 Expiration de la recette ==="

: > "$MOCK_TRACE"

if timeout 15s bash scripts/run-signalo-acceptance.sh \
    1.0.0 \
    training-timeout-2 \
    "$MOCK_REFERENCE" \
    > "$WORKDIR/acceptance.log" 2>&1
then

    echo "FAIL: Recette non terminee acceptee"

    exit 1

else

    STATUS="$?"

fi

test "$STATUS" -ne 124

grep -Fq \
    "FAIL: Delai de recette depasse" \
    "$WORKDIR/acceptance.log"

grep -Fxq \
    "create:signalo-acceptance-training-timeout-2" \
    "$MOCK_TRACE"

grep -Fxq \
    "get:signalo-acceptance-training-timeout-2" \
    "$MOCK_TRACE"

if grep -Fq \
    "SUCCESS: Recette fonctionnelle validee" \
    "$WORKDIR/acceptance.log"
then

    echo "FAIL: Succes annonce apres expiration"

    exit 1

fi

echo "PASS: Expiration recette detectee"

echo "PASS: Succes interdit apres expiration"

echo
echo "=== Verification des scripts originaux ==="

grep -Fxq \
    "TIMEOUT=360" \
    "$ROOT/scripts/run-signalo-migration.sh"

grep -Fxq \
    "TIMEOUT=660" \
    "$ROOT/scripts/run-signalo-acceptance.sh"

echo "PASS: Delais reels inchanges"

echo "SUCCESS: 2/2 tests expiration reussis"
