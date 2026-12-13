resource "aws_iam_role_policy" "github_ci" {
  name = "signalo-github-ci-permissions"
  role = aws_iam_role.github_ci.name

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid    = "ReadReleaseArchives"
        Effect = "Allow"

        Action = [
          "s3:GetObjectVersion"
        ]

        Resource = "${aws_s3_bucket.ci_sources.arn}/releases/*"
      },
      {
        Sid    = "WriteValidatedDeliveries"
        Effect = "Allow"

        Action = [
          "s3:PutObject"
        ]

        Resource = [
          "${aws_s3_bucket.ci_sources.arn}/validated-deliveries/*/*.json",
          "${aws_s3_bucket.ci_sources.arn}/training-deliveries/*/*.json"
        ]

        Condition = {
          StringEquals = {
            "s3:if-none-match" = "*"
          }
        }
      },
      {
        Sid      = "AuthenticateECR"
        Effect   = "Allow"
        Action   = "ecr:GetAuthorizationToken"
        Resource = "*"
      },
      {
        Sid    = "PublishSignaloImage"
        Effect = "Allow"

        Action = [
          "ecr:BatchCheckLayerAvailability",
          "ecr:BatchGetImage",
          "ecr:InitiateLayerUpload",
          "ecr:UploadLayerPart",
          "ecr:CompleteLayerUpload",
          "ecr:PutImage",
          "ecr:DescribeImages"
        ]

        Resource = aws_ecr_repository.signalo.arn
      }
    ]
  })
}
