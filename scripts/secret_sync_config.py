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
