resource "aws_iam_role_policy" "codebuild_cd" {
  count = var.enable_cd ? 1 : 0

  name = "signalo-cd-test-permissions"
  role = aws_iam_role.codebuild_cd[0].name

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid    = "ReadDeliveryDescriptors"
        Effect = "Allow"

        Action = [
          "s3:GetObject",
          "s3:GetObjectVersion"
        ]

        Resource = [
          "${aws_s3_bucket.ci_sources.arn}/validated-deliveries/*/*.json",
          "${aws_s3_bucket.ci_sources.arn}/training-deliveries/*/*.json"
        ]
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
        Sid    = "ManageBuildNetworkInterfaces"
        Effect = "Allow"

        Action = [
          "ec2:CreateNetworkInterface",
          "ec2:DeleteNetworkInterface",
          "ec2:DescribeNetworkInterfaces",
          "ec2:DescribeDhcpOptions",
          "ec2:DescribeSubnets",
          "ec2:DescribeSecurityGroups",
          "ec2:DescribeVpcs"
        ]

        Resource = "*"

        Condition = {
          StringEquals = {
            "aws:RequestedRegion" = local.cd_region
          }
        }
      },
      {
        Sid    = "AuthorizeBuildNetworkInterfaces"
        Effect = "Allow"

        Action = [
          "ec2:CreateNetworkInterfacePermission"
        ]

        Resource = "arn:aws:ec2:${local.cd_region}:${data.aws_caller_identity.cd[0].account_id}:network-interface/*"

        Condition = {
          StringEquals = {
            "ec2:AuthorizedService" = "codebuild.amazonaws.com"
          }

          ArnEquals = {
            "ec2:Subnet" = [
              for subnet in values(aws_subnet.app) :
              subnet.arn
            ]
          }
        }
      },
      {
        Sid    = "WriteDeploymentLogs"
        Effect = "Allow"

        Action = [
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]

        Resource = "arn:aws:logs:${local.cd_region}:${data.aws_caller_identity.cd[0].account_id}:log-group:/aws/codebuild/${local.cd_project_name}:log-stream:*"
      }
    ]
  })
}
