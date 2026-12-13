#!/usr/bin/env python3

"""Verification des preuves de recette Signalo."""

import argparse
import re

from pathlib import Path


EXPECTED = {
    "R01": "Disponibilite et version conformes",
    "R02": "PostgreSQL Redis schema et stockage disponibles",
    "R03": "Formulaire citoyen accessible",
    "R04": "Signalement fictif cree",
    "R05": "Photo originale stockee et restituee",
    "R06": "Traitement asynchrone termine",
    "R07": "Consultation citoyenne validee",
    "R08": "Miniature JPEG valide",
    "R09": "Acces agent non authentifie refuse",
    "R10": "Authentification agent validee",
    "R11": "Modification du statut confirmee",
    "R12": "Notification Voirie enregistree",
    "R13": "Metriques web disponibles",
    "R14": "Metriques worker disponibles",
}

SUCCESS = "SUCCESS: 14/14 tests de recette reussis"


def require(condition, message):

    if not condition:
        raise SystemExit(f"FAIL: {message}")


def verify(lines, result):

    passed = []
    references = []
    success_count = 0
    failures = 0

    for line in lines:

        if line.startswith("FAIL:"):
            failures += 1
            continue

        match = re.fullmatch(
            r"PASS: (R[0-9]{2}) (.+)",
            line
        )

        if match:

            identifier, message = match.groups()

            require(
                identifier in EXPECTED,
                "Identifiant de test inattendu"
            )

            require(
                message == EXPECTED[identifier],
                "Message de test incoherent"
            )

            require(
                identifier not in passed,
                "Resultat de test duplique"
            )

            passed.append(identifier)

            print(
                f"PASS: {identifier} "
                f"{EXPECTED[identifier]}"
            )

        elif line.startswith("Reference:"):

            match = re.fullmatch(
                r"Reference: (SIG-[A-Z0-9]{1,32})",
                line
            )

            require(
                match is not None,
                "Reference de signalement invalide"
            )

            references.append(match.group(1))

        elif line == SUCCESS:

            success_count += 1

            require(
                passed == list(EXPECTED),
                "Succes annonce avant la fin des controles"
            )

    print(f"Controles valides: {len(passed)}/14")

    require(
        result == "complete",
        "Job de recette en echec"
    )

    require(
        failures == 0,
        "Echec fonctionnel detecte"
    )

    require(
        passed == list(EXPECTED),
        "Controles fonctionnels incomplets ou desordonnes"
    )

    require(
        success_count == 1,
        "Confirmation finale absente ou dupliquee"
    )

    require(
        len(references) == 1,
        "Reference de signalement absente ou ambigue"
    )

    print(f"Reference: {references[0]}")

    print(
        "SUCCESS: Resultats des 14 controles confirmes"
    )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("log")

    parser.add_argument(
        "result",
        choices=("complete", "failed")
    )

    args = parser.parse_args()

    path = Path(args.log)

    require(
        path.stat().st_size <= 1024 * 1024,
        "Journal de recette trop volumineux"
    )

    verify(
        path.read_text(
            encoding="utf-8"
        ).splitlines(),
        args.result
    )


if __name__ == "__main__":
    main()
