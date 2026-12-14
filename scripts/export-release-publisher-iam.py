#!/usr/bin/env python3
"""Export des politiques IAM de publication pour validation."""

import argparse
import json
import subprocess
import tempfile

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

SOURCE = (
    ROOT / "infra/shared/iam-release-publisher.tf"
)


def extract(source, marker):

    start = source.index(marker) + len(marker)

    depth = 1

    quoted = False

    escaped = False

    for index in range(start, len(source)):

        char = source[index]

        if quoted:

            if escaped:

                escaped = False

            elif char == chr(92):

                escaped = True

            elif char == '"':

                quoted = False

            continue

        if char == '"':

            quoted = True

        elif char == "(":

            depth += 1

        elif char == ")":

            depth -= 1

            if depth == 0:

                return (
                    "jsonencode("
                    + source[start:index]
                    + ")"
                )

    raise ValueError("Expression Terraform incomplete")


def evaluate(expression):

    replacements = {
        "var.release_publisher_operator_arn":
            '"arn:aws:iam::123456789012:role/signalo-release-operator"',

        "${aws_s3_bucket.ci_sources.arn}":
            "arn:aws:s3:::signalo-ci-sources-validation",

        "${aws_s3_bucket.cd_artifacts.arn}":
            "arn:aws:s3:::signalo-cd-artifacts-validation",

        "aws_ecr_repository.signalo.arn":
            '"arn:aws:ecr:eu-west-3:123456789012:repository/signalo"',
    }

    for original, replacement in replacements.items():

        expression = expression.replace(
            original,
            replacement,
        )

    with tempfile.TemporaryDirectory() as directory:

        configuration = Path(directory) / "main.tf"

        configuration.write_text(
            "locals {" + chr(10)
            + "  policy = " + expression + chr(10)
            + "}" + chr(10),
            encoding="utf-8",
        )

        result = subprocess.run(
            [
                "terraform",
                f"-chdir={directory}",
                "console",
                "-no-color",
            ],
            input="local.policy" + chr(10),
            text=True,
            capture_output=True,
            check=False,
            timeout=60,
        )

        if result.returncode != 0:

            raise RuntimeError(
                "Evaluation Terraform impossible:"
                + chr(10)
                + result.stderr
                + chr(10)
                + result.stdout
            )

    return json.loads(
        json.loads(result.stdout.strip())
    )



def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--output-dir",
        required=True,
        type=Path,
    )

    args = parser.parse_args()

    args.output_dir.mkdir(
        mode=0o700,
        parents=True,
        exist_ok=False,
    )

    source = SOURCE.read_text()

    expressions = {
        "trust.json": extract(
            source,
            "assume_role_policy = jsonencode(",
        ),
        "permissions.json": extract(
            source,
            "policy = jsonencode(",
        ),
    }

    # Le marqueur de permissions doit correspondre
    # au bloc aws_iam_role_policy, pas au trust policy.
    policy_source = source.split(
        'resource "aws_iam_role_policy" "release_publisher"',
        1,
    )[1]

    expressions["permissions.json"] = extract(
        policy_source,
        "policy = jsonencode(",
    )

    for name, expression in expressions.items():

        policy = evaluate(expression)

        destination = args.output_dir / name

        with destination.open("x") as handle:

            json.dump(
                policy,
                handle,
                indent=2,
                sort_keys=True,
            )

            handle.write(chr(10))

        destination.chmod(0o600)

        print(f"PASS: Politique exportee: {name}")

    print("SUCCESS: Politiques IAM publication exportees")


if __name__ == "__main__":

    main()
