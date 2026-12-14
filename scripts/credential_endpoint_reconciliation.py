"""Reconciliation controlee des endpoints PostgreSQL."""

import hashlib
import json

from credential_generation import validate_password
from credential_initialization import current_version
from secret_sync_config import validate_hostname
from secret_sync_payload import validate_payload


COMPONENTS = (
    "postgres-application",
    "postgres-migration",
)

FIELDS = {
    "username",
    "password",
    "host",
    "port",
    "dbname",
}

STAGE = "SIGNALO_ENDPOINT_RECONCILIATION"


def require(condition, message):

    if not condition:

        raise ValueError(message)


def validate_endpoint(host):

    host = validate_hostname(host)

    require(
        host.startswith("signalo-prod-postgres.")
        and host.endswith(".eu-west-3.rds.amazonaws.com"),
        "Endpoint PostgreSQL production non autorise",
    )

    return host


def prepare_payload(component, payload, endpoint):

    require(
        component in COMPONENTS,
        "Composant non autorise",
    )

    require(
        isinstance(payload, dict)
        and set(payload) == FIELDS,
        "Champs PostgreSQL non conformes",
    )

    source = validate_payload(
        component,
        json.dumps(payload),
    )

    validate_endpoint(source["host"])

    validate_password(source["password"])

    destination = dict(source)

    destination["host"] = validate_endpoint(endpoint)

    require(
        all(
            source[key] == destination[key]
            for key in FIELDS - {"host"}
        ),
        "Modification des identifiants interdite",
    )

    return source, destination


def staged_version(metadata):

    versions = [
        version
        for version, stages
        in metadata.get("VersionIdsToStages", {}).items()
        if STAGE in stages
    ]

    require(
        len(versions) <= 1,
        "Versions temporaires multiples",
    )

    return versions[0] if versions else None


def reconciliation_token(arn, version, endpoint):

    return hashlib.sha256(
        (
            arn + "\\n"
            + version + "\\n"
            + endpoint
        ).encode("utf-8")
    ).hexdigest()


def prepare_reconciliation(secrets, database, endpoint):

    endpoint = validate_endpoint(endpoint)

    prepared = []

    for component in COMPONENTS:

        metadata = secrets.metadata(component)

        version = current_version(metadata)

        require(
            version is not None,
            "Secret PostgreSQL absent",
        )

        payload = secrets.read(component)

        source, destination = prepare_payload(
            component,
            payload,
            endpoint,
        )

        require(
            database.inspect(source["username"]) is True,
            "Compte PostgreSQL absent",
        )

        require(
            database.authenticate(
                source["username"],
                source["password"],
            ) is True,
            "Authentification PostgreSQL non confirmee",
        )

        confirmed = secrets.metadata(component)

        require(
            confirmed["ARN"] == metadata["ARN"]
            and current_version(confirmed) == version,
            "Version PostgreSQL modifiee",
        )

        staged = staged_version(confirmed)

        expected_stage = (
            version
            if source == destination
            else reconciliation_token(
                metadata["ARN"],
                version,
                endpoint,
            )
        )

        require(
            staged is None or staged == expected_stage,
            "Version temporaire inattendue",
        )

        prepared.append({
            "component": component,
            "arn": metadata["ARN"],
            "version": version,
            "staged": staged,
            "source": source,
            "destination": destination,
        })

    return prepared


def publish_endpoint(secrets, item):

    component = item["component"]

    source, destination = prepare_payload(
        component,
        item["source"],
        item["destination"]["host"],
    )

    require(
        destination == item["destination"],
        "Destination PostgreSQL incoherente",
    )

    metadata = secrets.metadata(component)

    require(
        metadata["ARN"] == item["arn"]
        and current_version(metadata) == item["version"],
        "Version source modifiee",
    )

    require(
        secrets.read(component) == source,
        "Contenu source modifie",
    )

    staged = staged_version(metadata)

    require(
        staged == item["staged"],
        "Version temporaire modifiee",
    )

    if source == destination:

        if staged is not None:

            require(
                staged == item["version"],
                "Version temporaire non autorisee",
            )

            secrets.client.update_secret_version_stage(
                SecretId=item["arn"],
                VersionStage=STAGE,
                RemoveFromVersionId=staged,
            )

            confirmed = secrets.metadata(component)

            require(
                confirmed["ARN"] == item["arn"]
                and current_version(confirmed)
                == item["version"]
                and staged_version(confirmed) is None,
                "Nettoyage de la version non confirme",
            )

            return "nettoyer"

        return "conserver"

    token = reconciliation_token(
        item["arn"],
        item["version"],
        destination["host"],
    )

    if staged is None:

        response = secrets.client.put_secret_value(
            SecretId=item["arn"],
            ClientRequestToken=token,
            SecretString=json.dumps(
                destination,
                separators=(",", ":"),
                sort_keys=True,
            ),
            VersionStages=[STAGE],
        )

        require(
            response.get("ARN") == item["arn"]
            and response.get("VersionId") == token,
            "Version preparee non confirmee",
        )

    response = secrets.client.get_secret_value(
        SecretId=item["arn"],
        VersionId=token,
        VersionStage=STAGE,
    )

    require(
        response.get("ARN") == item["arn"]
        and response.get("VersionId") == token
        and STAGE in response.get("VersionStages", []),
        "Version preparee incoherente",
    )

    require(
        validate_payload(
            component,
            response.get("SecretString"),
        ) == destination,
        "Integrite de la version preparee non confirmee",
    )

    metadata = secrets.metadata(component)

    require(
        metadata["ARN"] == item["arn"]
        and current_version(metadata) == item["version"],
        "Version source modifiee avant promotion",
    )

    secrets.client.update_secret_version_stage(
        SecretId=item["arn"],
        VersionStage="AWSCURRENT",
        MoveToVersionId=token,
        RemoveFromVersionId=item["version"],
    )

    metadata = secrets.metadata(component)

    require(
        current_version(metadata) == token,
        "Promotion de la version non confirmee",
    )

    require(
        secrets.read(component) == destination,
        "Integrite du secret courant non confirmee",
    )

    secrets.client.update_secret_version_stage(
        SecretId=item["arn"],
        VersionStage=STAGE,
        RemoveFromVersionId=token,
    )

    confirmed = secrets.metadata(component)

    require(
        confirmed["ARN"] == item["arn"]
        and current_version(confirmed) == token
        and staged_version(confirmed) is None,
        "Nettoyage final non confirme",
    )

    return "reconcilier"


def reconcile_endpoints(
    secrets,
    database,
    endpoint,
    apply=False,
):

    require(
        type(apply) is bool,
        "Mode d'execution invalide",
    )

    with database.lock():

        prepared = prepare_reconciliation(
            secrets,
            database,
            endpoint,
        )

        results = {}

        for item in prepared:

            component = item["component"]

            if not apply:

                results[component] = (
                    (
                        "nettoyer"
                        if item["staged"] is not None
                        else "conserver"
                    )
                    if item["source"] == item["destination"]
                    else "reconcilier"
                )

                continue

            results[component] = publish_endpoint(
                secrets,
                item,
            )

        return results
