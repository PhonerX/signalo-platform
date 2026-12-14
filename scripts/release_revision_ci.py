"""Verification CI de la revision de deploiement."""

import json
import re
import urllib.parse
import urllib.request

from datetime import datetime, timezone


REPOSITORY = "PhonerX/signalo-platform"

WORKFLOW = ".github/workflows/ci-platform.yml"

API = f"https://api.github.com/repos/{REPOSITORY}"


def require(condition, message):

    if not condition:

        raise ValueError(message)


def github(path):

    request = urllib.request.Request(
        API + "/" + path,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "Signalo-Release-Publisher",
        },
    )

    with urllib.request.urlopen(
        request,
        timeout=30,
    ) as response:

        raw = response.read(2 * 1024 * 1024 + 1)

    require(
        len(raw) <= 2 * 1024 * 1024,
        "Reponse GitHub trop volumineuse",
    )

    return json.loads(raw)


def validate_run(run, commit, workflow=WORKFLOW):

    require(
        isinstance(run, dict),
        "Execution plateforme invalide",
    )

    require(
        run.get("head_sha") == commit,
        "Commit CI plateforme incoherent",
    )

    require(
        run.get("head_branch") == "main",
        "Branche CI plateforme interdite",
    )

    require(
        run.get("path") == workflow,
        "Workflow plateforme incoherent",
    )

    require(
        run.get("event") == "push",
        "Evenement CI plateforme interdit",
    )

    require(
        run.get("status") == "completed",
        "CI plateforme non terminee",
    )

    require(
        run.get("conclusion") == "success",
        "CI plateforme non reussie",
    )

    for field in (
        "repository",
        "head_repository",
    ):

        repository = run.get(field)

        require(
            isinstance(repository, dict)
            and repository.get("full_name") == REPOSITORY,
            "Depot CI plateforme incoherent",
        )

    for field in ("id", "run_attempt"):

        require(
            type(run.get(field)) is int
            and run[field] > 0,
            f"Identifiant CI invalide: {field}",
        )

    return {
        "deployment_commit": commit,
        "workflow": workflow,
        "repository": REPOSITORY,
        "execution": str(run["id"]),
        "attempt": str(run["run_attempt"]),
        "conclusion": "success",
    }


def verify_revision_ci(
    commit,
    client=github,
    workflow=WORKFLOW,
):

    require(
        workflow in {
            WORKFLOW,
            ".github/workflows/ci-admission.yml",
        },
        "Workflow de deploiement interdit",
    )

    require(
        isinstance(commit, str)
        and re.fullmatch(r"[a-f0-9]{40}", commit),
        "Commit plateforme invalide",
    )

    query = urllib.parse.urlencode({
        "branch": "main",
        "head_sha": commit,
        "event": "push",
        "per_page": 100,
    })

    runs = client(
        f"actions/workflows/{workflow.rsplit(chr(47), 1)[-1]}/runs?"
        + query
    )

    require(
        isinstance(runs, dict),
        "Reponse CI plateforme invalide",
    )

    candidates = runs.get("workflow_runs")

    require(
        isinstance(candidates, list)
        and len(candidates) > 0,
        "Execution CI plateforme absente",
    )

    require(
        type(runs.get("total_count")) is int
        and runs["total_count"] == len(candidates),
        "Liste CI plateforme incomplete",
    )

    require(
        all(
            isinstance(run, dict)
            and type(run.get("id")) is int
            and run["id"] > 0
            for run in candidates
        ),
        "Liste des executions CI invalide",
    )

    latest = max(
        candidates,
        key=lambda run: run["id"],
    )

    run_id = latest["id"]

    detailed = client(
        f"actions/runs/{run_id}"
    )

    require(
        detailed.get("id") == run_id,
        "Identifiant execution GitHub incoherent",
    )

    require(
        detailed.get("run_attempt")
        == latest.get("run_attempt"),
        "Tentative CI plateforme modifiee",
    )

    record = validate_run(
        detailed,
        commit,
        workflow,
    )

    record["verified_at"] = (
        datetime.now(timezone.utc)
        .isoformat()
    )

    print("PASS: CI du commit de deploiement reussie")

    return record


def verify_deployment_ci(commit, client=github):

    platform = verify_revision_ci(
        commit,
        client,
        WORKFLOW,
    )

    admission = verify_revision_ci(
        commit,
        client,
        ".github/workflows/ci-admission.yml",
    )

    return {
        "platform": platform,
        "admission": admission,
    }
