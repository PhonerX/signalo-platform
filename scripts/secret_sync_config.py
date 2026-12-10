"""Preparation des configurations applicatives Signalo — D-11."""

from urllib.parse import quote, urlencode

ENVIRONMENTS = ("test", "prod")

SECRET_MAPPING = {
    "postgres-application": ("db-app", "DATABASE_URL"),
    "postgres-migration": ("db-migrate", "DATABASE_URL"),
    "redis": ("redis", "REDIS_URL"),
    "agent-password": ("agent-password", "AGENT_PASSWORD"),
}


def validate_environment(environment):
    if environment not in ENVIRONMENTS:
        raise ValueError("Environnement non autorise")


def postgres_options():
    return urlencode({
        "sslmode": "verify-full",
        "sslrootcert": "/etc/ssl/certs/rds-global-bundle.pem",
    })


def redis_options():
    return urlencode({
        "ssl_cert_reqs": "required",
        "ssl_check_hostname": "True",
    })


def encode_component(value):
    if not isinstance(value, str) or not value:
        raise ValueError("Composant invalide")

    return quote(value, safe="")


def source_name(environment, component):
    validate_environment(environment)

    if component not in SECRET_MAPPING:
        raise ValueError("Composant non autorise")

    return f"signalo/{environment}/{component}"


def destination(environment, component):
    validate_environment(environment)

    if component not in SECRET_MAPPING:
        raise ValueError("Composant non autorise")

    name, key = SECRET_MAPPING[component]

    return {
        "namespace": environment,
        "name": name,
        "key": key,
    }


def validate_hostname(hostname):
    import re

    if not isinstance(hostname, str):
        raise ValueError("Nom DNS invalide")

    if not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9.-]*[A-Za-z0-9]",
        hostname,
    ):
        raise ValueError("Nom DNS invalide")

    return hostname


def validate_port(port):
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("Port invalide")

    return port


def build_postgres_url(username, password, hostname, port=5432,
                       database="signalo"):

    if username not in ("signalo_app", "signalo_migrate"):
        raise ValueError("Compte PostgreSQL non autorise")

    if database != "signalo":
        raise ValueError("Base PostgreSQL non autorisee")

    hostname = validate_hostname(hostname)
    port = validate_port(port)

    user = encode_component(username)
    pwd = encode_component(password)
    db = encode_component(database)

    return (
        f"postgresql://{user}:{pwd}"
        f"@{hostname}:{port}/{db}"
        f"?{postgres_options()}"
    )


def build_redis_url(auth_token, hostname, port=6379):

    hostname = validate_hostname(hostname)
    port = validate_port(port)

    token = encode_component(auth_token)

    return (
        f"rediss://:{token}"
        f"@{hostname}:{port}/0"
        f"?{redis_options()}"
    )
