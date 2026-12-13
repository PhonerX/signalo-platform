#!/usr/bin/env python3

"""Recette fonctionnelle automatisee de Signalo."""

import base64
import io
import json
import os
import re
import time
import uuid

from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import (
    Request,
    build_opener,
    HTTPRedirectHandler,
    ProxyHandler,
)

import psycopg

from PIL import Image


WEB = "http://signalo-web.test.svc.cluster.local:8000"

WORKER = "http://signalo-worker.test.svc.cluster.local:9101"

TOTAL = 0


class NoRedirect(HTTPRedirectHandler):

    def redirect_request(
        self, req, fp, code, msg, headers, newurl
    ):
        return None


OPENER = build_opener(
    ProxyHandler({}),
    NoRedirect()
)


def require(condition, message):

    if not condition:
        raise RuntimeError(message)


def passed(identifier, message):

    global TOTAL

    TOTAL += 1

    print(
        f"PASS: {identifier} {message}",
        flush=True
    )


def request(
    base,
    path,
    method="GET",
    data=None,
    headers=None,
    expected=200
):

    require(
        base in (WEB, WORKER),
        "Destination HTTP interdite"
    )

    require(
        path.startswith("/")
        and not path.startswith("//"),
        "Chemin HTTP invalide"
    )

    req = Request(
        base + path,
        data=data,
        headers=headers or {},
        method=method
    )

    try:
        response = OPENER.open(req, timeout=15)

    except HTTPError as error:
        response = error

    with response:

        status = response.code

        require(
            status == expected,
            f"HTTP inattendu : {status}, attendu {expected}"
        )

        body = response.read(2 * 1024 * 1024 + 1)

        require(
            len(body) <= 2 * 1024 * 1024,
            "Reponse HTTP trop volumineuse"
        )

        return body, response.headers


def get_json(path):

    body, headers = request(WEB, path)

    require(
        headers.get_content_type() == "application/json",
        "Reponse JSON attendue"
    )

    return json.loads(body)


def make_photo():

    output = io.BytesIO()

    image = Image.new(
        "RGB",
        (640, 480),
        (80, 120, 160)
    )

    image.save(output, format="JPEG")

    return output.getvalue()


def multipart(fields, photo):

    boundary = "signalo-" + uuid.uuid4().hex

    parts = []

    for name, value in fields.items():

        parts.extend([
            f"--{boundary}\r\n".encode(),
            (
                f'Content-Disposition: form-data; '
                f'name="{name}"\r\n\r\n'
            ).encode(),
            value.encode("utf-8"),
            b"\r\n"
        ])

    parts.extend([
        f"--{boundary}\r\n".encode(),
        (
            'Content-Disposition: form-data; '
            'name="photo"; filename="recette.jpg"\r\n'
        ).encode(),
        b"Content-Type: image/jpeg\r\n\r\n",
        photo,
        b"\r\n",
        f"--{boundary}--\r\n".encode()
    ])

    return (
        b"".join(parts),
        f"multipart/form-data; boundary={boundary}"
    )


def database():

    return psycopg.connect(
        os.environ["DATABASE_URL"],
        autocommit=True,
        connect_timeout=5,
        sslmode="verify-full",
        sslrootcert="/etc/ssl/certs/rds-global-bundle.pem",
        options=(
            "-c default_transaction_read_only=on "
            "-c statement_timeout=10000"
        )
    )


def main():

    version = os.environ["SIGNALO_TEST_VERSION"]

    execution = os.environ["SIGNALO_TEST_EXECUTION"]

    require(
        os.environ.get("SIGNALO_ENV") == "test",
        "Environnement de recette obligatoire"
    )

    require(
        re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version),
        "Version invalide"
    )

    require(
        re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", execution),
        "Execution invalide"
    )

    password = os.environ.get("AGENT_PASSWORD")

    require(
        bool(password),
        "Secret agent absent"
    )

    token = base64.b64encode(
        f"agent:{password}".encode()
    ).decode()

    auth = {
        "Authorization": f"Basic {token}"
    }

    print("=== Recette fonctionnelle Signalo ===")
    print(f"Version: {version}")
    print(f"Execution: {execution}")

    # R01 : disponibilite et version.

    health = get_json("/health")

    require(
        health["status"] == "ok"
        and health["version"] == version,
        "Etat ou version applicative incorrecte"
    )

    passed("R01", "Disponibilite et version conformes")

    # R02 : disponibilite des dependances.

    ready = get_json("/ready")

    require(
        ready["status"] == "ready"
        and ready["version"] == version,
        "Application non disponible"
    )

    for dependency in (
        "database",
        "schema",
        "queue",
        "storage"
    ):

        require(
            ready["checks"].get(dependency) == "ok",
            f"Dependance indisponible : {dependency}"
        )

    passed("R02", "PostgreSQL Redis schema et stockage disponibles")

    # R03 : formulaire citoyen.

    body, headers = request(WEB, "/")

    require(
        headers.get_content_type() == "text/html"
        and len(body) > 0,
        "Formulaire citoyen invalide"
    )

    passed("R03", "Formulaire citoyen accessible")

    # R04 et R05 : creation avec photo.

    marker = uuid.uuid4().hex[:12]

    description = (
        f"Signalement fictif de recette automatisee "
        f"{execution} {marker}"
    )

    photo = make_photo()

    data, content_type = multipart(
        {
            "category": "voirie",
            "description": description,
            "location": "Zone fictive de recette",
            "email": ""
        },
        photo
    )

    body, headers = request(
        WEB,
        "/api/reports",
        method="POST",
        data=data,
        headers={
            "Content-Type": content_type
        },
        expected=201
    )

    require(
        headers.get_content_type() == "application/json",
        "Creation API sans reponse JSON"
    )

    created = json.loads(body)

    reference = created["reference"]

    require(
        re.fullmatch(r"SIG-[A-Z0-9]+", reference),
        "Reference de signalement invalide"
    )

    api_path = f"/api/reports/{reference}"

    require(
        created["url"] == api_path,
        "URL de consultation incoherente"
    )

    passed("R04", "Signalement fictif cree")

    print(f"Reference: {reference}", flush=True)

    # Connexion SQL limitee a la lecture.

    with database() as connection:

        identity = connection.execute(
            "SELECT current_database(), current_user"
        ).fetchone()

        require(
            identity == ("signalo", "signalo_app"),
            "Identite PostgreSQL non autorisee"
        )

        row = connection.execute("""
            SELECT id, description, photo_key, status
            FROM public.reports
            WHERE reference = %s
        """, (reference,)).fetchone()

        require(
            row is not None
            and row[1] == description
            and row[2] == f"photos/{reference}.jpg"
            and row[3] == "new",
            "Signalement PostgreSQL incoherent"
        )

        report_id = row[0]

        original, headers = request(
            WEB,
            f"/media/{row[2]}"
        )

        require(
            headers.get_content_type() == "image/jpeg"
            and original == photo,
            "Photo originale non conforme"
        )

        passed("R05", "Photo originale stockee et restituee")

        # R06 : traitement asynchrone.

        deadline = time.monotonic() + 120

        while True:

            report = get_json(api_path)

            require(
                report["reference"] == reference
                and report["category"] == "voirie",
                "Signalement retourne incoherent"
            )

            require(
                report["photo_status"] != "failed",
                "Traitement asynchrone en echec"
            )

            if report["photo_status"] == "ready":
                break

            require(
                time.monotonic() < deadline,
                "Delai de traitement asynchrone depasse"
            )

            time.sleep(3)

        passed("R06", "Traitement asynchrone termine")

        # R07 : suivi citoyen.

        body, headers = request(
            WEB,
            f"/reports/{reference}"
        )

        require(
            headers.get_content_type() == "text/html"
            and reference.encode() in body,
            "Page de suivi non conforme"
        )

        passed("R07", "Consultation citoyenne validee")

        # R08 : miniature.

        thumbnail = f"/media/thumbnails/{reference}.jpg"

        require(
            report["thumbnail"] == thumbnail,
            "URL de miniature incoherente"
        )

        body, headers = request(WEB, thumbnail)

        require(
            headers.get_content_type() == "image/jpeg",
            "Type de miniature incorrect"
        )

        with Image.open(io.BytesIO(body)) as image:

            require(
                image.format == "JPEG",
                "Format de miniature incorrect"
            )

            image.load()

            require(
                0 < image.width <= 640
                and 0 < image.height <= 480,
                "Dimensions de miniature incorrectes"
            )

        passed("R08", "Miniature JPEG valide")

        # R09 : acces agent non authentifie.

        _, headers = request(
            WEB,
            "/agents",
            expected=401
        )

        require(
            headers.get(
                "WWW-Authenticate", ""
            ).startswith("Basic"),
            "Authentification HTTP attendue"
        )

        passed("R09", "Acces agent non authentifie refuse")

        # R10 : authentification agent.

        body, headers = request(
            WEB,
            "/agents",
            headers=auth
        )

        require(
            headers.get_content_type() == "text/html"
            and reference.encode() in body,
            "Interface agent non conforme"
        )

        passed("R10", "Authentification agent validee")

        # R11 : modification du statut.

        data = urlencode({
            "status": "in_progress"
        }).encode()

        request(
            WEB,
            f"/agents/reports/{report_id}/status",
            method="POST",
            data=data,
            headers={
                **auth,
                "Content-Type":
                    "application/x-www-form-urlencoded"
            },
            expected=302
        )

        report = get_json(api_path)

        require(
            report["status"] == "in_progress",
            "Modification du statut non confirmee"
        )

        passed("R11", "Modification du statut confirmee")

        # R12 : notification du service concerne.

        deadline = time.monotonic() + 30

        while True:

            notifications = connection.execute("""
                SELECT team
                FROM public.notifications
                WHERE report_id = %s
            """, (report_id,)).fetchall()

            if ("Voirie",) in notifications:
                break

            require(
                time.monotonic() < deadline,
                "Notification Voirie absente"
            )

            time.sleep(2)

        passed("R12", "Notification Voirie enregistree")

    # R13 : metriques web.

    body, _ = request(WEB, "/metrics")

    require(
        b"# HELP " in body
        and b"# TYPE " in body,
        "Metriques web invalides"
    )

    passed("R13", "Metriques web disponibles")

    # R14 : metriques worker.

    body, _ = request(WORKER, "/metrics")

    require(
        b"# HELP " in body
        and b"# TYPE " in body,
        "Metriques worker invalides"
    )

    passed("R14", "Metriques worker disponibles")

    require(
        TOTAL == 14,
        "Nombre de controles incomplet"
    )

    print(f"SUCCESS: {TOTAL}/14 tests de recette reussis")


if __name__ == "__main__":

    try:
        main()

    except RuntimeError as error:

        raise SystemExit(
            f"FAIL: {error}"
        ) from None

    except Exception as error:

        raise SystemExit(
            f"FAIL: Recette interrompue ({type(error).__name__})"
        ) from None
