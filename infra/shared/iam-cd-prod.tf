# Identite AWS dediee a la livraison de production.

data "aws_caller_identity" "cd_prod" {
  count = var.enable_cd_prod ? 1 : 0
}

resource "aws_iam_role" "codebuild_cd_prod" {
  count = var.enable_cd_prod ? 1 : 0

  name = local.cd_prod_role_name

  assume_role_policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Effect = "Allow"

        Principal = {
          Service = "codebuild.amazonaws.com"
        }

        Action = "sts:AssumeRole"

        Condition = {
          StringEquals = {
            "aws:SourceAccount" = data.aws_caller_identity.cd_prod[0].account_id
          }

          ArnEquals = {
            "aws:SourceArn" = "arn:aws:codebuild:${local.cd_prod_region}:${data.aws_caller_identity.cd_prod[0].account_id}:project/${local.cd_prod_project_name}"
          }
        }
      }
    ]
  })

  tags = {
    Name        = local.cd_prod_role_name
    Environment = "prod"
    Purpose     = "Production deployment"
  }
}

output "cd_prod_role_arn" {
  description = "ARN du role CodeBuild de production"
  value       = var.enable_cd_prod ? aws_iam_role.codebuild_cd_prod[0].arn : null
}
