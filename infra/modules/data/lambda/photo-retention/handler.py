from datetime import timedelta


RETENTION_DAYS = 1095
ALLOWED_PREFIXES = ("photos/", "thumbnails/")


def is_allowed_key(key):
    """Verifie le perimetre des objets concernes."""

    return key.startswith(ALLOWED_PREFIXES)


def is_expired(last_modified, now):
    """Verifie l'age absolu d'une version."""

    cutoff = now - timedelta(days=RETENTION_DAYS)

    return last_modified <= cutoff


def select_expired_versions(versions, now):
    """Selectionne les versions eligibles a la purge."""

    expired = [
        version
        for version in versions
        if is_allowed_key(version["Key"])
        and is_version_expired(version, now)
    ]

    return sorted(
        expired,
        key=lambda version: (
            version["IsLatest"],
            version["LastModified"],
        ),
    )


def scan_versions(s3, bucket, now):
    """Analyse toutes les versions des prefixes autorises."""

    result = {
        "scanned_versions": 0,
        "expired_versions": 0,
        "expired_current_versions": 0,
        "expired_noncurrent_versions": 0,
        "preserved_versions": 0,
        "delete_markers": 0,
    }

    paginator = s3.get_paginator("list_object_versions")

    for prefix in ALLOWED_PREFIXES:
        pages = paginator.paginate(
            Bucket=bucket,
            Prefix=prefix,
        )

        for page in pages:
            for version in page.get("Versions", []):
                if not version["Key"].startswith(prefix):
                    continue

                result["scanned_versions"] += 1

                if is_version_expired(version, now):
                    result["expired_versions"] += 1

                    if version["IsLatest"]:
                        result["expired_current_versions"] += 1
                    else:
                        result["expired_noncurrent_versions"] += 1
                else:
                    result["preserved_versions"] += 1

            for marker in page.get("DeleteMarkers", []):
                if marker["Key"].startswith(prefix):
                    result["delete_markers"] += 1

    return result


def lambda_handler(event, context):
    """Execute le controle quotidien de retention S3."""

    import json
    import os
    from datetime import datetime, timezone

    import boto3

    bucket = os.environ["PHOTOS_BUCKET"]
    environment = os.environ["SIGNALO_ENV"]

    s3 = boto3.client("s3")
    cloudwatch = boto3.client("cloudwatch")

    try:
        dry_run = get_retention_dry_run()

        now = datetime.now(timezone.utc)
        deleted_versions = 0

        if not dry_run:
            histories = load_histories(s3, bucket)

            for key in histories:
                result = execute_key_purge(
                    s3, bucket, key, now,
                    dry_run=False,
                )

                deleted_versions += result["deleted_versions"]

        report = build_retention_report(
            s3, bucket, now
        )

        report["deleted_versions"] = deleted_versions

        overdue = (
            report["eligible_versions"]
            + report["blocked_current_versions"]
        )

        unhealthy = int(
            overdue > 0
            or report["invalid_histories"] > 0
        )

        dimensions = [
            {
                "Name": "Environment",
                "Value": environment,
            }
        ]

        metrics = [
            {
                "MetricName": name,
                "Dimensions": dimensions,
                "Value": value,
                "Unit": "Count",
            }
            for name, value in [
                ("OverdueVersions", overdue),
                ("RetentionUnhealthy", unhealthy),
                ("ScanCompleted", 1),
            ]
        ]

        cloudwatch.put_metric_data(
            Namespace="Signalo/Retention",
            MetricData=metrics,
        )

        report.update({
            "environment": environment,
            "dry_run": dry_run,
            "overdue_versions": overdue,
            "unhealthy": unhealthy,
            "status": "success",
        })

        print(json.dumps(report))

        return report

    except Exception as exc:
        print(json.dumps({
            "environment": environment,
            "status": "error",
            "error_type": type(exc).__name__,
        }))

        raise RuntimeError(
            "Echec du controle de retention S3"
        ) from None


def plan_key_purge(key, versions, markers, now):
    """Prepare une purge prudente pour une seule cle S3."""

    if not is_allowed_key(key):
        raise ValueError("Prefixe non autorise")

    entries = versions + markers

    if any(entry["Key"] != key for entry in entries):
        raise ValueError("Versions de plusieurs objets")

    version_ids = [
        entry.get("VersionId") for entry in entries
    ]

    if any(
        not isinstance(version_id, str)
        or not version_id
        for version_id in version_ids
    ):
        raise ValueError("Identifiant de version invalide")

    if len(set(version_ids)) != len(version_ids):
        raise ValueError("Identifiants de versions dupliques")

    if entries:
        latest_count = sum(
            entry["IsLatest"] for entry in entries
        )

        if latest_count != 1:
            raise ValueError("Historique de versions incoherent")

    expired = select_expired_versions(versions, now)

    preserved = [
        version
        for version in versions
        if not is_version_expired(version, now)
    ]

    candidates = []
    blocked = 0

    for version in expired:
        if version["IsLatest"] and preserved:
            blocked += 1
            continue

        candidates.append(version["VersionId"])

    return {
        "version_ids": candidates,
        "blocked_current_versions": blocked,
        "preserved_versions": len(preserved),
        "preserved_markers": len(markers),
    }


def load_histories(s3, bucket):
    """Charge les historiques complets des objets autorises."""

    histories = {}
    paginator = s3.get_paginator("list_object_versions")

    for prefix in ALLOWED_PREFIXES:
        for page in paginator.paginate(
            Bucket=bucket,
            Prefix=prefix,
        ):
            for field in ("Versions", "DeleteMarkers"):
                for entry in page.get(field, []):
                    key = entry["Key"]

                    if not key.startswith(prefix):
                        continue

                    history = histories.setdefault(
                        key,
                        {
                            "Versions": [],
                            "DeleteMarkers": [],
                        },
                    )

                    history[field].append(entry)

    return histories


def build_retention_report(s3, bucket, now):
    """Analyse les historiques complets sans supprimer les objets."""

    histories = load_histories(s3, bucket)

    report = {
        "scanned_keys": len(histories),
        "scanned_versions": 0,
        "eligible_versions": 0,
        "blocked_current_versions": 0,
        "preserved_versions": 0,
        "preserved_markers": 0,
        "invalid_histories": 0,
        "deleted_versions": 0,
    }

    for key, history in histories.items():
        versions = history["Versions"]
        markers = history["DeleteMarkers"]

        report["scanned_versions"] += len(versions)

        try:
            versions = enrich_versions(
                s3, bucket, versions
            )

            plan = plan_key_purge(
                key, versions, markers, now
            )

        except ValueError:
            report["invalid_histories"] += 1
            continue

        report["eligible_versions"] += len(
            plan["version_ids"]
        )

        for field in (
            "blocked_current_versions",
            "preserved_versions",
            "preserved_markers",
        ):
            report[field] += plan[field]

    return report


def read_key_history(s3, bucket, key):
    """Relit l'historique complet d'un objet autorise."""

    if not is_allowed_key(key):
        raise ValueError("Prefixe non autorise")

    versions = []
    markers = []

    paginator = s3.get_paginator("list_object_versions")

    for page in paginator.paginate(
        Bucket=bucket,
        Prefix=key,
    ):
        versions.extend(
            entry for entry in page.get("Versions", [])
            if entry["Key"] == key
        )

        markers.extend(
            entry for entry in page.get("DeleteMarkers", [])
            if entry["Key"] == key
        )

    return versions, markers


def execute_key_purge(s3, bucket, key, now, dry_run=True):
    """Applique une purge controlee pour un seul objet."""

    versions, markers = read_key_history(
        s3, bucket, key
    )

    versions = enrich_versions(
        s3, bucket, versions
    )

    plan = plan_key_purge(
        key, versions, markers, now
    )

    result = {
        "eligible_versions": len(plan["version_ids"]),
        "deleted_versions": 0,
        "blocked_current_versions": (
            plan["blocked_current_versions"]
        ),
    }

    if dry_run:
        return result

    initial_ids = set(plan["version_ids"])

    for _ in range(len(initial_ids)):
        versions, markers = read_key_history(
            s3, bucket, key
        )

        versions = enrich_versions(
            s3, bucket, versions
        )

        candidate = next_expired_candidate(
            key, versions, markers, now
        )

        if candidate is None:
            break

        if candidate not in initial_ids:
            break

        s3.delete_object(
            Bucket=bucket,
            Key=key,
            VersionId=candidate,
        )

        remaining, _ = read_key_history(
            s3, bucket, key
        )

        if any(
            version["VersionId"] == candidate
            for version in remaining
        ):
            raise RuntimeError(
                "Suppression de version non confirmee"
            )

        initial_ids.remove(candidate)
        result["deleted_versions"] += 1

    return result



def get_retention_dry_run():
    """Lit le mode de retention avec un defaut securise."""
    import os

    value = os.environ.get(
        "RETENTION_DRY_RUN", "true"
    ).strip().lower()

    if value not in ("true", "false"):
        raise ValueError("Mode de retention invalide")

    return value == "true"


def effective_creation_date(last_modified, original_created_at=None):
    """Conserve la date initiale lors d'une restauration."""
    from datetime import datetime

    if last_modified.tzinfo is None:
        raise ValueError("Date S3 sans fuseau horaire")

    if original_created_at is None:
        return last_modified

    original = datetime.fromisoformat(
        original_created_at.replace("Z", "+00:00")
    )

    if original.tzinfo is None:
        raise ValueError("Date initiale sans fuseau horaire")

    if original > last_modified:
        raise ValueError("Date initiale incoherente")

    return original


def is_version_expired(version, now):
    """Verifie la retention a partir de la date initiale."""

    created_at = effective_creation_date(
        version["LastModified"],
        version.get("OriginalCreatedAt"),
    )

    return is_expired(created_at, now)


def read_original_creation_date(s3, bucket, version):
    """Recupere la date initiale associee a une version."""

    key = version["Key"]
    version_id = version["VersionId"]

    if not is_allowed_key(key):
        raise ValueError("Prefixe non autorise")

    if not isinstance(version_id, str) or not version_id:
        raise ValueError("Identifiant de version invalide")

    response = s3.get_object_tagging(
        Bucket=bucket,
        Key=key,
        VersionId=version_id,
    )

    tags = {
        tag["Key"]: tag["Value"]
        for tag in response["TagSet"]
    }

    original = tags.get("original-created-at")

    effective_creation_date(
        version["LastModified"], original
    )

    return original


def enrich_versions(s3, bucket, versions):
    """Associe les dates initiales aux versions S3."""

    enriched = []

    for version in versions:
        item = dict(version)

        item["OriginalCreatedAt"] = (
            read_original_creation_date(
                s3, bucket, version
            )
        )

        enriched.append(item)

    return enriched


def next_expired_candidate(key, versions, markers, now):
    """Selectionne une version eligible sans restaurer une ancienne version."""

    plan = plan_key_purge(key, versions, markers, now)

    eligible = set(plan["version_ids"])

    for version in select_expired_versions(versions, now):
        if version["VersionId"] not in eligible:
            continue

        if version["VersionId"] == "null":
            raise ValueError("Version non immuable")

        if version["IsLatest"] and len(versions) > 1:
            continue

        return version["VersionId"]

    return None
