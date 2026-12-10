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
