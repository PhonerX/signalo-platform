# Points de terminaison prives pour la livraison production.

locals {
  cd_prod_endpoint_services = toset([
    "ecr.api",
    "eks",
    "sts",
    "logs"
  ])
}

resource "aws_security_group" "cd_prod_endpoints" {
  count = var.enable_cd_prod ? 1 : 0

  name        = "signalo-cd-prod-endpoints"
  description = "Acces prive aux API AWS pour CodeBuild production"
  vpc_id      = aws_vpc.main.id

  tags = {
    Name        = "signalo-cd-prod-endpoints"
    Environment = "prod"
  }
}

resource "aws_vpc_security_group_ingress_rule" "cd_prod_endpoints_https" {
  count = var.enable_cd_prod ? 1 : 0

  security_group_id = aws_security_group.cd_prod_endpoints[0].id

  referenced_security_group_id = aws_security_group.codebuild_cd_prod[0].id

  description = "HTTPS depuis CodeBuild production"

  ip_protocol = "tcp"
  from_port   = 443
  to_port     = 443
}

resource "aws_vpc_endpoint" "cd_prod_api" {
  for_each = var.enable_cd_prod ? local.cd_prod_endpoint_services : toset([])

  vpc_id              = aws_vpc.main.id
  service_name        = "com.amazonaws.eu-west-3.${each.key}"
  vpc_endpoint_type   = "Interface"
  private_dns_enabled = false

  subnet_ids = var.cd_prod_endpoint_multi_az ? (
    values(aws_subnet.codebuild_cd_prod)[*].id
    ) : [
    aws_subnet.codebuild_cd_prod["a"].id
  ]

  security_group_ids = [
    aws_security_group.cd_prod_endpoints[0].id
  ]

  tags = {
    Name        = "signalo-cd-prod-${replace(each.key, ".", "-")}"
    Environment = "prod"
  }
}

output "cd_prod_api_endpoints" {
  description = "Endpoints prives dedies a la livraison production"

  value = {
    for name, endpoint in aws_vpc_endpoint.cd_prod_api :
    name => {
      id          = endpoint.id
      dns_entries = endpoint.dns_entry
    }
  }
}
