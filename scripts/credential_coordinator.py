"""Coordination de l'initialisation des identifiants Signalo."""

from credential_generation import (
    generate_password,
    validate_password,
)

from credential_initialization import (
    InitializationAction,
    determine_postgres_action,
    determine_agent_action,
)

from secret_sync_config import validate_hostname


POSTGRES_COMPONENTS = {
    "postgres-application": "signalo_app",
    "postgres-migration": "signalo_migrate",
}


def initialize_credentials(
    secrets,
    database,
    postgres_host,
    apply=False,
):

    if type(apply) is not bool:

        raise ValueError("Mode d'execution invalide")

    validate_hostname(postgres_host)

    results = {}

    with database.lock():

        # Toutes les sources sont inspectees avant
        # la premiere modification persistante.

        payloads = {
            component: secrets.read(component)
            for component in (
                *POSTGRES_COMPONENTS,
                "agent-password",
                "redis",
            )
        }

        if payloads["redis"] is None:

            raise ValueError(
                "Secret Redis absent : "
                "initialisation Terraform requise"
            )

        database.verify_redis(
            payloads["redis"]["auth_token"]
        )

        actions = {}

        for component, role in POSTGRES_COMPONENTS.items():

            payload = payloads[component]

            exists = database.inspect(role)

            authenticated = None

            if payload is not None:

                if payload["host"] != postgres_host:

                    raise ValueError(
                        "Endpoint PostgreSQL incoherent"
                    )

                if payload["username"] != role:

                    raise ValueError(
                        "Compte PostgreSQL incoherent"
                    )

                validate_password(payload["password"])

                if exists:

                    authenticated = database.authenticate(
                        role,
                        payload["password"],
                    )

            actions[component] = determine_postgres_action(
                payload is not None,
                exists,
                authenticated,
            )

        agent = payloads["agent-password"]

        if agent is not None:

            validate_password(agent["password"])

        actions["agent-password"] = determine_agent_action(
            agent is not None
        )

        for component, action in actions.items():

            results[component] = action.value

        results["redis"] = "conserver"

        # La simulation ne genere ni ne publie
        # de nouveaux identifiants.

        if not apply:

            return results

        for component, role in POSTGRES_COMPONENTS.items():

            action = actions[component]

            if action is InitializationAction.PRESERVE:

                continue

            if action is InitializationAction.INITIALIZE:

                payload = {
                    "username": role,
                    "password": generate_password(),
                    "host": postgres_host,
                    "port": 5432,
                    "dbname": "signalo",
                }

                secrets.initialize(
                    component,
                    payload,
                )

            else:

                payload = payloads[component]

            # Relire la valeur effectivement conservee
            # avant toute creation de compte.

            confirmed = secrets.read(component)

            if confirmed != payload:

                raise RuntimeError(
                    "Identifiants publies non confirmes"
                )

            database.create(
                role,
                confirmed["password"],
            )

            if database.authenticate(
                role,
                confirmed["password"],
            ) is not True:

                raise RuntimeError(
                    "Authentification PostgreSQL non confirmee"
                )

        if (
            actions["agent-password"]
            is InitializationAction.INITIALIZE
        ):

            secrets.initialize(
                "agent-password",
                {"password": generate_password()},
            )

        # Verification finale des identifiants conserves.

        for component, role in POSTGRES_COMPONENTS.items():

            payload = secrets.read(component)

            if payload is None:

                raise RuntimeError(
                    "Secret PostgreSQL absent"
                )

            if payload["host"] != postgres_host:

                raise RuntimeError(
                    "Endpoint PostgreSQL modifie"
                )

            if payload["username"] != role:

                raise RuntimeError(
                    "Compte PostgreSQL modifie"
                )

            if database.inspect(role) is not True:

                raise RuntimeError(
                    "Compte PostgreSQL absent"
                )

            if database.authenticate(
                role,
                payload["password"],
            ) is not True:

                raise RuntimeError(
                    "Identifiants PostgreSQL incoherents"
                )

        agent = secrets.read("agent-password")

        if agent is None:

            raise RuntimeError("Secret agent absent")

        validate_password(agent["password"])

        redis = secrets.read("redis")

        if redis != payloads["redis"]:

            raise RuntimeError(
                "Secret Redis modifie pendant l'initialisation"
            )

        database.verify_redis(redis["auth_token"])

    return results
