data "aws_caller_identity" "cd" {
  count = var.enable_cd ? 1 : 0
}

# Role de service du pipeline CD de recette.
resource "aws_iam_role" "codebuild_cd" {
  count = var.enable_cd ? 1 : 0

  name = local.cd_role_name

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
            "aws:SourceAccount" = data.aws_caller_identity.cd[0].account_id
          }

          ArnEquals = {
            "aws:SourceArn" = "arn:aws:codebuild:${local.cd_region}:${data.aws_caller_identity.cd[0].account_id}:project/${local.cd_project_name}"
          }
        }
      }
    ]
  })

  tags = {
    Name        = local.cd_role_name
    Environment = "test"
  }
}
