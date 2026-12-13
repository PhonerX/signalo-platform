#!/usr/bin/env python3

"""Validation du rapport de vulnerabilites Trivy."""

import json
import sys

from collections import Counter
from pathlib import Path


SEVERITIES = (
    "CRITICAL",
    "HIGH",
    "MEDIUM",
    "LOW",
    "UNKNOWN"
)


def require(condition, message):

    if not condition:

        raise ValueError(message)


def analyse(report):

    require(
        isinstance(report, dict),
        "Structure du rapport invalide"
    )

    require(
        report.get("SchemaVersion") == 2,
        "Version du schema Trivy invalide"
    )

    require(
        report.get("ArtifactType") == "container_image",
        "Type de rapport Trivy inattendu"
    )

    results = report.get("Results")

    require(
        isinstance(results, list) and bool(results),
        "Resultats Trivy absents"
    )

    counts = Counter()

    classes = set()

    for result in results:

        require(
            isinstance(result, dict),
            "Resultat Trivy invalide"
        )

        require(
            isinstance(result.get("Target"), str)
            and bool(result["Target"].strip()),
            "Cible Trivy absente"
        )

        category = result.get("Class")

        require(
            isinstance(category, str)
            and bool(category.strip()),
            "Classe Trivy absente"
        )

        classes.add(category)

        vulnerabilities = result.get("Vulnerabilities")

        if vulnerabilities is None:

            vulnerabilities = []

        require(
            isinstance(vulnerabilities, list),
            "Liste des vulnerabilites invalide"
        )

        for vulnerability in vulnerabilities:

            require(
                isinstance(vulnerability, dict),
                "Vulnerabilite invalide"
            )

            identifier = vulnerability.get(
                "VulnerabilityID"
            )

            require(
                isinstance(identifier, str)
                and bool(identifier.strip()),
                "Identifiant de vulnerabilite absent"
            )

            severity = vulnerability.get("Severity")

            require(
                severity in SEVERITIES,
                "Severite de vulnerabilite invalide"
            )

            counts[severity] += 1

    require(
        "os-pkgs" in classes,
        "Analyse des paquets systeme absente"
    )

    return counts


def main():

    if len(sys.argv) != 2:

        raise SystemExit(
            "FAIL: Chemin du rapport Trivy obligatoire"
        )

    try:

        report = json.loads(
            Path(sys.argv[1]).read_text(
                encoding="utf-8"
            )
        )

        counts = analyse(report)

    except ValueError as error:

        if isinstance(error, json.JSONDecodeError):

            print("FAIL: Rapport JSON Trivy invalide")

        else:

            print(f"FAIL: {error}")

        return 1

    except Exception as error:

        print(
            "FAIL: Lecture du rapport Trivy impossible "
            f"({type(error).__name__})"
        )

        return 1

    print("PASS: Rapport Trivy valide")

    print("=== Resultats de l'analyse ===")

    for severity in SEVERITIES:

        print(f"{severity}: {counts[severity]}")

    print(f"TOTAL: {sum(counts.values())}")

    if counts["CRITICAL"] or counts["HIGH"]:

        print(
            "FAIL: Vulnerabilites HIGH "
            "ou CRITICAL non acceptees"
        )

        return 42

    print("PASS: Politique de securite respectee")

    return 0


if __name__ == "__main__":

    sys.exit(main())
