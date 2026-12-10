# Identites applicatives EKS — D-10
locals {
  workload_identities = var.eks_workload_identity == null ? {} : {
    web    = "signalo-web"
    worker = "signalo-worker"
  }
}

resource "aws_iam_role" "workload" {
  for_each = local.workload_identities

  name = "signalo-${var.environment}-${each.key}"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"

    Statement = [{
      Effect = "Allow"

      Principal = {
        Service = "pods.eks.amazonaws.com"
      }

      Action = [
        "sts:AssumeRole",
        "sts:TagSession"
      ]

      Condition = {
        StringEquals = {
          "aws:RequestTag/eks-cluster-arn"            = var.eks_workload_identity.arn
          "aws:RequestTag/kubernetes-namespace"       = var.environment
          "aws:RequestTag/kubernetes-service-account" = each.value
        }
      }
    }]
  })
}

resource "aws_iam_role_policy_attachment" "workload" {
  for_each = local.workload_identities

  role = aws_iam_role.workload[each.key].name

  policy_arn = each.key == "web" ? (
    aws_iam_policy.photos_web.arn
    ) : (
    aws_iam_policy.photos_worker.arn
  )
}

resource "aws_eks_pod_identity_association" "workload" {
  for_each = local.workload_identities

  cluster_name    = var.eks_workload_identity.name
  namespace       = var.environment
  service_account = each.value
  role_arn        = aws_iam_role.workload[each.key].arn

  depends_on = [
    aws_iam_role_policy_attachment.workload
  ]
}

# Empêcher un deploiement incomplet des identites applicatives
resource "terraform_data" "workload_identity_validation" {
  lifecycle {
    precondition {
      condition = (
        var.eks_workload_identity != null ||
        var.allow_data_without_eks
      )

      error_message = "Le cluster EKS est requis pour les identites applicatives."
    }
  }
}
