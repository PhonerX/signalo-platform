# Identite reseau du pipeline CD.
resource "aws_security_group" "codebuild_cd" {
  count = var.enable_cd ? 1 : 0

  name        = local.cd_project_name
  description = "Acces reseau CodeBuild pour la recette Signalo"
  vpc_id      = aws_vpc.main.id

  tags = {
    Name        = local.cd_project_name
    Environment = "test"
  }
}

# Acces HTTPS aux services necessaires au pipeline.
resource "aws_vpc_security_group_egress_rule" "codebuild_https" {
  count = var.enable_cd ? 1 : 0

  security_group_id = aws_security_group.codebuild_cd[0].id

  description = "Acces HTTPS aux API AWS, GitHub et outils CD"

  cidr_ipv4   = "0.0.0.0/0"
  ip_protocol = "tcp"
  from_port   = 443
  to_port     = 443
}

# Acces du pipeline CD a l'API Kubernetes privee.
resource "aws_vpc_security_group_ingress_rule" "eks_cd_api" {
  count = var.enable_cd ? 1 : 0

  security_group_id = aws_eks_cluster.main[0].vpc_config[0].cluster_security_group_id

  referenced_security_group_id = aws_security_group.codebuild_cd[0].id

  description = "Acces API Kubernetes depuis CodeBuild"

  ip_protocol = "tcp"
  from_port   = 443
  to_port     = 443
}
