# Permissions de synchronisation administrative — D-11
resource "aws_iam_policy" "secret_sync" {
  name        = "signalo-${var.environment}-secret-sync"
  description = "Synchronisation administrative des secrets Signalo"

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [{
      Sid    = "ReadApplicationSecrets"
      Effect = "Allow"

      Action = [
        "secretsmanager:GetSecretValue",
        "secretsmanager:DescribeSecret"
      ]

      Resource = [
        aws_secretsmanager_secret.postgres_application.arn,
        aws_secretsmanager_secret.postgres_migration.arn,
        aws_secretsmanager_secret.redis.arn,
        aws_secretsmanager_secret.agent_password.arn
      ]
    }]
  })
}
