# Endpoint prive EKS Auth — D-10
resource "aws_vpc_endpoint" "eks_auth" {
  count = var.enable_eks ? 1 : 0

  vpc_id              = aws_vpc.main.id
  service_name        = "com.amazonaws.eu-west-3.eks-auth"
  vpc_endpoint_type   = "Interface"
  private_dns_enabled = true

  subnet_ids = values(aws_subnet.app)[*].id
  security_group_ids = [
    aws_security_group.role["endpoint"].id
  ]

  tags = {
    Name = "signalo-eks-auth-endpoint"
  }
}

# Acces des noeuds a l'API Kubernetes privee
resource "aws_vpc_security_group_ingress_rule" "eks_nodes_api" {
  count = var.enable_eks ? 1 : 0

  security_group_id            = aws_eks_cluster.main[0].vpc_config[0].cluster_security_group_id
  referenced_security_group_id = aws_security_group.role["nodes"].id
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
}

# Communications du plan de controle vers les noeuds
resource "aws_vpc_security_group_ingress_rule" "nodes_control_plane" {
  for_each = var.enable_eks ? toset([
    "443",
    "10250",
    "53"
  ]) : toset([])

  security_group_id            = aws_security_group.role["nodes"].id
  referenced_security_group_id = aws_eks_cluster.main[0].vpc_config[0].cluster_security_group_id
  ip_protocol                  = "tcp"
  from_port                    = tonumber(each.key)
  to_port                      = tonumber(each.key)
}

resource "aws_vpc_security_group_ingress_rule" "nodes_control_plane_dns_udp" {
  count = var.enable_eks ? 1 : 0

  security_group_id            = aws_security_group.role["nodes"].id
  referenced_security_group_id = aws_eks_cluster.main[0].vpc_config[0].cluster_security_group_id
  ip_protocol                  = "udp"
  from_port                    = 53
  to_port                      = 53
}

# Communications internes entre les noeuds Kubernetes
resource "aws_vpc_security_group_ingress_rule" "nodes_internal" {
  count = var.enable_eks ? 1 : 0

  security_group_id            = aws_security_group.role["nodes"].id
  referenced_security_group_id = aws_security_group.role["nodes"].id
  ip_protocol                  = "-1"
}

resource "aws_vpc_security_group_egress_rule" "nodes_internal" {
  count = var.enable_eks ? 1 : 0

  security_group_id            = aws_security_group.role["nodes"].id
  referenced_security_group_id = aws_security_group.role["nodes"].id
  ip_protocol                  = "-1"
}

# Modele de lancement EC2 — D-13
resource "aws_launch_template" "eks_nodes" {
  count = var.enable_eks ? 1 : 0

  name = "signalo-eks-nodes"

  vpc_security_group_ids = [
    aws_security_group.role["nodes"].id
  ]

  block_device_mappings {
    device_name = "/dev/xvda"

    ebs {
      volume_size           = 30
      volume_type           = "gp3"
      encrypted             = true
      delete_on_termination = true
    }
  }

  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }

  tag_specifications {
    resource_type = "instance"

    tags = {
      Name      = "signalo-eks-node"
      Project   = "Signalo"
      ManagedBy = "Terraform"
    }
  }

  tag_specifications {
    resource_type = "volume"

    tags = {
      Project   = "Signalo"
      ManagedBy = "Terraform"
    }
  }
}

# Groupe de noeuds EKS gere — D-13
resource "aws_eks_node_group" "main" {
  count = var.enable_eks ? 1 : 0

  cluster_name    = aws_eks_cluster.main[0].name
  node_group_name = "signalo-ng"
  node_role_arn   = aws_iam_role.eks_nodes[0].arn

  subnet_ids = values(aws_subnet.app)[*].id

  version         = local.eks_version
  release_version = local.eks_node_ami_release
  ami_type        = "AL2023_x86_64_STANDARD"
  capacity_type   = "ON_DEMAND"
  instance_types  = [var.eks_node_instance_type]

  scaling_config {
    min_size     = 2
    desired_size = 2
    max_size     = 3
  }

  update_config {
    max_unavailable = 1
  }

  node_repair_config {
    enabled = true
  }

  launch_template {
    id      = aws_launch_template.eks_nodes[0].id
    version = tostring(aws_launch_template.eks_nodes[0].latest_version)
  }

  depends_on = [
    aws_iam_role_policy_attachment.eks_nodes,
    aws_eks_addon.pod_identity,
    aws_eks_addon.vpc_cni,
    aws_eks_addon.kube_proxy,
    aws_route.app_internet,
    aws_vpc_endpoint.eks_auth,
    aws_vpc_security_group_ingress_rule.eks_nodes_api,
    aws_vpc_security_group_ingress_rule.nodes_control_plane,
    aws_vpc_security_group_ingress_rule.nodes_control_plane_dns_udp,
    aws_vpc_security_group_ingress_rule.nodes_internal,
    aws_vpc_security_group_egress_rule.nodes_internal
  ]

  tags = {
    Name = "signalo-ng"
  }
}
