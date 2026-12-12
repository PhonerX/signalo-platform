resource "aws_iam_openid_connect_provider" "github" {
  url = "https://token.actions.githubusercontent.com"

  client_id_list = [
    "sts.amazonaws.com"
  ]

  tags = {
    Name = "signalo-github-oidc"
  }
}

resource "aws_iam_role" "github_ci" {
  name                 = "signalo-github-ci"
  description          = "Role CI GitHub Actions Signalo"
  max_session_duration = 3600

  assume_role_policy = jsonencode({
    Version = "2012-10-17"

    Statement = [{
      Effect = "Allow"

      Principal = {
        Federated = aws_iam_openid_connect_provider.github.arn
      }

      Action = "sts:AssumeRoleWithWebIdentity"

      Condition = {
        StringEquals = {
          "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
          "token.actions.githubusercontent.com:sub" = "repo:PhonerX@75204912/signalo-platform@1486064699:ref:refs/heads/main"
        }
      }
    }]
  })

  tags = {
    Name    = "signalo-github-ci"
    Purpose = "Continuous integration"
  }
}

output "github_ci_role_arn" {
  description = "ARN du role CI GitHub Actions"
  value       = aws_iam_role.github_ci.arn
}
