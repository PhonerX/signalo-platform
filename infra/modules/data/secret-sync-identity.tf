locals {
  enable_secret_sync_identity = (
    var.eks_workload_identity != null &&
    var.secret_sync_principal_arn != null
  )
}

resource "aws_iam_role" "secret_sync" {
  count = local.enable_secret_sync_identity ? 1 : 0

  name                 = "signalo-${var.environment}-secret-sync"
  max_session_duration = 3600

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        AWS = var.secret_sync_principal_arn
      }
      Action = "sts:AssumeRole"
    }]
  })
}

resource "aws_eks_access_entry" "secret_sync" {
  count = local.enable_secret_sync_identity ? 1 : 0

  cluster_name      = var.eks_workload_identity.name
  principal_arn     = aws_iam_role.secret_sync[0].arn
  type              = "STANDARD"
  kubernetes_groups = ["signalo-secret-sync-${var.environment}"]
}

# D-11 : association de la politique de synchronisation
resource "aws_iam_role_policy_attachment" "secret_sync" {
  count = local.enable_secret_sync_identity ? 1 : 0

  role       = aws_iam_role.secret_sync[0].name
  policy_arn = aws_iam_policy.secret_sync.arn
}
