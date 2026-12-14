# Plan d'adressage — D-12
locals {
  zones = {
    a = {
      az_id       = "euw3-az1"
      public_cidr = "10.20.0.0/24"
      app_cidr    = "10.20.16.0/20"
      test_cidr   = "10.20.64.0/24"
      prod_cidr   = "10.20.66.0/24"
    }

    b = {
      az_id       = "euw3-az2"
      public_cidr = "10.20.1.0/24"
      app_cidr    = "10.20.32.0/20"
      test_cidr   = "10.20.65.0/24"
      prod_cidr   = "10.20.67.0/24"
    }
  }
}

# VPC
resource "aws_vpc" "main" {
  cidr_block           = "10.20.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = {
    Name = "signalo-vpc"
  }
}

# Sous-reseaux publics
resource "aws_subnet" "public" {
  for_each = local.zones

  vpc_id                  = aws_vpc.main.id
  cidr_block              = each.value.public_cidr
  availability_zone_id    = each.value.az_id
  map_public_ip_on_launch = false

  tags = {
    Name                     = "signalo-public-${each.key}"
    "kubernetes.io/role/elb" = "1"
  }
}

# Sous-reseaux applicatifs prives
resource "aws_subnet" "app" {
  for_each = local.zones

  vpc_id                  = aws_vpc.main.id
  cidr_block              = each.value.app_cidr
  availability_zone_id    = each.value.az_id
  map_public_ip_on_launch = false

  tags = {
    Name                              = "signalo-app-${each.key}"
    "kubernetes.io/role/internal-elb" = "1"
  }
}

# Sous-reseaux de donnees de recette
resource "aws_subnet" "test_data" {
  for_each = local.zones

  vpc_id                  = aws_vpc.main.id
  cidr_block              = each.value.test_cidr
  availability_zone_id    = each.value.az_id
  map_public_ip_on_launch = false

  tags = {
    Name        = "signalo-test-data-${each.key}"
    Environment = "test"
  }
}

# Sous-reseaux de donnees de production
resource "aws_subnet" "prod_data" {
  for_each = local.zones

  vpc_id                  = aws_vpc.main.id
  cidr_block              = each.value.prod_cidr
  availability_zone_id    = each.value.az_id
  map_public_ip_on_launch = false

  tags = {
    Name        = "signalo-prod-data-${each.key}"
    Environment = "prod"
  }
}

# Internet Gateway
resource "aws_internet_gateway" "main" {
  vpc_id = aws_vpc.main.id

  tags = {
    Name = "signalo-igw"
  }
}

# Table de routage publique
resource "aws_route_table" "public" {
  vpc_id = aws_vpc.main.id

  tags = {
    Name = "signalo-rt-public"
  }
}

resource "aws_route" "public_internet" {
  route_table_id         = aws_route_table.public.id
  destination_cidr_block = "0.0.0.0/0"
  gateway_id             = aws_internet_gateway.main.id
}

resource "aws_route_table_association" "public" {
  for_each = local.zones

  subnet_id      = aws_subnet.public[each.key].id
  route_table_id = aws_route_table.public.id
}

# Tables de routage applicatives
resource "aws_route_table" "app" {
  for_each = local.zones

  vpc_id = aws_vpc.main.id

  tags = {
    Name = "signalo-rt-app-${each.key}"
  }
}

resource "aws_route_table_association" "app" {
  for_each = local.zones

  subnet_id      = aws_subnet.app[each.key].id
  route_table_id = aws_route_table.app[each.key].id
}

# Tables de routage isolees
resource "aws_route_table" "test_data" {
  vpc_id = aws_vpc.main.id

  tags = {
    Name = "signalo-rt-test-data"
  }
}

resource "aws_route_table" "prod_data" {
  vpc_id = aws_vpc.main.id

  tags = {
    Name = "signalo-rt-prod-data"
  }
}

resource "aws_route_table_association" "test_data" {
  for_each = local.zones

  subnet_id      = aws_subnet.test_data[each.key].id
  route_table_id = aws_route_table.test_data.id
}

resource "aws_route_table_association" "prod_data" {
  for_each = local.zones

  subnet_id      = aws_subnet.prod_data[each.key].id
  route_table_id = aws_route_table.prod_data.id
}

# Elastic IPs — ressources optionnelles pour les essais
resource "aws_eip" "nat" {
  for_each = var.enable_nat_gateways ? local.zones : {}

  domain = "vpc"

  tags = {
    Name = "signalo-nat-eip-${each.key}"
  }
}

# NAT Gateway dans chaque zone de disponibilite
resource "aws_nat_gateway" "main" {
  for_each = var.enable_nat_gateways ? local.zones : {}

  allocation_id = aws_eip.nat[each.key].id
  subnet_id     = aws_subnet.public[each.key].id

  depends_on = [aws_internet_gateway.main]

  tags = {
    Name = "signalo-nat-${each.key}"
  }
}

# Sortie Internet des applications via le NAT de leur AZ
resource "aws_route" "app_internet" {
  for_each = var.enable_nat_gateways ? local.zones : {}

  route_table_id         = aws_route_table.app[each.key].id
  destination_cidr_block = "0.0.0.0/0"
  nat_gateway_id         = aws_nat_gateway.main[each.key].id
}

# Gateway Endpoint S3
resource "aws_vpc_endpoint" "s3" {
  vpc_id            = aws_vpc.main.id
  service_name      = "com.amazonaws.eu-west-3.s3"
  vpc_endpoint_type = "Gateway"

  route_table_ids = concat(
    [
      aws_route_table.app["a"].id,
      aws_route_table.app["b"].id
    ],
    values(aws_route_table.codebuild_cd_prod)[*].id
  )

  tags = {
    Name = "signalo-s3-endpoint"
  }
}
