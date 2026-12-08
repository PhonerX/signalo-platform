# Journalisation du plan de controle — D-16
resource "aws_cloudwatch_log_group" "eks" {
  count = var.enable_eks ? 1 : 0

  name              = "/aws/eks/${local.eks_cluster_name}/cluster"
  retention_in_days = 90
}

# Cluster EKS partage — D-01, D-12
resource "aws_eks_cluster" "main" {
  count = var.enable_eks ? 1 : 0

  name     = local.eks_cluster_name
  version  = local.eks_version
  role_arn = aws_iam_role.eks_cluster[0].arn

  bootstrap_self_managed_addons = false

  enabled_cluster_log_types = [
    "audit",
    "authenticator"
  ]

  vpc_config {
    subnet_ids              = values(aws_subnet.app)[*].id
    endpoint_private_access = true
    endpoint_public_access  = false
  }

  access_config {
    authentication_mode                         = "API"
    bootstrap_cluster_creator_admin_permissions = false
  }

  upgrade_policy {
    support_type = "STANDARD"
  }

  depends_on = [
    aws_iam_role_policy_attachment.eks_cluster,
    aws_cloudwatch_log_group.eks
  ]

  tags = {
    Name = local.eks_cluster_name
  }
}

# Acces explicite de l'administrateur
resource "aws_eks_access_entry" "admin" {
  count = var.enable_eks ? 1 : 0

  cluster_name  = aws_eks_cluster.main[0].name
  principal_arn = var.eks_admin_principal_arn
  type          = "STANDARD"
}

resource "aws_eks_access_policy_association" "admin" {
  count = var.enable_eks ? 1 : 0

  cluster_name  = aws_eks_cluster.main[0].name
  principal_arn = aws_eks_access_entry.admin[0].principal_arn
  policy_arn    = "arn:aws:eks::aws:cluster-access-policy/AmazonEKSClusterAdminPolicy"

  access_scope {
    type = "cluster"
  }
}

# Acces CloudShell VPC vers l'API Kubernetes privee
resource "aws_vpc_security_group_ingress_rule" "eks_admin_api" {
  count = var.enable_eks ? 1 : 0

  security_group_id            = aws_eks_cluster.main[0].vpc_config[0].cluster_security_group_id
  referenced_security_group_id = aws_security_group.role["admin"].id
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
}

# Sortie HTTPS de l'environnement CloudShell VPC
resource "aws_vpc_security_group_egress_rule" "admin_https" {
  count = var.enable_eks ? 1 : 0

  security_group_id = aws_security_group.role["admin"].id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
}
