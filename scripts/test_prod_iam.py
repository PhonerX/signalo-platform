import re
import unittest

from pathlib import Path

import hcl2
import yaml


ROOT = Path(__file__).resolve().parents[1]

SHARED = ROOT / "infra/shared"


def source(filename):

    return (SHARED / filename).read_text()


def load(filename):

    with (SHARED / filename).open() as handle:

        return hcl2.load(handle)


def resource(filename, kind, name):

    document = load(filename)

    matches = [
        block[kind][name]
        for block in document.get("resource", [])
        if kind in block and name in block[kind]
    ]

    if len(matches) != 1:

        raise ValueError(
            f"Ressource Terraform inattendue: {kind}.{name}"
        )

    return matches[0]


def statement(source_text, sid):

    pattern = (
        r'Sid\s*=\s*"'
        + re.escape(sid)
        + r'"\s*\n'
    )

    matches = list(
        re.finditer(pattern, source_text)
    )

    if len(matches) != 1:

        raise ValueError(
            f"Instruction IAM inattendue: {sid}"
        )

    start = matches[0].end()

    following = re.search(
        r'\n\s*Sid\s*=',
        source_text[start:],
    )

    if following:

        return source_text[
            start:start + following.start()
        ]

    return source_text[start:]


def actions(statement_text):

    match = re.search(
        r'Action\s*=\s*\[(.*?)\]',
        statement_text,
        re.DOTALL,
    )

    if not match:

        raise ValueError(
            "Liste des actions IAM absente"
        )

    return set(
        re.findall(
            r'"([^"]+)"',
            match.group(1),
        )
    )


class ProductionIAMTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.policy = source(
            "iam-cd-prod-permissions.tf"
        )

        cls.trust = source(
            "iam-cd-prod.tf"
        )

        cls.security = source(
            "cd-prod-security.tf"
        )

        cls.access = source(
            "cd-prod-eks-access.tf"
        )

    def policy_statement(self, name):

        return statement(
            self.policy,
            name,
        )

    def test_activation_desactivee_par_defaut(self):

        document = load(
            "cd-prod-variables.tf"
        )

        variable = next(
            item["enable_cd_prod"]
            for item in document["variable"]
            if "enable_cd_prod" in item
        )

        self.assertIs(
            variable["default"],
            False,
        )

        self.assertEqual(
            variable["type"],
            "bool",
        )

    def test_activation_exige_eks(self):

        self.assertRegex(
            source("cd-prod-variables.tf"),
            r"condition\s*=\s*!var\.enable_cd_prod\s*\|\|\s*var\.enable_eks",
        )

    def test_identite_distincte(self):

        variables = source(
            "cd-prod-variables.tf"
        )

        self.assertRegex(
            variables,
            r'cd_prod_role_name\s*=\s*"signalo-codebuild-cd-prod"',
        )

        self.assertRegex(
            variables,
            r'cd_prod_project_name\s*=\s*"signalo-cd-prod"',
        )

        self.assertRegex(
            variables,
            r'cd_prod_region\s*=\s*"eu-west-3"',
        )

    def test_role_iam_conditionnel(self):

        role = resource(
            "iam-cd-prod.tf",
            "aws_iam_role",
            "codebuild_cd_prod",
        )

        self.assertEqual(
            role["count"],
            "${var.enable_cd_prod ? 1 : 0}",
        )

        self.assertEqual(
            role["name"],
            "${local.cd_prod_role_name}",
        )

    def test_confiance_codebuild(self):

        self.assertEqual(
            re.findall(
                r'Service\s*=\s*"([^"]+)"',
                self.trust,
            ),
            ["codebuild.amazonaws.com"],
        )

        self.assertEqual(
            re.findall(
                r'Action\s*=\s*"([^"]+)"',
                self.trust,
            ),
            ["sts:AssumeRole"],
        )

    def test_confiance_compte_aws(self):

        self.assertRegex(
            self.trust,
            r'"aws:SourceAccount"\s*=\s*data\.aws_caller_identity\.cd_prod\[0\]\.account_id',
        )

    def test_confiance_projet_exact(self):

        expected = (
            '"aws:SourceArn" = '
            '"arn:aws:codebuild:'
            '${local.cd_prod_region}:'
            '${data.aws_caller_identity.cd_prod[0].account_id}:'
            'project/${local.cd_prod_project_name}"'
        )

        self.assertIn(
            expected,
            self.trust,
        )

        self.assertNotIn(
            "project/*",
            self.trust,
        )

    def test_inventaire_instructions(self):

        names = re.findall(
            r'Sid\s*=\s*"([^"]+)"',
            self.policy,
        )

        self.assertEqual(
            len(names),
            9,
        )

        self.assertEqual(
            set(names),
            {
                "ReadValidatedDeliveryDescriptors",
                "DenyTrainingDeliveryDescriptors",
                "VerifyApplicationImages",
                "DiscoverEksCluster",
                "DiscoverBuildNetworkConfiguration",
                "CreateBuildNetworkInterfaces",
                "DeleteBuildNetworkInterfaces",
                "AuthorizeBuildNetworkInterfaces",
                "WriteProductionDeploymentLogs",
            },
        )

    def test_attachement_politique(self):

        policy = resource(
            "iam-cd-prod-permissions.tf",
            "aws_iam_role_policy",
            "codebuild_cd_prod",
        )

        self.assertEqual(
            policy["role"],
            "${aws_iam_role.codebuild_cd_prod[0].name}",
        )

        self.assertEqual(
            policy["count"],
            "${var.enable_cd_prod ? 1 : 0}",
        )

    def test_lecture_livraisons_validees(self):

        item = self.policy_statement(
            "ReadValidatedDeliveryDescriptors"
        )

        self.assertEqual(
            actions(item),
            {
                "s3:GetObject",
                "s3:GetObjectVersion",
            },
        )

        self.assertRegex(
            item,
            r'Effect\s*=\s*"Allow"',
        )

        self.assertIn(
            "${aws_s3_bucket.ci_sources.arn}/validated-deliveries/*/*.json",
            item,
        )

        self.assertNotIn(
            "training-deliveries",
            item,
        )

    def test_refus_explicite_livraisons_formation(self):

        item = self.policy_statement(
            "DenyTrainingDeliveryDescriptors"
        )

        self.assertRegex(
            item,
            r'Effect\s*=\s*"Deny"',
        )

        self.assertEqual(
            actions(item),
            {
                "s3:GetObject",
                "s3:GetObjectVersion",
            },
        )

        self.assertIn(
            "${aws_s3_bucket.ci_sources.arn}/training-deliveries/*",
            item,
        )

    def test_verification_ecr(self):

        item = self.policy_statement(
            "VerifyApplicationImages"
        )

        self.assertEqual(
            actions(item),
            {
                "ecr:DescribeRepositories",
                "ecr:DescribeImages",
            },
        )

        self.assertRegex(
            item,
            r'Resource\s*=\s*aws_ecr_repository\.signalo\.arn',
        )

    def test_decouverte_eks(self):

        item = self.policy_statement(
            "DiscoverEksCluster"
        )

        self.assertEqual(
            actions(item),
            {"eks:DescribeCluster"},
        )

        self.assertRegex(
            item,
            r'Resource\s*=\s*aws_eks_cluster\.main\[0\]\.arn',
        )

    def test_decouverte_reseau(self):

        item = self.policy_statement(
            "DiscoverBuildNetworkConfiguration"
        )

        self.assertEqual(
            actions(item),
            {
                "ec2:DescribeNetworkInterfaces",
                "ec2:DescribeDhcpOptions",
                "ec2:DescribeSubnets",
                "ec2:DescribeSecurityGroups",
                "ec2:DescribeVpcs",
            },
        )

        self.assertRegex(
            item,
            r'Resource\s*=\s*"\*"',
        )

        self.assertIn(
            '"aws:RequestedRegion" = local.cd_prod_region',
            item,
        )

    def test_creation_interfaces_reseau(self):

        item = self.policy_statement(
            "CreateBuildNetworkInterfaces"
        )

        self.assertEqual(
            actions(item),
            {"ec2:CreateNetworkInterface"},
        )

        self.assertIn(
            "aws_security_group.codebuild_cd_prod[0].arn",
            item,
        )

        self.assertIn(
            "for subnet in values(aws_subnet.codebuild_cd_prod)",
            item,
        )

        self.assertIn(
            "subnet.arn",
            item,
        )

        self.assertIn(
            ":network-interface/*",
            item,
        )

        self.assertNotRegex(
            item,
            r'Resource\s*=\s*"\*"',
        )

    def test_suppression_interfaces_reseau(self):

        item = self.policy_statement(
            "DeleteBuildNetworkInterfaces"
        )

        self.assertEqual(
            actions(item),
            {"ec2:DeleteNetworkInterface"},
        )

        self.assertIn(
            ":network-interface/*",
            item,
        )

        self.assertIn(
            '"ec2:Subnet"',
            item,
        )

        self.assertIn(
            "for subnet in values(aws_subnet.codebuild_cd_prod)",
            item,
        )

        self.assertIn(
            "ArnEquals",
            item,
        )

        self.assertNotRegex(
            item,
            r'Resource\s*=\s*"\*"',
        )

    def test_autorisation_interfaces_codebuild(self):

        item = self.policy_statement(
            "AuthorizeBuildNetworkInterfaces"
        )

        self.assertEqual(
            actions(item),
            {"ec2:CreateNetworkInterfacePermission"},
        )

        self.assertRegex(
            item,
            r'"ec2:AuthorizedService"\s*=\s*"codebuild.amazonaws.com"',
        )

        self.assertIn(
            '"ec2:Subnet"',
            item,
        )

        self.assertIn(
            "for subnet in values(aws_subnet.codebuild_cd_prod)",
            item,
        )

    def test_journalisation_production(self):

        item = self.policy_statement(
            "WriteProductionDeploymentLogs"
        )

        self.assertEqual(
            actions(item),
            {
                "logs:CreateLogStream",
                "logs:PutLogEvents",
            },
        )

        self.assertIn(
            ":log-group:/aws/codebuild/${local.cd_prod_project_name}:log-stream:*",
            item,
        )

    def test_retention_journaux(self):

        group = resource(
            "cd-prod-logs.tf",
            "aws_cloudwatch_log_group",
            "codebuild_cd_prod",
        )

        self.assertEqual(
            group["retention_in_days"],
            90,
        )

        self.assertNotIn(
            "count",
            group,
        )

        self.assertNotIn(
            "for_each",
            group,
        )

    def test_absence_actions_generiques(self):

        names = re.findall(
            r'Sid\s*=\s*"([^"]+)"',
            self.policy,
        )

        for name in names:

            for action in actions(
                self.policy_statement(name)
            ):

                self.assertNotIn(
                    "*",
                    action,
                )

    def test_ressource_generique_unique(self):

        matches = re.findall(
            r'Resource\s*=\s*"\*"',
            self.policy,
        )

        self.assertEqual(
            len(matches),
            1,
        )

        self.assertRegex(
            self.policy_statement(
                "DiscoverBuildNetworkConfiguration"
            ),
            r'Resource\s*=\s*"\*"',
        )

    def test_absence_acces_secrets(self):

        self.assertNotIn(
            "secretsmanager:",
            self.policy,
        )

        self.assertNotIn(
            "ssm:GetParameter",
            self.policy,
        )

    def test_absence_escalade_iam(self):

        self.assertNotIn(
            '"iam:',
            self.policy,
        )

        self.assertNotIn(
            "sts:AssumeRole",
            self.policy,
        )

    def test_absence_administration_infrastructure(self):

        for forbidden in (
            "ec2:RunInstances",
            "ec2:TerminateInstances",
            "ec2:ModifyNetworkInterfaceAttribute",
            "ec2:AttachNetworkInterface",
            "ec2:DetachNetworkInterface",
            "eks:UpdateClusterConfig",
            "eks:CreateAccessEntry",
            "eks:AssociateAccessPolicy",
            "rds:",
            "elasticache:",
        ):

            self.assertNotIn(
                forbidden,
                self.policy,
            )

    def test_absence_publication_image(self):

        for forbidden in (
            "ecr:PutImage",
            "ecr:BatchDeleteImage",
            "ecr:InitiateLayerUpload",
            "ecr:UploadLayerPart",
            "ecr:CompleteLayerUpload",
        ):

            self.assertNotIn(
                forbidden,
                self.policy,
            )

    def test_absence_modification_pipeline(self):

        self.assertNotIn(
            "codepipeline:",
            self.policy,
        )

        self.assertNotIn(
            "codebuild:",
            self.policy,
        )

    def test_absence_ecriture_s3(self):

        for forbidden in (
            "s3:PutObject",
            "s3:DeleteObject",
            "s3:DeleteObjectVersion",
            "s3:PutBucketPolicy",
        ):

            self.assertNotIn(
                forbidden,
                self.policy,
            )

    def test_absence_acces_state_et_photos(self):

        self.assertNotIn(
            "tfstate",
            self.policy,
        )

        self.assertNotIn(
            "photos",
            self.policy,
        )

    def test_entree_eks(self):

        entry = resource(
            "cd-prod-eks-access.tf",
            "aws_eks_access_entry",
            "codebuild_cd_prod",
        )

        self.assertEqual(
            entry["principal_arn"],
            "${aws_iam_role.codebuild_cd_prod[0].arn}",
        )

        self.assertEqual(
            entry["cluster_name"],
            "${aws_eks_cluster.main[0].name}",
        )

        self.assertEqual(
            entry["type"],
            "STANDARD",
        )

        self.assertEqual(
            entry["kubernetes_groups"],
            ["signalo-deploy-prod"],
        )

    def test_absence_politique_admin_eks(self):

        self.assertNotIn(
            "aws_eks_access_policy_association",
            self.access,
        )

        self.assertNotIn(
            "AmazonEKSClusterAdminPolicy",
            self.access,
        )

    def test_correspondance_rbac(self):

        documents = yaml.safe_load_all(
            (
                ROOT / "k8s/platform/rbac-prod.yaml"
            ).read_text()
        )

        binding = next(
            item for item in documents
            if item["kind"] == "RoleBinding"
        )

        self.assertEqual(
            binding["metadata"]["namespace"],
            "prod",
        )

        self.assertEqual(
            binding["subjects"],
            [{
                "kind": "Group",
                "name": "signalo-deploy-prod",
                "apiGroup": "rbac.authorization.k8s.io",
            }],
        )

    def test_groupe_securite_dedie(self):

        group = resource(
            "cd-prod-security.tf",
            "aws_security_group",
            "codebuild_cd_prod",
        )

        self.assertEqual(
            group["name"],
            "${local.cd_prod_project_name}",
        )

        self.assertEqual(
            group["vpc_id"],
            "${aws_vpc.main.id}",
        )

    def test_sortie_https(self):

        filename = "cd-prod-security.tf"

        content = source(filename)

        self.assertNotIn("0.0.0.0/0", content)
        self.assertNotIn("::/0", content)

        expected = {
            "codebuild_prod_eks":
                "aws_eks_cluster.main[0].vpc_config[0].cluster_security_group_id",
            "codebuild_prod_s3":
                "aws_vpc_endpoint.s3.prefix_list_id",
            "codebuild_prod_aws_apis":
                "aws_security_group.cd_prod_endpoints[0].id",
        }

        for name, destination in expected.items():

            with self.subTest(destination=name):

                rule = resource(
                    filename,
                    "aws_vpc_security_group_egress_rule",
                    name,
                )

                self.assertEqual(rule["ip_protocol"], "tcp")
                self.assertEqual(rule["from_port"], 443)
                self.assertEqual(rule["to_port"], 443)

                field = (
                    "prefix_list_id"
                    if name == "codebuild_prod_s3"
                    else "referenced_security_group_id"
                )

                self.assertIn(destination, str(rule[field]))

                self.assertNotIn("cidr_ipv4", rule)
                self.assertNotIn("cidr_ipv6", rule)

        self.assertEqual(
            content.count(
                'resource "aws_vpc_security_group_egress_rule"'
            ),
            3,
        )

    def test_acces_api_eks_privee(self):

        rule = resource(
            "cd-prod-security.tf",
            "aws_vpc_security_group_ingress_rule",
            "eks_cd_prod_api",
        )

        self.assertEqual(
            rule["referenced_security_group_id"],
            "${aws_security_group.codebuild_cd_prod[0].id}",
        )

        self.assertEqual(
            rule["security_group_id"],
            "${aws_eks_cluster.main[0].vpc_config[0].cluster_security_group_id}",
        )

        self.assertEqual(
            rule["from_port"],
            443,
        )

        self.assertEqual(
            rule["to_port"],
            443,
        )

        self.assertEqual(
            rule["ip_protocol"],
            "tcp",
        )

        self.assertNotIn(
            "cidr_ipv4",
            rule,
        )


if __name__ == "__main__":

    unittest.main()
