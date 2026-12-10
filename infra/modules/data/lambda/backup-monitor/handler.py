import json
import os
from datetime import datetime, timezone

import boto3


THRESHOLD_MINUTES = 30


def evaluate_backup(latest_restorable_time, now):
    """Evalue la fraicheur du dernier point de restauration."""

    if latest_restorable_time is None:
        return None, 1

    age_minutes = (
        now - latest_restorable_time
    ).total_seconds() / 60

    if age_minutes < 0:
        return None, 1

    unhealthy = int(age_minutes > THRESHOLD_MINUTES)

    return age_minutes, unhealthy


def lambda_handler(event, context):
    db_identifier = os.environ["DB_IDENTIFIER"]
    environment = os.environ["SIGNALO_ENV"]

    rds = boto3.client("rds")
    cloudwatch = boto3.client("cloudwatch")

    dimensions = [
        {
            "Name": "Environment",
            "Value": environment,
        },
        {
            "Name": "DBInstanceIdentifier",
            "Value": db_identifier,
        },
    ]

    age_minutes = None
    unhealthy = 1

    try:
        response = rds.describe_db_instances(
            DBInstanceIdentifier=db_identifier
        )

        instance = response["DBInstances"][0]

        age_minutes, unhealthy = evaluate_backup(
            instance.get("LatestRestorableTime"),
            datetime.now(timezone.utc),
        )

    except Exception as exc:
        print(json.dumps({
            "status": "error",
            "error_type": type(exc).__name__,
        }))

    metrics = [
        {
            "MetricName": "BackupUnhealthy",
            "Dimensions": dimensions,
            "Value": unhealthy,
            "Unit": "Count",
        }
    ]

    if age_minutes is not None:
        metrics.append({
            "MetricName": "BackupAgeMinutes",
            "Dimensions": dimensions,
            "Value": age_minutes,
            "Unit": "None",
        })

    cloudwatch.put_metric_data(
        Namespace="Signalo/Backups",
        MetricData=metrics,
    )

    result = {
        "environment": environment,
        "backup_age_minutes": age_minutes,
        "unhealthy": unhealthy,
    }

    print(json.dumps(result))

    return result
