#!/usr/bin/env python3
"""Export hors ligne des politiques IAM Terraform de production."""

import argparse
import hashlib
import json
import re
import subprocess
import tempfile

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SHARED = ROOT / "infra/shared"

ACCOUNT = "123456789012"
REGION = "eu-west-3"

FIXTURES = {
    "account_id": ACCOUNT,
    "ci_bucket": "signalo-ci-sources-validation",
    "ecr_arn": (
        f"arn:aws:ecr:{REGION}:{ACCOUNT}:repository/signalo"
    ),
    "eks_arn": (
        f"arn:aws:eks:{REGION}:{ACCOUNT}:cluster/signalo-eks"
    ),
    "security_group_arn": (
        f"arn:aws:ec2:{REGION}:{ACCOUNT}:"
        "security-group/sg-00000000000000001"
    ),
    "subnets": {
        "a": {
            "arn": (
                f"arn:aws:ec2:{REGION}:{ACCOUNT}:"
                "subnet/subnet-00000000000000001"
            )
        },
        "b": {
            "arn": (
                f"arn:aws:ec2:{REGION}:{ACCOUNT}:"
                "subnet/subnet-00000000000000002"
            )
        },
    },
}


def extract_expression(source, attribute):

    pattern = (
        r"(?m)^\s*" + re.escape(attribute)
        + r"\s*=\s*(jsonencode\s*\()"
    )

    matches = list(re.finditer(pattern, source))

    assert len(matches) == 1, (
        "Expression Terraform inattendue",
        attribute,
    )

    start = matches[0].start(1)
    opening = source.index("(", start)

    depth = 1
    quoted = False
    escaped = False

    for index in range(opening + 1, len(source)):

        char = source[index]

        if quoted:

            if escaped:
                escaped = False

            elif char == "\\":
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
                return source[start:index + 1]

    raise ValueError("Expression Terraform incomplete")


def substitute(expression):

    replacements = {
        "data.aws_caller_identity.cd_prod[0].account_id":
            "local.fixture.account_id",

        "aws_s3_bucket.ci_sources.arn":
            "local.ci_bucket_arn",

        "aws_s3_bucket.ci_sources.bucket":
            "local.fixture.ci_bucket",

        "aws_ecr_repository.signalo.arn":
            "local.fixture.ecr_arn",

        "aws_eks_cluster.main[0].arn":
            "local.fixture.eks_arn",

        "aws_security_group.codebuild_cd_prod[0].arn":
            "local.fixture.security_group_arn",

        "aws_subnet.codebuild_cd_prod":
            "local.fixture.subnets",
    }

    for original, replacement in replacements.items():

        expression = expression.replace(
            original,
            replacement,
        )

    unresolved = re.findall(
        r"\b(?:data\.aws_|aws_)[a-zA-Z0-9_.]+",
        expression,
    )

    assert not unresolved, (
        "References Terraform non resolues",
        sorted(set(unresolved)),
    )

    return expression


def evaluate(directory, expression):

    configuration = directory / "policy.tf"

    configuration.write_text(
        "locals {\n"
        "  evaluated_policy = "
        + expression
        + "\n}\n"
    )

    result = subprocess.run(
        [
            "terraform",
            f"-chdir={directory}",
            "console",
            "-no-color",
        ],
        input="local.evaluated_policy\n",
        text=True,
        capture_output=True,
        check=True,
        timeout=60,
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

    files = [
        (
            "iam-cd-prod.tf",
            "assume_role_policy",
            "trust.json",
        ),
        (
            "iam-cd-prod-permissions.tf",
            "policy",
            "permissions.json",
        ),
    ]

    with tempfile.TemporaryDirectory() as temporary:

        directory = Path(temporary)

        (directory / "fixtures.tf.json").write_text(
            json.dumps({
                "locals": {
                    "fixture": FIXTURES,
                    "ci_bucket_arn": (
                        "arn:aws:s3:::"
                        + FIXTURES["ci_bucket"]
                    ),
                    "cd_prod_region": REGION,
                    "cd_prod_project_name": "signalo-cd-prod",
                    "cd_prod_role_name": "signalo-codebuild-cd-prod",
                }
            })
        )

        for filename, attribute, output in files:

            original = (SHARED / filename).read_text()

            expression = extract_expression(
                original,
                attribute,
            )

            policy = evaluate(
                directory,
                substitute(expression),
            )

            assert policy["Version"] == "2012-10-17"
            assert policy["Statement"]

            target = args.output_dir / output

            target.write_text(
                json.dumps(
                    policy,
                    indent=2,
                    sort_keys=True,
                ) + "\n"
            )

            target.chmod(0o600)

            digest = hashlib.sha256(
                target.read_bytes()
            ).hexdigest()

            print(f"PASS: Politique exportee: {output}")

            print(
                "Instructions:",
                len(policy["Statement"]),
            )

            print(f"SHA256: {digest}")

    print("SUCCESS: Politiques IAM Terraform exportees")


if __name__ == "__main__":
    main()
