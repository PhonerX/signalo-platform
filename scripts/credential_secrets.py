"""Initialisation des secrets applicatifs de production."""

import json
import re
import uuid

from credential_initialization import current_version
from credential_generation import validate_password

from secret_sync_aws import validate_secret_metadata
from secret_sync_config import source_name
from secret_sync_payload import validate_payload


ENVIRONMENT = "prod"

INITIALIZABLE_COMPONENTS = (
    "postgres-application",
    "postgres-migration",
    "agent-password",
)

READABLE_COMPONENTS = (
    *INITIALIZABLE_COMPONENTS,
    "redis",
)


class ProductionSecrets:

    def __init__(self, client, account_id):

        if not isinstance(account_id, str):
            raise ValueError("Compte AWS invalide")

        if not re.fullmatch(r"[0-9]{12}", account_id):
            raise ValueError("Compte AWS invalide")

        if client.meta.region_name != "eu-west-3":
            raise ValueError("Region AWS non autorisee")

        self.client = client
        self.account_id = account_id

    def metadata(self, component):

        if component not in READABLE_COMPONENTS:

            raise ValueError("Composant non autorise")

        metadata = self.client.describe_secret(
            SecretId=source_name(
                ENVIRONMENT,
                component,
            )
        )

        validate_secret_metadata(
            ENVIRONMENT,
            self.account_id,
            component,
            metadata,
        )

        return metadata

    def read(self, component):

        metadata = self.metadata(component)

        version = current_version(metadata)

        if version is None:

            return None

        response = self.client.get_secret_value(
            SecretId=metadata["ARN"],
            VersionId=version,
            VersionStage="AWSCURRENT",
        )

        if response.get("ARN") != metadata["ARN"]:

            raise ValueError("ARN du secret incoherent")

        if response.get("VersionId") != version:

            raise ValueError("Version du secret incoherente")

        if "AWSCURRENT" not in response.get(
            "VersionStages", []
        ):

            raise ValueError("Version courante non confirmee")

        payload = validate_payload(
            component,
            response.get("SecretString"),
        )

        return payload

    def initialize(self, component, payload):

        if component not in INITIALIZABLE_COMPONENTS:

            raise ValueError(
                "Initialisation du composant interdite"
            )

        if not isinstance(payload, dict):

            raise ValueError("Objet JSON attendu")

        expected_fields = (
            {"password"}
            if component == "agent-password"
            else {
                "username",
                "password",
                "host",
                "port",
                "dbname",
            }
        )

        if set(payload) != expected_fields:

            raise ValueError("Champs du secret non conformes")

        normalized = validate_payload(
            component,
            json.dumps(payload),
        )

        validate_password(normalized["password"])

        metadata = self.metadata(component)

        if current_version(metadata) is not None:

            raise ValueError(
                "Secret existant : remplacement interdit"
            )

        token = str(uuid.uuid4())

        response = self.client.put_secret_value(
            SecretId=metadata["ARN"],
            ClientRequestToken=token,
            SecretString=json.dumps(
                normalized,
                separators=(",", ":"),
            ),
        )

        if response.get("ARN") != metadata["ARN"]:

            raise RuntimeError(
                "Publication du secret non confirmee"
            )

        if response.get("VersionId") != token:

            raise RuntimeError(
                "Version publiee non confirmee"
            )

        confirmed = self.metadata(component)

        if current_version(confirmed) != token:

            raise RuntimeError(
                "Version courante inattendue"
            )

        if self.read(component) != normalized:

            raise RuntimeError(
                "Integrite du secret non confirmee"
            )

        return True
