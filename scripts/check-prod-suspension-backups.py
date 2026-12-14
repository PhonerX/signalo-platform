#!/usr/bin/env python3
"""Verification administrative des sauvegardes avant suspension."""

import argparse
from datetime import datetime, timezone
import re
import sys

import boto3

from botocore.exceptions import ClientError
from credential_initialization import current_version
from secret_sync_aws import validate_secret_metadata
from secret_sync_config import source_name


REGION = "eu-west-3"

RDS_ID = "signalo-prod-postgres"

REDIS_ID = "signalo-prod-redis"

COMPONENTS = (
    "postgres-application",
    "postgres-migration",
    "redis",
    "agent-password",
)


def require(condition, message):

    if not condition:

        raise ValueError(message)


def single(items):

    require(
        isinstance(items, list) and len(items) == 1,
        "Ressource non identifiee de maniere unique",
    )

    return items[0]


def validate_names(rds_name, redis_name):

    require(
        re.fullmatch(
            r"signalo-prod-postgres-backup-[0-9]{8}-[0-9]{6}",
            rds_name,
        ) is not None,
        "Identifiant de sauvegarde PostgreSQL invalide",
    )

    require(
        re.fullmatch(
            r"signalo-prod-redis-backup-[0-9]{8}-[0-9]{6}",
            redis_name,
        ) is not None,
        "Identifiant de sauvegarde Redis invalide",
    )


def validate_rds(instance, snapshot, account, name):

    prefix = f"arn:aws:rds:{REGION}:{account}:"

    require(
        instance.get("DBInstanceArn")
        == prefix + "db:" + RDS_ID,
        "Instance PostgreSQL non autorisee",
    )

    require(
        instance.get("DBInstanceStatus") == "available",
        "Instance PostgreSQL indisponible",
    )

    require(
        instance.get("StorageEncrypted") is True
        and instance.get("PubliclyAccessible") is False,
        "Protection PostgreSQL non conforme",
    )

    require(
        snapshot.get("DBSnapshotArn")
        == prefix + "snapshot:" + name,
        "ARN du snapshot PostgreSQL incoherent",
    )

    require(
        snapshot.get("DBSnapshotIdentifier") == name,
        "Identifiant du snapshot PostgreSQL incoherent",
    )

    require(
        snapshot.get("DBInstanceIdentifier") == RDS_ID,
        "Origine PostgreSQL non autorisee",
    )

    require(
        bool(instance.get("DbiResourceId"))
        and snapshot.get("DbiResourceId")
        == instance["DbiResourceId"],
        "Instance source PostgreSQL incoherente",
    )

    require(
        snapshot.get("Status") == "available"
        and snapshot.get("PercentProgress") == 100,
        "Sauvegarde PostgreSQL incomplete",
    )

    require(
        snapshot.get("SnapshotType") == "manual",
        "Sauvegarde manuelle PostgreSQL obligatoire",
    )

    require(
        snapshot.get("Encrypted") is True,
        "Sauvegarde PostgreSQL non chiffree",
    )

    require(
        snapshot.get("Engine") == "postgres",
        "Moteur PostgreSQL incoherent",
    )

    require(
        bool(snapshot.get("KmsKeyId"))
        and snapshot.get("KmsKeyId")
        == instance.get("KmsKeyId"),
        "Cle de chiffrement PostgreSQL incoherente",
    )

    return True


def validate_redis(group, snapshot, account, name):

    prefix = (
        f"arn:aws:elasticache:{REGION}:{account}:"
    )

    require(
        group.get("ARN")
        == prefix + "replicationgroup:" + REDIS_ID,
        "Groupe Redis non autorise",
    )

    require(
        group.get("Status") == "available",
        "Groupe Redis indisponible",
    )

    require(
        group.get("AtRestEncryptionEnabled") is True
        and group.get("TransitEncryptionEnabled") is True,
        "Protection Redis non conforme",
    )

    require(
        snapshot.get("ARN")
        == prefix + "snapshot:" + name,
        "ARN du snapshot Redis incoherent",
    )

    require(
        snapshot.get("SnapshotName") == name,
        "Identifiant du snapshot Redis incoherent",
    )

    require(
        snapshot.get("ReplicationGroupId") == REDIS_ID,
        "Origine Redis non autorisee",
    )

    require(
        snapshot.get("SnapshotStatus") == "available",
        "Sauvegarde Redis incomplete",
    )

    require(
        snapshot.get("SnapshotSource") == "manual",
        "Sauvegarde manuelle Redis obligatoire",
    )

    require(
        snapshot.get("Engine") == "redis",
        "Moteur Redis incoherent",
    )

    if group.get("KmsKeyId"):

        require(
            snapshot.get("KmsKeyId")
            == group["KmsKeyId"],
            "Cle KMS Redis incoherente",
        )

    return True


def utc_timestamp(value):

    if isinstance(value, str):

        value = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

    require(
        isinstance(value, datetime)
        and value.tzinfo is not None
        and value.utcoffset() is not None,
        "Horodatage avec fuseau obligatoire",
    )

    return value.astimezone(timezone.utc)


def validate_freshness(
    rds_snapshot,
    redis_snapshot,
    quiesced_at,
    now,
):

    start = utc_timestamp(quiesced_at)
    end = utc_timestamp(now)

    require(
        start <= end,
        "Date de mise en maintenance future",
    )

    require(
        not rds_snapshot.get("SourceDBSnapshotIdentifier"),
        "Copie de snapshot PostgreSQL interdite",
    )

    timestamps = [
        utc_timestamp(
            rds_snapshot.get("SnapshotCreateTime")
        )
    ]

    nodes = redis_snapshot.get("NodeSnapshots")

    require(
        isinstance(nodes, list) and bool(nodes),
        "Horodatages des snapshots Redis absents",
    )

    for node in nodes:

        timestamps.append(
            utc_timestamp(
                node.get("SnapshotCreateTime")
            )
        )

    require(
        all(start <= value <= end for value in timestamps),
        "Sauvegarde hors fenetre de suspension",
    )

    return True


def verify_backups(
    session,
    account,
    rds_name,
    redis_name,
    quiesced_at,
):

    start = utc_timestamp(quiesced_at)

    require(
        start <= datetime.now(timezone.utc),
        "Date de mise en maintenance future",
    )

    require(
        re.fullmatch(r"[0-9]{12}", account) is not None,
        "Compte AWS invalide",
    )

    require(
        session.region_name == REGION,
        "Region AWS non autorisee",
    )

    validate_names(rds_name, redis_name)

    identity = session.client(
        "sts"
    ).get_caller_identity()

    require(
        identity.get("Account") == account,
        "Compte AWS non autorise",
    )

    rds = session.client("rds")

    instance = single(
        rds.describe_db_instances(
            DBInstanceIdentifier=RDS_ID
        )["DBInstances"]
    )

    rds_snapshot = single(
        rds.describe_db_snapshots(
            DBSnapshotIdentifier=rds_name,
            SnapshotType="manual",
        )["DBSnapshots"]
    )

    validate_rds(
        instance,
        rds_snapshot,
        account,
        rds_name,
    )

    cache = session.client("elasticache")

    group = single(
        cache.describe_replication_groups(
            ReplicationGroupId=REDIS_ID
        )["ReplicationGroups"]
    )

    redis_snapshot = single(
        cache.describe_snapshots(
            ReplicationGroupId=REDIS_ID,
            SnapshotName=redis_name,
            SnapshotSource="manual",
        )["Snapshots"]
    )

    validate_redis(
        group,
        redis_snapshot,
        account,
        redis_name,
    )

    validate_freshness(
        rds_snapshot,
        redis_snapshot,
        start,
        datetime.now(timezone.utc),
    )

    secrets = session.client("secretsmanager")

    versions = {}

    for component in COMPONENTS:

        metadata = secrets.describe_secret(
            SecretId=source_name("prod", component)
        )

        validate_secret_metadata(
            "prod",
            account,
            component,
            metadata,
        )

        version = current_version(metadata)

        require(
            version is not None,
            "Secret applicatif non initialise",
        )

        versions[component] = version

    return versions


def main():

    parser = argparse.ArgumentParser(
        description="Verification des sauvegardes production"
    )

    parser.add_argument("--account-id", required=True)
    parser.add_argument("--rds-snapshot", required=True)
    parser.add_argument("--redis-snapshot", required=True)
    parser.add_argument(
        "--quiesced-at",
        required=True,
        help="Horodatage UTC de l'arret des traitements",
    )

    args = parser.parse_args()

    try:

        session = boto3.Session(region_name=REGION)

        versions = verify_backups(
            session,
            args.account_id,
            args.rds_snapshot,
            args.redis_snapshot,
            args.quiesced_at,
        )

        print("PASS: Sauvegarde PostgreSQL conforme")
        print("PASS: Sauvegarde Redis disponible et origine conforme")

        for component in sorted(versions):

            print(
                f"PASS: Secret {component}: "
                f"version {versions[component]}"
            )

        print("PASS: Fraicheur des sauvegardes conforme")

        print("SUCCESS: Metadonnees des sauvegardes verifiees")

        print(
            "INFO: Les controles applicatifs "
            "restent obligatoires"
        )

        return 0

    except ClientError as error:

        print(
            "FAIL: Requete AWS:",
            error.response["Error"]["Code"],
        )

        return 1

    except ValueError as error:

        print("FAIL:", error)

        return 1

    except Exception as error:

        print("FAIL:", type(error).__name__)

        return 1


if __name__ == "__main__":

    sys.exit(main())
