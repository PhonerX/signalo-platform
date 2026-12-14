# Permissions minimales de livraison de production.
# Les autorisations relatives aux artefacts CodePipeline
# seront completees lors de la configuration du pipeline.

resource "aws_iam_role_policy" "codebuild_cd_prod" {
  count = var.enable_cd_prod ? 1 : 0

  name = "signalo-cd-prod-permissions"
  role = aws_iam_role.codebuild_cd_prod[0].name

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid    = "ReadValidatedDeliveryDescriptors"
        Effect = "Allow"

        Action = [
          "s3:GetObject",
          "s3:GetObjectVersion"
        ]

        Resource = "${aws_s3_bucket.ci_sources.arn}/validated-deliveries/*/*.json"
      },
      {
        Sid    = "DenyTrainingDeliveryDescriptors"
        Effect = "Deny"

        Action = [
          "s3:GetObject",
          "s3:GetObjectVersion"
        ]

        Resource = "${aws_s3_bucket.ci_sources.arn}/training-deliveries/*"
      },
      {
        Sid    = "VerifyApplicationImages"
        Effect = "Allow"

        Action = [
          "ecr:DescribeRepositories",
          "ecr:DescribeImages"
        ]

        Resource = aws_ecr_repository.signalo.arn
      },
      {
        Sid    = "DiscoverEksCluster"
        Effect = "Allow"

        Action = [
          "eks:DescribeCluster"
        ]

        Resource = aws_eks_cluster.main[0].arn
      },
      {
        Sid    = "DiscoverBuildNetworkConfiguration"
        Effect = "Allow"

        Action = [
          "ec2:DescribeNetworkInterfaces",
          "ec2:DescribeDhcpOptions",
          "ec2:DescribeSubnets",
          "ec2:DescribeSecurityGroups",
          "ec2:DescribeVpcs"
        ]

        Resource = "*"

        Condition = {
          StringEquals = {
            "aws:RequestedRegion" = local.cd_prod_region
          }
        }
      },
      {
        Sid    = "CreateBuildNetworkInterfaces"
        Effect = "Allow"

        Action = [
          "ec2:CreateNetworkInterface"
        ]

        Resource = concat(
          [
            "arn:aws:ec2:${local.cd_prod_region}:${data.aws_caller_identity.cd_prod[0].account_id}:network-interface/*",
            aws_security_group.codebuild_cd_prod[0].arn
          ],
          [
            for subnet in values(aws_subnet.codebuild_cd_prod) :
            subnet.arn
          ]
        )

        Condition = {
          StringEquals = {
            "aws:RequestedRegion" = local.cd_prod_region
          }
        }
      },
      {
        Sid    = "DeleteBuildNetworkInterfaces"
        Effect = "Allow"

        Action = [
          "ec2:DeleteNetworkInterface"
        ]

        Resource = "arn:aws:ec2:${local.cd_prod_region}:${data.aws_caller_identity.cd_prod[0].account_id}:network-interface/*"

        Condition = {
          StringEquals = {
            "aws:RequestedRegion" = local.cd_prod_region
          }

          ArnEquals = {
            "ec2:Subnet" = [
              for subnet in values(aws_subnet.codebuild_cd_prod) :
              subnet.arn
            ]
          }
        }
      },
      {
        Sid    = "AuthorizeBuildNetworkInterfaces"
        Effect = "Allow"

        Action = [
          "ec2:CreateNetworkInterfacePermission"
        ]

        Resource = "arn:aws:ec2:${local.cd_prod_region}:${data.aws_caller_identity.cd_prod[0].account_id}:network-interface/*"

        Condition = {
          StringEquals = {
            "ec2:AuthorizedService" = "codebuild.amazonaws.com"
          }

          ArnEquals = {
            "ec2:Subnet" = [
              for subnet in values(aws_subnet.codebuild_cd_prod) :
              subnet.arn
            ]
          }
        }
      },
      {
        Sid    = "WriteProductionDeploymentLogs"
        Effect = "Allow"

        Action = [
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]

        Resource = "arn:aws:logs:${local.cd_prod_region}:${data.aws_caller_identity.cd_prod[0].account_id}:log-group:/aws/codebuild/${local.cd_prod_project_name}:log-stream:*"
      }
    ]
  })
}
