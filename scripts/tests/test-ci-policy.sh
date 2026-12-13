#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

SCRIPT="$ROOT/scripts/check-ci-policy.sh"

TOTAL=0

expect_success() {

    local DESCRIPTION="$1"
    shift

    if ! bash "$SCRIPT" "$@" > /dev/null 2>&1
    then
        echo "FAIL: $DESCRIPTION"
        exit 1
    fi

    TOTAL=$((TOTAL + 1))

    echo "PASS: $DESCRIPTION"
}

expect_failure() {

    local DESCRIPTION="$1"
    shift

    if bash "$SCRIPT" "$@" > /dev/null 2>&1
    then
        echo "FAIL: $DESCRIPTION"
        exit 1
    fi

    TOTAL=$((TOTAL + 1))

    echo "PASS: $DESCRIPTION"
}

expect_success \
    "T01 Livraison standard conforme" \
    standard false 0

expect_failure \
    "T02 Vulnerabilites bloquantes en standard" \
    standard false 42

expect_failure \
    "T03 Erreur scanner en standard" \
    standard false 1

expect_success \
    "T04 Livraison training conforme" \
    training true 0

expect_success \
    "T05 Derogation training apres analyse valide" \
    training true 42

expect_failure \
    "T06 Erreur scanner en training" \
    training true 1

expect_failure \
    "T07 Training sans derogation" \
    training false 42

expect_failure \
    "T08 Training conforme sans derogation" \
    training false 0

expect_failure \
    "T09 Derogation interdite en standard" \
    standard true 0

expect_failure \
    "T10 Mode inconnu" \
    production true 0

expect_failure \
    "T11 Expiration du scanner" \
    training true 124

expect_failure \
    "T12 Interruption du scanner" \
    training true 137

expect_failure \
    "T13 Resultat inattendu" \
    training true 99

expect_failure \
    "T14 Acceptation invalide" \
    training yes 42

expect_failure \
    "T15 Argument manquant" \
    training true

test "$TOTAL" -eq 15

echo "SUCCESS: $TOTAL/15 tests politique CI reussis"
