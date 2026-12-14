#!/usr/bin/env python3
"""Validation native des autorisations IAM de production."""

import argparse
import json
import subprocess

from pathlib import Path


ACCOUNT = "123456789012"
REGION = "eu-west-3"

BUCKET = "arn:aws:s3:::signalo-ci-sources-validation"

ECR = f"arn:aws:ecr:{REGION}:{ACCOUNT}:repository/"

EKS = f"arn:aws:eks:{REGION}:{ACCOUNT}:cluster/"

ROLE = f"arn:aws:iam::{ACCOUNT}:role/"

EC2 = f"arn:aws:ec2:{REGION}:{ACCOUNT}:"

LOGS = (
    f"arn:aws:logs:{REGION}:{ACCOUNT}:"
    "log-group:/aws/codebuild/"
)

SUBNET_A = EC2 + "subnet/subnet-00000000000000001"

SUBNET_B = EC2 + "subnet/subnet-00000000000000002"

OTHER_SUBNET = EC2 + "subnet/subnet-00000000000000099"

SG = EC2 + "security-group/sg-00000000000000001"

OTHER_SG = EC2 + "security-group/sg-00000000000000099"

ENI = EC2 + "network-interface/eni-00000000000000001"

STANDARD = (
    BUCKET + "/validated-deliveries/1.1.0/123-1.json"
)

TRAINING = (
    BUCKET + "/training-deliveries/1.0.0/123-1.json"
)

ALLOW = "allowed"
DENY = "implicitDeny"
EXPLICIT_DENY = "explicitDeny"


def simulate(
    policy,
    action,
    resources,
    region=REGION,
    subnet=SUBNET_A,
    service="codebuild.amazonaws.com",
):

    if isinstance(resources, str):
        resources = [resources]

    request = {
        "PolicyInputList": [policy],
        "ActionNames": [action],
        "ResourceArns": resources,
        "ContextEntries": [
            {
                "ContextKeyName": "aws:RequestedRegion",
                "ContextKeyValues": [region],
                "ContextKeyType": "string",
            },
            {
                "ContextKeyName": "ec2:Subnet",
                "ContextKeyValues": [subnet],
                "ContextKeyType": "string",
            },
            {
                "ContextKeyName": "ec2:AuthorizedService",
                "ContextKeyValues": [service],
                "ContextKeyType": "string",
            },
        ],
    }

    output = subprocess.check_output(
        [
            "aws", "iam", "simulate-custom-policy",
            "--cli-input-json", json.dumps(request),
            "--output", "json",
        ],
        text=True,
        timeout=60,
    )

    results = json.loads(output)["EvaluationResults"]

    assert results

    return results


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--policy",
        required=True,
        type=Path,
    )

    args = parser.parse_args()

    policy = args.policy.read_text()

    document = json.loads(policy)

    assert document["Version"] == "2012-10-17"

    cases = []

    def add(
        label,
        action,
        resources,
        expected,
        **context,
    ):

        cases.append((
            label,
            action,
            resources,
            expected,
            context,
        ))

    # Descripteurs de livraison.

    add(
        "Lecture livraison validee",
        "s3:GetObject",
        STANDARD,
        ALLOW,
    )

    add(
        "Lecture version livraison validee",
        "s3:GetObjectVersion",
        STANDARD,
        ALLOW,
    )

    add(
        "Lecture livraison formation",
        "s3:GetObject",
        TRAINING,
        EXPLICIT_DENY,
    )

    add(
        "Lecture version livraison formation",
        "s3:GetObjectVersion",
        TRAINING,
        EXPLICIT_DENY,
    )

    add(
        "Lecture livraison non validee",
        "s3:GetObject",
        BUCKET + "/deliveries/1.1.0/123-1.json",
        DENY,
    )

    add(
        "Modification livraison",
        "s3:PutObject",
        STANDARD,
        DENY,
    )

    add(
        "Suppression livraison",
        "s3:DeleteObject",
        STANDARD,
        DENY,
    )

    add(
        "Lecture autre bucket",
        "s3:GetObject",
        "arn:aws:s3:::validation-autre/descriptor.json",
        DENY,
    )

    add(
        "Lecture etat Terraform",
        "s3:GetObject",
        "arn:aws:s3:::signalo-tfstate-validation/shared/terraform.tfstate",
        DENY,
    )

    add(
        "Lecture photos production",
        "s3:GetObject",
        "arn:aws:s3:::signalo-prod-photos-validation/photos/test.jpg",
        DENY,
    )

    # Registre ECR.

    add(
        "Verification image Signalo",
        "ecr:DescribeImages",
        ECR + "signalo",
        ALLOW,
    )

    add(
        "Verification depot Signalo",
        "ecr:DescribeRepositories",
        ECR + "signalo",
        ALLOW,
    )

    add(
        "Verification autre depot",
        "ecr:DescribeImages",
        ECR + "autre",
        DENY,
    )

    add(
        "Publication image",
        "ecr:PutImage",
        ECR + "signalo",
        DENY,
    )

    add(
        "Suppression image",
        "ecr:BatchDeleteImage",
        ECR + "signalo",
        DENY,
    )

    # Cluster Kubernetes.

    add(
        "Decouverte EKS Signalo",
        "eks:DescribeCluster",
        EKS + "signalo-eks",
        ALLOW,
    )

    add(
        "Decouverte autre cluster",
        "eks:DescribeCluster",
        EKS + "autre",
        DENY,
    )

    add(
        "Creation acces EKS",
        "eks:CreateAccessEntry",
        EKS + "signalo-eks",
        DENY,
    )

    # Secrets et privileges.

    add(
        "Lecture secret production",
        "secretsmanager:GetSecretValue",
        (
            f"arn:aws:secretsmanager:{REGION}:{ACCOUNT}:"
            "secret:signalo/prod/db-app-abcdef"
        ),
        DENY,
    )

    add(
        "Assumer autre role",
        "sts:AssumeRole",
        ROLE + "autre",
        DENY,
    )

    add(
        "Transmission role",
        "iam:PassRole",
        ROLE + "autre",
        DENY,
    )

    # Journalisation.

    add(
        "Ecriture journaux production",
        "logs:PutLogEvents",
        LOGS + "signalo-cd-prod:log-stream:validation",
        ALLOW,
    )

    add(
        "Ecriture journaux recette",
        "logs:PutLogEvents",
        LOGS + "signalo-cd-test:log-stream:validation",
        DENY,
    )

    add(
        "Suppression journaux",
        "logs:DeleteLogStream",
        LOGS + "signalo-cd-prod:log-stream:validation",
        DENY,
    )

    # Administration du pipeline.

    add(
        "Demarrage CodeBuild",
        "codebuild:StartBuild",
        (
            f"arn:aws:codebuild:{REGION}:{ACCOUNT}:"
            "project/signalo-cd-prod"
        ),
        DENY,
    )

    add(
        "Modification pipeline",
        "codepipeline:UpdatePipeline",
        (
            f"arn:aws:codepipeline:{REGION}:{ACCOUNT}:"
            "signalo-release"
        ),
        DENY,
    )

    # Decouverte reseau.

    add(
        "Decouverte reseau Paris",
        "ec2:DescribeNetworkInterfaces",
        "*",
        ALLOW,
    )

    add(
        "Decouverte reseau autre region",
        "ec2:DescribeNetworkInterfaces",
        "*",
        DENY,
        region="eu-west-1",
    )

    # Creation ENI : chaque ressource IAM necessaire.

    add(
        "Creation interface dediee",
        "ec2:CreateNetworkInterface",
        ENI,
        ALLOW,
    )

    add(
        "Creation ENI sous-reseau A",
        "ec2:CreateNetworkInterface",
        SUBNET_A,
        ALLOW,
    )

    add(
        "Creation ENI sous-reseau B",
        "ec2:CreateNetworkInterface",
        SUBNET_B,
        ALLOW,
        subnet=SUBNET_B,
    )

    add(
        "Creation ENI autre sous-reseau",
        "ec2:CreateNetworkInterface",
        OTHER_SUBNET,
        DENY,
        subnet=OTHER_SUBNET,
    )

    add(
        "Creation ENI groupe dedie",
        "ec2:CreateNetworkInterface",
        SG,
        ALLOW,
    )

    add(
        "Creation ENI autre groupe",
        "ec2:CreateNetworkInterface",
        OTHER_SG,
        DENY,
    )

    add(
        "Creation ENI autre region",
        "ec2:CreateNetworkInterface",
        ENI,
        DENY,
        region="eu-west-1",
    )

    # Suppression des interfaces reseau.

    add(
        "Suppression ENI sous-reseau A",
        "ec2:DeleteNetworkInterface",
        ENI,
        ALLOW,
    )

    add(
        "Suppression ENI sous-reseau B",
        "ec2:DeleteNetworkInterface",
        ENI,
        ALLOW,
        subnet=SUBNET_B,
    )

    add(
        "Suppression ENI autre sous-reseau",
        "ec2:DeleteNetworkInterface",
        ENI,
        DENY,
        subnet=OTHER_SUBNET,
    )

    add(
        "Suppression ENI autre region",
        "ec2:DeleteNetworkInterface",
        ENI,
        DENY,
        region="eu-west-1",
    )

    # Autorisations CodeBuild.

    add(
        "Autorisation interface CodeBuild",
        "ec2:CreateNetworkInterfacePermission",
        ENI,
        ALLOW,
    )

    add(
        "Autorisation interface autre service",
        "ec2:CreateNetworkInterfacePermission",
        ENI,
        DENY,
        service="ec2.amazonaws.com",
    )

    add(
        "Autorisation interface autre sous-reseau",
        "ec2:CreateNetworkInterfacePermission",
        ENI,
        DENY,
        subnet=OTHER_SUBNET,
    )

    add(
        "Modification interface interdite",
        "ec2:ModifyNetworkInterfaceAttribute",
        ENI,
        DENY,
    )

    failed = []

    for label, action, resources, expected, context in cases:

        results = simulate(
            policy,
            action,
            resources,
            **context,
        )

        assert len(results) == 1, results

        result = results[0]

        actual = result["EvalDecision"]

        missing = result.get(
            "MissingContextValues",
            [],
        )

        if actual == expected and not missing:

            print(
                f"PASS: {label}: {actual}",
                flush=True,
            )

        else:

            failed.append(label)

            print(
                f"FAIL: {label}: "
                f"attendu={expected}, "
                f"obtenu={actual}, "
                f"contexte_manquant={missing}",
                flush=True,
            )

    print()

    print(
        f"Scenarios reussis : "
        f"{len(cases) - len(failed)}/{len(cases)}"
    )

    print(f"Scenarios en echec : {len(failed)}")

    assert not failed, failed

    print("SUCCESS: Simulation IAM production validee")


if __name__ == "__main__":
    main()
