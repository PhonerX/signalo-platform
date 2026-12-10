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

# D-11 : verification de l'identite administrative
resource "terraform_data" "secret_sync_validation" {
  lifecycle {
    precondition {
      condition = (
        var.eks_workload_identity == null ||
        var.secret_sync_principal_arn != null
      )

      error_message = "Une identite administrative de synchronisation est requise lorsque EKS est active."
    }
  }
}
