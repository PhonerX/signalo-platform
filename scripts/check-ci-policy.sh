#!/usr/bin/env bash

set -euo pipefail

MODE="${1:?Mode obligatoire}"
EXCEPTION="${2:?Acceptation obligatoire}"
SCAN_STATUS="${3:?Resultat analyse obligatoire}"

test "$#" -eq 3

case "$MODE:$EXCEPTION" in

    standard:false|training:true)
        ;;

    *)
        echo "FAIL: Parametres de livraison incompatibles"
        exit 1
        ;;

esac

case "$SCAN_STATUS" in

    0)

        echo "PASS: Analyse de securite conforme"

        ;;

    42)

        if [[ "$MODE" != "training" ]]; then

            echo "FAIL: Vulnerabilites bloquantes"

            exit 1

        fi

        echo "WARNING: Vulnerabilites bloquantes identifiees"
        echo "WARNING: Derogation pedagogique acceptee"

        ;;

    *)

        echo "FAIL: Analyse de securite non valide"

        exit 1

        ;;

esac

if [[ "$MODE" == "training" ]]; then

    echo "WARNING: Livraison reservee au training"
    echo "WARNING: Promotion en production interdite"

fi

echo "SUCCESS: Politique CI respectee"
