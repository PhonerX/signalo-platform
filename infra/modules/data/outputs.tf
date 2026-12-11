output "rds_identifier" {
  description = "Identifiant de l'instance PostgreSQL"
  value       = aws_db_instance.postgres.identifier
}

output "rds_address" {
  description = "Adresse privee de PostgreSQL"
  value       = aws_db_instance.postgres.address
}

output "rds_port" {
  description = "Port PostgreSQL"
  value       = aws_db_instance.postgres.port
}

output "rds_database_name" {
  description = "Nom de la base Signalo"
  value       = aws_db_instance.postgres.db_name
}

output "rds_master_secret_arn" {
  description = "ARN du secret administrateur gere par RDS"
  value       = aws_db_instance.postgres.master_user_secret[0].secret_arn
  sensitive   = true
}

output "redis_replication_group_id" {
  description = "Identifiant du groupe Redis"
  value       = aws_elasticache_replication_group.redis.replication_group_id
}

output "redis_primary_endpoint" {
  description = "Adresse privee du noeud Redis primaire"
  value       = aws_elasticache_replication_group.redis.primary_endpoint_address
}

output "redis_port" {
  description = "Port Redis"
  value       = aws_elasticache_replication_group.redis.port
}

output "photos_bucket_name" {
  description = "Nom du bucket prive des photos"
  value       = local.photos_bucket_id
}

output "photos_bucket_arn" {
  description = "ARN du bucket prive des photos"
  value       = local.photos_bucket_arn
}

output "photos_web_policy_arn" {
  description = "ARN de la politique IAM S3 du web"
  value       = aws_iam_policy.photos_web.arn
}

output "photos_worker_policy_arn" {
  description = "ARN de la politique IAM S3 du worker"
  value       = aws_iam_policy.photos_worker.arn
}

output "redis_secret_arn" {
  description = "ARN du secret Redis"
  value       = aws_secretsmanager_secret.redis.arn
  sensitive   = true
}

output "postgres_application_secret_arn" {
  description = "ARN du secret PostgreSQL applicatif"
  value       = aws_secretsmanager_secret.postgres_application.arn
  sensitive   = true
}

output "data_alerts_topic_arn" {
  description = "ARN du topic SNS des alertes donnees"
  value       = aws_sns_topic.data_alerts.arn
}

output "postgres_migration_secret_arn" {
  description = "ARN du secret PostgreSQL de migration"
  value       = aws_secretsmanager_secret.postgres_migration.arn
  sensitive   = true
}

output "agent_password_secret_arn" {
  description = "ARN du secret du mot de passe agents"
  value       = aws_secretsmanager_secret.agent_password.arn
  sensitive   = true
}

output "secret_sync_policy_arn" {
  description = "ARN de la politique de synchronisation des secrets"
  value       = aws_iam_policy.secret_sync.arn
}

output "secret_sync_role_arn" {
  description = "ARN du role administratif de synchronisation"
  value       = try(aws_iam_role.secret_sync[0].arn, null)
}
