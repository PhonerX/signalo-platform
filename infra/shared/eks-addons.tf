# Agent EKS Pod Identity — D-10
resource "aws_eks_addon" "pod_identity" {
  count = var.enable_eks ? 1 : 0

  cluster_name  = aws_eks_cluster.main[0].name
  addon_name    = "eks-pod-identity-agent"
  addon_version = "v1.4.1-eksbuild.3"

  resolve_conflicts_on_create = "NONE"
  resolve_conflicts_on_update = "OVERWRITE"

  depends_on = [
    aws_vpc_endpoint.eks_auth,
    aws_iam_role_policy_attachment.eks_nodes
  ]
}

# Reseau des pods et NetworkPolicies — D-12
resource "aws_eks_addon" "vpc_cni" {
  count = var.enable_eks ? 1 : 0

  cluster_name  = aws_eks_cluster.main[0].name
  addon_name    = "vpc-cni"
  addon_version = "v1.22.4-eksbuild.14"

  configuration_values = jsonencode({
    enableNetworkPolicy = "true"
  })

  pod_identity_association {
    role_arn        = aws_iam_role.eks_cni[0].arn
    service_account = "aws-node"
  }

  resolve_conflicts_on_create = "NONE"
  resolve_conflicts_on_update = "OVERWRITE"

  depends_on = [
    aws_eks_addon.pod_identity,
    aws_iam_role_policy_attachment.eks_cni
  ]
}

# Reseau des services Kubernetes
resource "aws_eks_addon" "kube_proxy" {
  count = var.enable_eks ? 1 : 0

  cluster_name  = aws_eks_cluster.main[0].name
  addon_name    = "kube-proxy"
  addon_version = "v1.36.0-eksbuild.65"

  resolve_conflicts_on_create = "NONE"
  resolve_conflicts_on_update = "OVERWRITE"
}

# Resolution DNS interne Kubernetes
resource "aws_eks_addon" "coredns" {
  count = var.enable_eks ? 1 : 0

  cluster_name  = aws_eks_cluster.main[0].name
  addon_name    = "coredns"
  addon_version = "v1.14.7-eksbuild.35"

  resolve_conflicts_on_create = "NONE"
  resolve_conflicts_on_update = "OVERWRITE"

  depends_on = [
    aws_eks_node_group.main
  ]
}
