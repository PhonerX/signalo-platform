resource "aws_elasticache_subnet_group" "redis" {
  name        = "signalo-${var.environment}-redis"
  description = "Sous-reseaux prives Redis Signalo"
  subnet_ids  = var.data_subnet_ids
}

resource "aws_elasticache_parameter_group" "redis" {
  name        = "signalo-${var.environment}-redis7"
  family      = "redis7"
  description = "Parametres Redis OSS Signalo"

  parameter {
    name  = "maxmemory-policy"
    value = "noeviction"
  }
}

resource "aws_elasticache_replication_group" "redis" {
  replication_group_id = "signalo-${var.environment}-redis"
  description          = "File des taches Signalo ${var.environment}"

  engine         = "redis"
  engine_version = var.redis_engine_version
  node_type      = var.redis_node_type
  port           = 6379

  cluster_mode               = "disabled"
  num_cache_clusters         = var.redis_node_count
  automatic_failover_enabled = var.redis_node_count > 1
  multi_az_enabled           = var.redis_node_count > 1

  subnet_group_name    = aws_elasticache_subnet_group.redis.name
  security_group_ids   = [var.redis_security_group_id]
  parameter_group_name = aws_elasticache_parameter_group.redis.name

  at_rest_encryption_enabled = true
  transit_encryption_enabled = true
  transit_encryption_mode    = "required"

  auth_token_wo              = var.redis_auth_token
  auth_token_wo_version      = var.redis_auth_token_version
  auth_token_update_strategy = "SET"

  snapshot_name = var.redis_snapshot_name

  final_snapshot_identifier = (
    var.environment == "prod"
    ? var.redis_final_snapshot_identifier
    : null
  )

  snapshot_retention_limit = var.redis_snapshot_retention_days
  snapshot_window          = "03:00-04:00"
  maintenance_window       = "sun:05:00-sun:06:00"

  auto_minor_version_upgrade = true

  lifecycle {
    precondition {
      condition = (
        var.redis_final_snapshot_identifier == null ||
        var.environment == "prod"
      )

      error_message = "Le snapshot final Redis est reserve a la production."
    }

    precondition {
      condition = (
        !var.rds_prod_suspension_mode ||
        var.redis_final_snapshot_identifier != null
      )

      error_message = "La suspension de production exige un snapshot final Redis explicite."
    }
  }

  tags = {
    Name = "signalo-${var.environment}-redis"
  }
}
