"""Decisions de gestion des identifiants de production."""

from enum import Enum

class InitializationAction(Enum):

    INITIALIZE = "initialiser"
    RESUME = "reprendre"
    PRESERVE = "conserver"

def determine_postgres_action(
    secret_exists,
    role_exists,
    authentication_valid=None,
):

    if type(secret_exists) is not bool:
        raise ValueError("Etat du secret invalide")

    if type(role_exists) is not bool:
        raise ValueError("Etat du compte invalide")

    if authentication_valid is not None:
        if type(authentication_valid) is not bool:
            raise ValueError("Etat authentification invalide")

    if not secret_exists and role_exists:

        raise ValueError(
            "Compte existant sans secret : "
            "intervention administrative requise"
        )

    if secret_exists and role_exists:

        if authentication_valid is not True:

            raise ValueError(
                "Identifiants existants non verifies : "
                "initialisation bloquee"
            )

        return InitializationAction.PRESERVE

    if authentication_valid is not None:

        raise ValueError(
            "Etat authentification incoherent"
        )

    if secret_exists:

        return InitializationAction.RESUME

    return InitializationAction.INITIALIZE

def determine_agent_action(secret_exists):

    if type(secret_exists) is not bool:

        raise ValueError("Etat du secret agent invalide")

    if secret_exists:

        return InitializationAction.PRESERVE

    return InitializationAction.INITIALIZE

def current_version(metadata):

    if not isinstance(metadata, dict):

        raise ValueError("Metadonnees invalides")

    if metadata.get("DeletedDate"):

        raise ValueError("Secret en cours de suppression")

    if metadata.get("RotationEnabled"):

        raise ValueError(
            "Rotation active : initialisation interdite"
        )

    versions = metadata.get("VersionIdsToStages", {})

    if not isinstance(versions, dict):

        raise ValueError("Versions invalides")

    for version, stages in versions.items():

        if not isinstance(version, str) or not version:

            raise ValueError("Identifiant de version invalide")

        if not isinstance(stages, list):

            raise ValueError("Etiquettes de version invalides")

        if any(
            not isinstance(stage, str)
            for stage in stages
        ):

            raise ValueError("Etiquette invalide")

        if "AWSPENDING" in stages:

            raise ValueError(
                "Rotation ou version en attente"
            )

    if not versions:

        return None

    current = [
        version
        for version, stages in versions.items()
        if "AWSCURRENT" in stages
    ]

    if len(current) != 1:

        raise ValueError(
            "Version AWSCURRENT absente ou multiple"
        )

    return current[0]
