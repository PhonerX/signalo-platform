"""Verification du contexte AWS de synchronisation — D-11."""

import boto3

from secret_sync_config import (
    SECRET_MAPPING,
    source_name,
    validate_environment,
)

from secret_sync_identity import (
    AWS_REGION,
    validate_identity,
    validate_region,
)


def validate_aws_session(session, environment, account_id):

    validate_environment(environment)
    validate_region(session.region_name)

    sts = session.client("sts", region_name=AWS_REGION)

    try:
        identity = sts.get_caller_identity()
    except Exception:
        raise RuntimeError(
            "Verification de la session AWS impossible"
        ) from None

    validate_identity(environment, account_id, identity)

    return True


def expected_sources(environment):

    validate_environment(environment)

    return {
        component: source_name(environment, component)
        for component in SECRET_MAPPING
    }


def create_session():

    return boto3.Session(region_name=AWS_REGION)


def validate_secret_metadata(
    environment, account_id, component, metadata
):
    """Verification des metadonnees d'un secret applicatif."""

    import re

    validate_environment(environment)

    if not re.fullmatch(r"[0-9]{12}", account_id):
        raise ValueError("Compte AWS invalide")

    expected_name = source_name(environment, component)

    if not isinstance(metadata, dict):
        raise ValueError("Metadonnees invalides")

    if metadata.get("Name") != expected_name:
        raise ValueError("Nom du secret non autorise")

    expected_prefix = (
        f"arn:aws:secretsmanager:{AWS_REGION}:"
        f"{account_id}:secret:{expected_name}-"
    )

    arn = metadata.get("ARN")

    if not isinstance(arn, str):
        raise ValueError("ARN du secret invalide")

    if not arn.startswith(expected_prefix):
        raise ValueError("ARN du secret non autorise")

    suffix = arn[len(expected_prefix):]

    if not re.fullmatch(r"[A-Za-z0-9]{6}", suffix):
        raise ValueError("Suffixe ARN invalide")

    if metadata.get("DeletedDate"):
        raise ValueError("Secret en cours de suppression")

    return True


def check_source_metadata(session, environment, account_id):
    """Controle des quatre sources sans lecture des valeurs."""

    validate_aws_session(session, environment, account_id)

    client = session.client(
        "secretsmanager",
        region_name=AWS_REGION,
    )

    results = {}

    for component, name in expected_sources(environment).items():

        try:
            metadata = client.describe_secret(SecretId=name)
        except Exception:
            raise RuntimeError(
                "Verification des metadonnees impossible"
            ) from None

        validate_secret_metadata(
            environment,
            account_id,
            component,
            metadata,
        )

        results[component] = True

    return results


class AWSSource:
    """Interface administrative AWS limitee a un environnement."""

    def __init__(self, session, environment, account_id):

        validate_environment(environment)

        self.session = session
        self.environment = environment
        self.account_id = account_id

    def validate(self, environment):

        if environment != self.environment:
            raise ValueError("Environnement non autorise")

        results = check_source_metadata(
            self.session,
            self.environment,
            self.account_id,
        )

        if set(results) != set(SECRET_MAPPING):
            raise RuntimeError("Sources incompletes")

        if not all(results.values()):
            raise RuntimeError("Validation incomplete")

        return True
