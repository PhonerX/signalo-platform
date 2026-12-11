#!/usr/bin/env python3
"""Controle administratif avant synchronisation — D-11."""

import argparse
import sys

from secret_sync_aws import (
    create_session,
    check_source_metadata,
)

from secret_sync_config import SECRET_MAPPING


def main():
    parser = argparse.ArgumentParser(
        description="Verification des sources de synchronisation Signalo"
    )

    parser.add_argument(
        "--environment",
        choices=("test", "prod"),
        required=True,
    )

    parser.add_argument(
        "--account-id",
        required=True,
    )

    args = parser.parse_args()

    try:
        session = create_session()

        results = check_source_metadata(
            session,
            args.environment,
            args.account_id,
        )

        if set(results) != set(SECRET_MAPPING):
            raise RuntimeError("Sources incompletes")

        if not all(results.values()):
            raise RuntimeError("Verification incomplete")

    except Exception:
        print(
            "FAIL: Verification administrative impossible",
            file=sys.stderr,
        )
        return 1

    print(f"PASS: Environment {args.environment}")
    print("PASS: Authorized administrative identity")

    for component in SECRET_MAPPING:
        print(f"PASS: {component}")

    print("PASS: All four source metadata checks")
    print("No credential values retrieved")

    return 0


if __name__ == "__main__":
    sys.exit(main())
