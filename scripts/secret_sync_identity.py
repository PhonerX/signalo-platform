"""Validation de l'identite administrative — D-11."""

import re

from secret_sync_config import validate_environment

AWS_REGION = "eu-west-3"
EKS_CLUSTER_NAME = "signalo-eks"


def expected_role_name(environment):
    validate_environment(environment)

    return f"signalo-{environment}-secret-sync"


def validate_identity(environment, account_id, identity):

    validate_environment(environment)

    if not isinstance(account_id, str):
        raise ValueError("Compte AWS invalide")

    if not re.fullmatch(r"[0-9]{12}", account_id):
        raise ValueError("Compte AWS invalide")

    if not isinstance(identity, dict):
        raise ValueError("Identite AWS invalide")

    if identity.get("Account") != account_id:
        raise ValueError("Compte AWS non autorise")

    role = expected_role_name(environment)

    prefix = (
        f"arn:aws:sts::{account_id}:"
        f"assumed-role/{role}/"
    )

    arn = identity.get("Arn")

    if not isinstance(arn, str):
        raise ValueError("Identite AWS invalide")

    if not arn.startswith(prefix):
        raise ValueError("Role administratif non autorise")

    session = arn[len(prefix):]

    if not re.fullmatch(r"[A-Za-z0-9_+=,.@-]{2,64}", session):
        raise ValueError("Session AWS invalide")

    return True


def validate_region(region):

    if region != AWS_REGION:
        raise ValueError("Region AWS non autorisee")


def validate_cluster(cluster_name):

    if cluster_name != EKS_CLUSTER_NAME:
        raise ValueError("Cluster Kubernetes non autorise")
