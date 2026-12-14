"""Initialisation securisee des comptes PostgreSQL Signalo."""

from contextlib import contextmanager

from psycopg import sql

from credential_generation import validate_password

AUTHORIZED_ROLES = (
    "signalo_app",
    "signalo_migrate",
)

LOCK_ID = 73202612014

def validate_role_name(role):

    if role not in AUTHORIZED_ROLES:

        raise ValueError("Compte PostgreSQL non autorise")

    return True

@contextmanager
def initialization_lock(connection):

    if not connection.autocommit:

        raise ValueError(
            "Connexion administrative autocommit requise"
        )

    acquired = connection.execute(
        "SELECT pg_try_advisory_lock(%s)",
        (LOCK_ID,),
    ).fetchone()[0]

    if acquired is not True:

        raise RuntimeError(
            "Une initialisation est deja en cours"
        )

    try:

        yield

    finally:

        released = connection.execute(
            "SELECT pg_advisory_unlock(%s)",
            (LOCK_ID,),
        ).fetchone()[0]

        if released is not True:

            raise RuntimeError(
                "Liberation du verrou non confirmee"
            )

def inspect_role(connection, role):

    validate_role_name(role)

    result = connection.execute(
        """
        SELECT
            rolcanlogin,
            rolsuper,
            rolcreatedb,
            rolcreaterole,
            rolreplication,
            rolbypassrls,
            oid
        FROM pg_catalog.pg_roles
        WHERE rolname = %s
        """,
        (role,),
    ).fetchone()

    if result is None:

        return False

    login, *attributes, oid = result

    if login is not True or any(attributes):

        raise ValueError(
            "Attributs du compte non conformes"
        )

    membership = connection.execute(
        """
        SELECT EXISTS (
            SELECT 1
            FROM pg_catalog.pg_auth_members
            WHERE member = %s
        )
        """,
        (oid,),
    ).fetchone()[0]

    if membership:

        raise ValueError(
            "Appartenance a un autre role interdite"
        )

    return True

def create_role(connection, role, password):

    validate_role_name(role)
    validate_password(password)

    with connection.transaction():

        if inspect_role(connection, role):

            raise ValueError(
                "Compte existant : modification interdite"
            )

        verifier = connection.pgconn.encrypt_password(
            password.encode("utf-8"),
            role.encode("utf-8"),
            b"scram-sha-256",
        ).decode("ascii")

        if not verifier.startswith("SCRAM-SHA-256$"):

            raise RuntimeError(
                "Format SCRAM non conforme"
            )

        statement = sql.SQL(
            """
            CREATE ROLE {}
            WITH LOGIN
            NOSUPERUSER
            NOCREATEDB
            NOCREATEROLE
            NOREPLICATION
            NOBYPASSRLS
            PASSWORD {}
            """
        ).format(
            sql.Identifier(role),
            sql.Literal(verifier),
        )

        connection.execute(statement)

        if not inspect_role(connection, role):

            raise RuntimeError(
                "Creation du compte non confirmee"
            )

    return True

def verify_authentication(
    connector,
    role,
    password,
):

    validate_role_name(role)

    if not isinstance(password, str) or not password:

        raise ValueError("Identifiant invalide")

    with connector(role, password) as connection:

        result = connection.execute(
            """
            SELECT current_user, current_database()
            """
        ).fetchone()

        if result != (role, "signalo"):

            raise ValueError(
                "Contexte PostgreSQL non conforme"
            )

    return True
