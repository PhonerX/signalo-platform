# Groupes de securite — D-12
locals {
  security_roles = toset([
    "alb",
    "nodes",
    "admin",
    "endpoint",
    "rds-test",
    "rds-prod",
    "redis-test",
    "redis-prod"
  ])

  data_ports = {
    rds-test   = 5432
    rds-prod   = 5432
    redis-test = 6379
    redis-prod = 6379
  }
}

# Desactivation des regles du groupe de securite par defaut
resource "aws_default_security_group" "locked" {
  vpc_id = aws_vpc.main.id

  tags = {
    Name = "signalo-sg-default-locked"
  }
}

# Creation des groupes de securite dedies
resource "aws_security_group" "role" {
  for_each = local.security_roles

  name        = "signalo-sg-${each.key}"
  description = "Signalo security group ${each.key}"
  vpc_id      = aws_vpc.main.id

  tags = {
    Name = "signalo-sg-${each.key}"
  }
}

# Internet vers ALB : HTTP et HTTPS
resource "aws_vpc_security_group_ingress_rule" "alb_public" {
  for_each = toset(["80", "443"])

  security_group_id = aws_security_group.role["alb"].id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = tonumber(each.key)
  to_port           = tonumber(each.key)
}

# ALB vers les applications Web
resource "aws_vpc_security_group_egress_rule" "alb_to_nodes" {
  security_group_id            = aws_security_group.role["alb"].id
  referenced_security_group_id = aws_security_group.role["nodes"].id
  ip_protocol                  = "tcp"
  from_port                    = 8000
  to_port                      = 8000
}

resource "aws_vpc_security_group_ingress_rule" "nodes_from_alb" {
  security_group_id            = aws_security_group.role["nodes"].id
  referenced_security_group_id = aws_security_group.role["alb"].id
  ip_protocol                  = "tcp"
  from_port                    = 8000
  to_port                      = 8000
}

# Acces HTTPS des noeuds aux services AWS et registres
resource "aws_vpc_security_group_egress_rule" "nodes_https" {
  security_group_id = aws_security_group.role["nodes"].id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
}

# Acces des noeuds aux bases PostgreSQL et Redis
resource "aws_vpc_security_group_ingress_rule" "data_from_nodes" {
  for_each = local.data_ports

  security_group_id            = aws_security_group.role[each.key].id
  referenced_security_group_id = aws_security_group.role["nodes"].id
  ip_protocol                  = "tcp"
  from_port                    = each.value
  to_port                      = each.value
}

resource "aws_vpc_security_group_egress_rule" "nodes_to_data" {
  for_each = local.data_ports

  security_group_id            = aws_security_group.role["nodes"].id
  referenced_security_group_id = aws_security_group.role[each.key].id
  ip_protocol                  = "tcp"
  from_port                    = each.value
  to_port                      = each.value
}

# Acces prive au futur endpoint EKS Auth
resource "aws_vpc_security_group_ingress_rule" "endpoint_https" {
  security_group_id            = aws_security_group.role["endpoint"].id
  referenced_security_group_id = aws_security_group.role["nodes"].id
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
}
