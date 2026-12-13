#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

MODE="${DELIVERY_MODE:-standard}"
VERSION="${SIGNALO_VERSION:?Version obligatoire}"
RUN="${CI_RUN_ID:?Execution CI obligatoire}"
ATTEMPT="${CI_RUN_ATTEMPT:?Tentative CI obligatoire}"
PHOTOS="${PHOTO_BUCKET:?Bucket photos obligatoire}"
SOURCES="${CI_BUCKET:?Bucket CI obligatoire}"
EXCEPTION="${ACCEPT_TRAINING_EXCEPTION:-false}"

[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
[[ "$RUN" =~ ^[1-9][0-9]*$ ]]
[[ "$ATTEMPT" =~ ^[1-9][0-9]*$ ]]

[[ "$PHOTOS" =~ ^signalo-test-photos-[a-z0-9-]+$ ]]
[[ "$SOURCES" =~ ^signalo-ci-sources-[a-z0-9-]+$ ]]

echo "=== Identification du deploiement CodeBuild ==="

echo "Mode: $MODE"
echo "Version: $VERSION"
echo "Execution CI: $RUN"
echo "Tentative CI: $ATTEMPT"
echo "Environnement: test"

case "$MODE:$EXCEPTION" in

    standard:false)

        bash "$ROOT/scripts/run-signalo-cd-test.sh" \
            standard \
            "$VERSION" \
            "$RUN" \
            "$ATTEMPT" \
            "$PHOTOS" \
            "$SOURCES"

        ;;

    training:true)

        bash "$ROOT/scripts/run-signalo-cd-test.sh" \
            training \
            "$VERSION" \
            "$RUN" \
            "$ATTEMPT" \
            "$PHOTOS" \
            "$SOURCES" \
            --accept-training-exception

        ;;

    *)

        echo "FAIL: Parametres de livraison incompatibles"

        exit 1

        ;;

esac

echo "SUCCESS: Deploiement CodeBuild termine"
