#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

WORKDIR="$(mktemp -d)"

trap 'rm -rf -- "$WORKDIR"' EXIT

mkdir -p "$WORKDIR/scripts"

cp "$ROOT/scripts/run-signalo-codebuild.sh" \
    "$WORKDIR/scripts/"

cat > "$WORKDIR/scripts/run-signalo-cd-test.sh" <<'MOCK'
#!/usr/bin/env bash

set -euo pipefail

printf '%s\n' "$@" > "$MOCK_TRACE"

exit "${MOCK_STATUS:-0}"
MOCK

export MOCK_TRACE="$WORKDIR/trace"

export MOCK_STATUS=0

export SIGNALO_VERSION=1.0.0
export CI_RUN_ID=123456
export CI_RUN_ATTEMPT=1
export PHOTO_BUCKET=signalo-test-photos-validation
export CI_BUCKET=signalo-ci-sources-validation

export DELIVERY_MODE=standard
export ACCEPT_TRAINING_EXCEPTION=false

TOTAL=0

run_launcher() {

    bash "$WORKDIR/scripts/run-signalo-codebuild.sh" \
        > "$WORKDIR/result.log" 2>&1
}

pass() {

    TOTAL=$((TOTAL + 1))

    echo "PASS: $1"
}

reject() {

    local DESCRIPTION="$1"

    rm -f "$MOCK_TRACE"

    if run_launcher
    then
        echo "FAIL: $DESCRIPTION"
        exit 1
    fi

    test ! -e "$MOCK_TRACE"

    pass "$DESCRIPTION"
}

# T01 : livraison standard.

run_launcher

diff -u \
    <(printf '%s\n' \
        standard \
        1.0.0 \
        123456 \
        1 \
        signalo-test-photos-validation \
        signalo-ci-sources-validation) \
    "$MOCK_TRACE"

pass "T01 Parametres standard transmis"

# T02 : livraison training.

export DELIVERY_MODE=training
export ACCEPT_TRAINING_EXCEPTION=true

run_launcher

diff -u \
    <(printf '%s\n' \
        training \
        1.0.0 \
        123456 \
        1 \
        signalo-test-photos-validation \
        signalo-ci-sources-validation \
        --accept-training-exception) \
    "$MOCK_TRACE"

pass "T02 Parametres training transmis"

# T03 : derogation absente.

export ACCEPT_TRAINING_EXCEPTION=false

reject "T03 Training sans derogation refuse"

# T04 : derogation incompatible.

export DELIVERY_MODE=standard
export ACCEPT_TRAINING_EXCEPTION=true

reject "T04 Derogation standard refusee"

# T05 : mode invalide.

export DELIVERY_MODE=production

reject "T05 Mode production refuse"

# T06 : execution CI invalide.

export DELIVERY_MODE=standard
export ACCEPT_TRAINING_EXCEPTION=false
export CI_RUN_ID=invalid

reject "T06 Identifiant CI invalide refuse"

export CI_RUN_ID=123456

# T07 : bucket production interdit.

export PHOTO_BUCKET=signalo-prod-photos-validation

reject "T07 Bucket production refuse"

export PHOTO_BUCKET=signalo-test-photos-validation

# T08 : echec de l'orchestrateur.

export MOCK_STATUS=1

rm -f "$MOCK_TRACE"

if run_launcher
then
    echo "FAIL: Echec CD non propage"
    exit 1
fi

test -s "$MOCK_TRACE"

if grep -Fq \
    "SUCCESS: Deploiement CodeBuild termine" \
    "$WORKDIR/result.log"
then
    echo "FAIL: Succes annonce apres echec CD"
    exit 1
fi

pass "T08 Echec orchestrateur propage"

test "$TOTAL" -eq 8

echo "SUCCESS: $TOTAL/8 tests lanceur CodeBuild reussis"
