# Identite reseau dediee a la livraison de production.

resource "aws_security_group" "codebuild_cd_prod" {
  count = var.enable_cd_prod ? 1 : 0

  name        = local.cd_prod_project_name
  description = "Acces reseau CodeBuild pour la production Signalo"
  vpc_id      = aws_vpc.main.id

  tags = {
    Name        = local.cd_prod_project_name
    Environment = "prod"
  }
}

# Flux sortants limites aux destinations de livraison.

resource "aws_vpc_security_group_egress_rule" "codebuild_prod_eks" {
  count = var.enable_cd_prod ? 1 : 0

  security_group_id = aws_security_group.codebuild_cd_prod[0].id

  referenced_security_group_id = aws_eks_cluster.main[0].vpc_config[0].cluster_security_group_id

  description = "HTTPS vers API Kubernetes privee"

  ip_protocol = "tcp"
  from_port   = 443
  to_port     = 443
}

resource "aws_vpc_security_group_egress_rule" "codebuild_prod_s3" {
  count = var.enable_cd_prod ? 1 : 0

  security_group_id = aws_security_group.codebuild_cd_prod[0].id

  prefix_list_id = aws_vpc_endpoint.s3.prefix_list_id

  description = "HTTPS vers endpoint S3 regional"

  ip_protocol = "tcp"
  from_port   = 443
  to_port     = 443
}

resource "aws_vpc_security_group_egress_rule" "codebuild_prod_aws_apis" {
  count = var.enable_cd_prod ? 1 : 0

  security_group_id = aws_security_group.codebuild_cd_prod[0].id

  referenced_security_group_id = aws_security_group.cd_prod_endpoints[0].id

  description = "HTTPS vers endpoints API AWS dedies"

  ip_protocol = "tcp"
  from_port   = 443
  to_port     = 443
}

# Acces exclusif a l'API Kubernetes privee depuis le groupe CD prod.

resource "aws_vpc_security_group_ingress_rule" "eks_cd_prod_api" {
  count = var.enable_cd_prod ? 1 : 0

  security_group_id = aws_eks_cluster.main[0].vpc_config[0].cluster_security_group_id

  referenced_security_group_id = aws_security_group.codebuild_cd_prod[0].id

  description = "Acces API Kubernetes depuis CodeBuild production"

  ip_protocol = "tcp"
  from_port   = 443
  to_port     = 443
}

output "cd_prod_security_group_id" {
  description = "Groupe de securite du CodeBuild de production"
  value       = var.enable_cd_prod ? aws_security_group.codebuild_cd_prod[0].id : null
}
