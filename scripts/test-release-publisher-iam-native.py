#!/usr/bin/env python3
"""Simulation AWS native des permissions du publisher."""

import argparse
import json
import subprocess

from pathlib import Path


ACCOUNT = "123456789012"

CI = "arn:aws:s3:::signalo-ci-sources-validation"

CD = "arn:aws:s3:::signalo-cd-artifacts-validation"

ECR = (
    f"arn:aws:ecr:eu-west-3:{ACCOUNT}:repository/signalo"
)

DESCRIPTOR = (
    CI + "/validated-deliveries/1.1.0/123456-1.json"
)

TRAINING = (
    CI + "/training-deliveries/1.0.0/123456-1.json"
)

PACKAGE = (
    CD + "/releases/1.1.0/123456-1/package.zip"
)

CONDITIONS = {
    "s3:if-none-match": "*",
    "s3:x-amz-server-side-encryption": "AES256",
}


def simulate(policy, action, resource, context):

    command = [
        "aws",
        "iam",
        "simulate-custom-policy",
        "--region", "eu-west-3",
        "--policy-input-list", policy,
        "--action-names", action,
        "--resource-arns", resource,
        "--output", "json",
        "--no-cli-pager",
    ]

    if context:

        entries = [
            {
                "ContextKeyName": name,
                "ContextKeyValues": [value],
                "ContextKeyType": "string",
            }
            for name, value in context.items()
        ]

        command.extend([
            "--context-entries",
            json.dumps(entries),
        ])

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )

    data = json.loads(result.stdout)

    evaluations = data["EvaluationResults"]

    assert len(evaluations) == 1

    return evaluations[0]["EvalDecision"]


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--policy",
        type=Path,
        required=True,
    )

    args = parser.parse_args()

    policy = args.policy.read_text()

    tests = [
        (
            "Lecture CI standard",
            "s3:GetObject",
            DESCRIPTOR,
            {},
            "allowed",
        ),
        (
            "Lecture version CI standard",
            "s3:GetObjectVersion",
            DESCRIPTOR,
            {},
            "allowed",
        ),
        (
            "Lecture CI training",
            "s3:GetObject",
            TRAINING,
            {},
            "explicitDeny",
        ),
        (
            "Lecture version training",
            "s3:GetObjectVersion",
            TRAINING,
            {},
            "explicitDeny",
        ),
        (
            "Lecture version package",
            "s3:GetObjectVersion",
            PACKAGE,
            {},
            "allowed",
        ),
        (
            "Lecture package non versionnee",
            "s3:GetObject",
            PACKAGE,
            {},
            "implicitDeny",
        ),
        (
            "Publication conditionnelle chiffree",
            "s3:PutObject",
            PACKAGE,
            CONDITIONS,
            "allowed",
        ),
        (
            "Publication sans condition",
            "s3:PutObject",
            PACKAGE,
            {
                "s3:x-amz-server-side-encryption":
                    "AES256"
            },
            "implicitDeny",
        ),
        (
            "Publication sans chiffrement explicite",
            "s3:PutObject",
            PACKAGE,
            {
                "s3:if-none-match": "*"
            },
            "implicitDeny",
        ),
        (
            "Publication chiffrement incorrect",
            "s3:PutObject",
            PACKAGE,
            {
                "s3:if-none-match": "*",
                "s3:x-amz-server-side-encryption":
                    "aws:kms",
            },
            "implicitDeny",
        ),
        (
            "Suppression package",
            "s3:DeleteObject",
            PACKAGE,
            {},
            "explicitDeny",
        ),
        (
            "Suppression version package",
            "s3:DeleteObjectVersion",
            PACKAGE,
            {},
            "explicitDeny",
        ),
        (
            "Publication dans CI",
            "s3:PutObject",
            DESCRIPTOR,
            CONDITIONS,
            "implicitDeny",
        ),
        (
            "Publication artefact pipeline",
            "s3:PutObject",
            CD + "/pipeline/artifact.zip",
            CONDITIONS,
            "implicitDeny",
        ),
        (
            "Publication preuve",
            "s3:PutObject",
            CD + "/evidence/result.json",
            CONDITIONS,
            "implicitDeny",
        ),
        (
            "Description registre Signalo",
            "ecr:DescribeRepositories",
            ECR,
            {},
            "allowed",
        ),
        (
            "Description image Signalo",
            "ecr:DescribeImages",
            ECR,
            {},
            "allowed",
        ),
        (
            "Description autre registre",
            "ecr:DescribeImages",
            ECR + "-other",
            {},
            "implicitDeny",
        ),
        (
            "Publication image ECR",
            "ecr:PutImage",
            ECR,
            {},
            "implicitDeny",
        ),
        (
            "Suppression image ECR",
            "ecr:BatchDeleteImage",
            ECR,
            {},
            "implicitDeny",
        ),
        (
            "Authentification ECR",
            "ecr:GetAuthorizationToken",
            "*",
            {},
            "implicitDeny",
        ),
        (
            "Demarrage CodeBuild",
            "codebuild:StartBuild",
            f"arn:aws:codebuild:eu-west-3:{ACCOUNT}:project/signalo-cd-prod",
            {},
            "implicitDeny",
        ),
        (
            "Demarrage CodePipeline",
            "codepipeline:StartPipelineExecution",
            f"arn:aws:codepipeline:eu-west-3:{ACCOUNT}:signalo-cd",
            {},
            "implicitDeny",
        ),
        (
            "Approbation production",
            "codepipeline:PutApprovalResult",
            f"arn:aws:codepipeline:eu-west-3:{ACCOUNT}:signalo-cd/Release/Approval",
            {},
            "implicitDeny",
        ),
        (
            "Lecture secret",
            "secretsmanager:GetSecretValue",
            f"arn:aws:secretsmanager:eu-west-3:{ACCOUNT}:secret:signalo/prod/database",
            {},
            "implicitDeny",
        ),
        (
            "Lecture etat Terraform",
            "s3:GetObject",
            "arn:aws:s3:::signalo-tfstate-validation/shared/terraform.tfstate",
            {},
            "implicitDeny",
        ),
        (
            "Lecture photo production",
            "s3:GetObject",
            "arn:aws:s3:::signalo-prod-photos-validation/photo.jpg",
            {},
            "implicitDeny",
        ),
        (
            "Description EKS",
            "eks:DescribeCluster",
            f"arn:aws:eks:eu-west-3:{ACCOUNT}:cluster/signalo-eks",
            {},
            "implicitDeny",
        ),
        (
            "Transmission role IAM",
            "iam:PassRole",
            f"arn:aws:iam::{ACCOUNT}:role/signalo-codebuild-cd-prod",
            {},
            "implicitDeny",
        ),
        (
            "Assumer role production",
            "sts:AssumeRole",
            f"arn:aws:iam::{ACCOUNT}:role/signalo-codebuild-cd-prod",
            {},
            "implicitDeny",
        ),
        (
            "Publication condition If-None-Match incorrecte",
            "s3:PutObject",
            PACKAGE,
            {
                "s3:if-none-match": "incorrect",
                "s3:x-amz-server-side-encryption": "AES256",
            },
            "implicitDeny",
        ),
        (
            "Publication condition ETag non autorisee",
            "s3:PutObject",
            PACKAGE,
            {
                "s3:if-none-match": '"0123456789abcdef"',
                "s3:x-amz-server-side-encryption": "AES256",
            },
            "implicitDeny",
        ),
    ]

    failures = 0

    for index, test in enumerate(tests, 1):

        name, action, resource, context, expected = test

        actual = simulate(
            policy,
            action,
            resource,
            context,
        )

        if actual == expected:

            print(
                f"PASS: T{index:02} {name}: {actual}",
                flush=True,
            )

        else:

            failures += 1

            print(
                f"FAIL: T{index:02} {name}: "
                f"{actual}, attendu {expected}",
                flush=True,
            )

    print(
        f"Resultats: {len(tests) - failures}/{len(tests)}"
    )

    if failures:

        raise SystemExit(1)

    print(
        "SUCCESS: 32/32 simulations IAM publication conformes"
    )


if __name__ == "__main__":

    main()
