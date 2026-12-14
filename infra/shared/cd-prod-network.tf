# Sous-reseaux prives reserves au CodeBuild de production.

locals {
  cd_prod_subnets = {
    a = "10.20.68.0/27"
    b = "10.20.68.32/27"
  }
}

resource "aws_subnet" "codebuild_cd_prod" {
  for_each = var.enable_cd_prod ? local.cd_prod_subnets : {}

  vpc_id                  = aws_vpc.main.id
  cidr_block              = each.value
  availability_zone_id    = local.zones[each.key].az_id
  map_public_ip_on_launch = false

  tags = {
    Name        = "signalo-cd-prod-${each.key}"
    Environment = "prod"
    Purpose     = "Production CodeBuild"
  }
}

# Tables de routage isolees, sans acces Internet direct.

resource "aws_route_table" "codebuild_cd_prod" {
  for_each = aws_subnet.codebuild_cd_prod

  vpc_id = aws_vpc.main.id

  tags = {
    Name        = "signalo-rt-cd-prod-${each.key}"
    Environment = "prod"
  }
}

resource "aws_route_table_association" "codebuild_cd_prod" {
  for_each = aws_subnet.codebuild_cd_prod

  subnet_id      = each.value.id
  route_table_id = aws_route_table.codebuild_cd_prod[each.key].id
}

output "cd_prod_subnet_ids" {
  description = "Sous-reseaux reserves au CodeBuild de production"
  value       = values(aws_subnet.codebuild_cd_prod)[*].id
}
