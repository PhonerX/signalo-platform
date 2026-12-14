#!/usr/bin/env python3
"""Initialisation administrative des identifiants de production."""

import argparse
import json
import logging
import os
import re
import sys
import ssl

from pathlib import Path

import boto3
import psycopg
import redis

from botocore.exceptions import ClientError

from credential_coordinator import initialize_credentials
from credential_secrets import ProductionSecrets

from credential_postgres import (
    initialization_lock,
    inspect_role,
    create_role,
    verify_authentication,
)

from secret_sync_config import validate_hostname


REGION = "eu-west-3"

RDS_IDENTIFIER = "signalo-prod-postgres"

REDIS_IDENTIFIER = "signalo-prod-redis"


def resolve_resources(session, account_id):

    identity = session.client("sts").get_caller_identity()

    if identity["Account"] != account_id:

        raise ValueError("Compte AWS non autorise")

    instances = session.client("rds").describe_db_instances(
        DBInstanceIdentifier=RDS_IDENTIFIER
    )["DBInstances"]

    if len(instances) != 1:

        raise ValueError("Instance PostgreSQL non identifiee")

    instance = instances[0]

    expected_arn = (
        f"arn:aws:rds:{REGION}:{account_id}:"
        f"db:{RDS_IDENTIFIER}"
    )

    if (
        instance["DBInstanceIdentifier"] != RDS_IDENTIFIER
        or instance["DBInstanceArn"] != expected_arn
        or instance["DBInstanceStatus"] != "available"
        or instance["Engine"] != "postgres"
        or instance["PubliclyAccessible"] is not False
        or instance["StorageEncrypted"] is not True
        or instance["MultiAZ"] is not True
        or instance["MasterUsername"] != "signalo_admin"
    ):

        raise ValueError("Configuration PostgreSQL non conforme")

    postgres_host = validate_hostname(
        instance["Endpoint"]["Address"]
    )

    if not postgres_host.startswith(
        RDS_IDENTIFIER + "."
    ):

        raise ValueError("Endpoint PostgreSQL non autorise")

    if instance["Endpoint"]["Port"] != 5432:

        raise ValueError("Port PostgreSQL non autorise")

    master_secret = instance["MasterUserSecret"]

    if master_secret["SecretStatus"] != "active":

        raise ValueError("Secret administrateur indisponible")

    master_arn = master_secret["SecretArn"]

    if not master_arn.startswith(
        f"arn:aws:secretsmanager:{REGION}:"
        f"{account_id}:secret:rds!"
    ):

        raise ValueError("Secret administrateur non autorise")

    groups = session.client(
        "elasticache"
    ).describe_replication_groups(
        ReplicationGroupId=REDIS_IDENTIFIER
    )["ReplicationGroups"]

    if len(groups) != 1:

        raise ValueError("Groupe Redis non identifie")

    group = groups[0]

    expected_redis_arn = (
        f"arn:aws:elasticache:{REGION}:{account_id}:"
        f"replicationgroup:{REDIS_IDENTIFIER}"
    )

    if (
        group["ReplicationGroupId"] != REDIS_IDENTIFIER
        or group["ARN"] != expected_redis_arn
        or group["Status"] != "available"
        or group["TransitEncryptionEnabled"] is not True
        or group["AtRestEncryptionEnabled"] is not True
        or group["AuthTokenEnabled"] is not True
        or group["AutomaticFailover"] != "enabled"
        or group["MultiAZ"] != "enabled"
        or group["ClusterEnabled"] is not False
        or len(group["MemberClusters"]) != 2
        or len(group["NodeGroups"]) != 1
    ):

        raise ValueError("Configuration Redis non conforme")

    endpoint = group["NodeGroups"][0]["PrimaryEndpoint"]

    redis_host = validate_hostname(endpoint["Address"])

    if not redis_host.startswith(
        "master." + REDIS_IDENTIFIER + "."
    ):

        raise ValueError("Endpoint Redis non autorise")

    if endpoint["Port"] != 6379:

        raise ValueError("Port Redis non autorise")

    return postgres_host, redis_host, master_arn


class ProductionDatabase:

    def __init__(
        self,
        connection,
        postgres_host,
        redis_host,
        ca_bundle,
    ):

        self.connection = connection
        self.postgres_host = postgres_host
        self.redis_host = redis_host
        self.ca_bundle = ca_bundle

    def lock(self):

        return initialization_lock(self.connection)

    def inspect(self, role):

        return inspect_role(self.connection, role)

    def create(self, role, password):

        return create_role(
            self.connection,
            role,
            password,
        )

    def connect(self, role, password):

        return psycopg.connect(
            host=self.postgres_host,
            port=5432,
            dbname="signalo",
            user=role,
            password=password,
            connect_timeout=10,
            sslmode="verify-full",
            sslrootcert=self.ca_bundle,
            gssencmode="disable",
        )

    def authenticate(self, role, password):

        return verify_authentication(
            self.connect,
            role,
            password,
        )

    def verify_redis(self, token):

        client = redis.Redis(
            host=self.redis_host,
            port=6379,
            password=token,
            ssl=True,
            ssl_cert_reqs=ssl.CERT_REQUIRED,
            ssl_check_hostname=True,
            socket_connect_timeout=10,
            socket_timeout=10,
        )

        try:

            if client.ping() is not True:

                raise RuntimeError(
                    "Authentification Redis non confirmee"
                )

        finally:

            client.close()

        return True


def main():

    parser = argparse.ArgumentParser(
        description=(
            "Initialisation des identifiants "
            "Signalo production"
        )
    )

    parser.add_argument(
        "--account-id",
        required=True,
    )

    parser.add_argument(
        "--rds-ca-bundle",
        required=True,
    )

    parser.add_argument(
        "--apply",
        action="store_true",
        help="Autoriser les modifications persistantes",
    )

    args = parser.parse_args()

    stage = "Initialisation"

    try:

        os.umask(0o077)

        logging.disable(logging.CRITICAL)

        if not re.fullmatch(
            r"[0-9]{12}", args.account_id
        ):

            raise ValueError("Compte AWS invalide")

        ca_bundle = Path(
            args.rds_ca_bundle
        ).resolve(strict=True)

        if not ca_bundle.is_file():

            raise ValueError("Certificat CA invalide")

        ssl.create_default_context(
            cafile=str(ca_bundle)
        )

        print("PASS: Certificat CA charge")

        stage = "Verification des ressources AWS"

        session = boto3.Session(
            region_name=REGION
        )

        postgres_host, redis_host, master_arn = (
            resolve_resources(
                session,
                args.account_id,
            )
        )

        print("PASS: Ressources production identifiees")

        stage = "Lecture du secret administrateur"

        client = session.client(
            "secretsmanager"
        )

        response = client.get_secret_value(
            SecretId=master_arn,
            VersionStage="AWSCURRENT",
        )

        if response["ARN"] != master_arn:

            raise ValueError("Secret administrateur incoherent")

        if "AWSCURRENT" not in response["VersionStages"]:

            raise ValueError("Version administrateur invalide")

        master = json.loads(
            response["SecretString"]
        )

        if master["username"] != "signalo_admin":

            raise ValueError("Compte administrateur non autorise")

        if (
            not isinstance(master["password"], str)
            or not master["password"]
        ):

            raise ValueError("Identifiant administrateur invalide")

        stage = "Connexion PostgreSQL securisee"

        with psycopg.connect(
            host=postgres_host,
            port=5432,
            dbname="signalo",
            user=master["username"],
            password=master["password"],
            autocommit=True,
            connect_timeout=10,
            sslmode="verify-full",
            sslrootcert=str(ca_bundle),
            gssencmode="disable",
        ) as connection:

            context = connection.execute(
                """
                SELECT current_user, current_database()
                """
            ).fetchone()

            if context != (
                "signalo_admin", "signalo"
            ):

                raise ValueError(
                    "Contexte administratif non conforme"
                )

            tls = connection.execute(
                """
                SELECT ssl
                FROM pg_stat_ssl
                WHERE pid = pg_backend_pid()
                """
            ).fetchone()

            if tls != (True,):

                raise ValueError(
                    "Connexion PostgreSQL non chiffree"
                )

            print("PASS: Connexion PostgreSQL TLS validee")

            database = ProductionDatabase(
                connection,
                postgres_host,
                redis_host,
                str(ca_bundle),
            )

            secrets = ProductionSecrets(
                client,
                args.account_id,
            )

            stage = "Initialisation des identifiants"

            results = initialize_credentials(
                secrets,
                database,
                postgres_host,
                apply=args.apply,
            )

        print("=== Resultat ===")

        print("Environnement: prod")

        print(
            "Mode:",
            "application" if args.apply
            else "simulation",
        )

        for component, action in results.items():

            print(f"PASS: {component}: {action}")

        if args.apply:

            print("SUCCESS: Identifiants production initialises")

        else:

            print("SUCCESS: Simulation production validee")

            print("INFO: Aucun identifiant modifie")

        return 0

    except ClientError as error:

        print("FAIL: Etape:", stage)

        print(
            "Code AWS:",
            error.response["Error"]["Code"],
        )

        return 1

    except Exception as error:

        print("FAIL: Etape:", stage)

        print("Type erreur:", type(error).__name__)

        return 1


if __name__ == "__main__":

    sys.exit(main())
