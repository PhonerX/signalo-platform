output "rds_identifier" {
  description = "Identifiant PostgreSQL"
  value       = module.data.rds_identifier
}

output "rds_address" {
  description = "Adresse privee PostgreSQL"
  value       = module.data.rds_address
}

output "rds_port" {
  description = "Port PostgreSQL"
  value       = module.data.rds_port
}

output "rds_database_name" {
  description = "Nom de la base Signalo"
  value       = module.data.rds_database_name
}

output "rds_master_secret_arn" {
  description = "Reference du secret administrateur PostgreSQL"
  value       = module.data.rds_master_secret_arn
  sensitive   = true
}

output "redis_replication_group_id" {
  description = "Identifiant du groupe Redis"
  value       = module.data.redis_replication_group_id
}

output "redis_primary_endpoint" {
  description = "Adresse privee Redis"
  value       = module.data.redis_primary_endpoint
}

output "redis_port" {
  description = "Port Redis"
  value       = module.data.redis_port
}

output "photos_bucket_name" {
  description = "Nom du bucket prive des photos"
  value       = module.data.photos_bucket_name
}

output "photos_bucket_arn" {
  description = "ARN du bucket prive des photos"
  value       = module.data.photos_bucket_arn
}

output "photos_web_policy_arn" {
  description = "ARN de la politique IAM S3 du web"
  value       = module.data.photos_web_policy_arn
}

output "photos_worker_policy_arn" {
  description = "ARN de la politique IAM S3 du worker"
  value       = module.data.photos_worker_policy_arn
}

output "redis_secret_arn" {
  description = "Reference du secret Redis"
  value       = module.data.redis_secret_arn
  sensitive   = true
}

output "postgres_application_secret_arn" {
  description = "Reference du secret PostgreSQL applicatif"
  value       = module.data.postgres_application_secret_arn
  sensitive   = true
}

output "data_alerts_topic_arn" {
  description = "Reference du topic SNS des alertes donnees"
  value       = module.data.data_alerts_topic_arn
}

output "postgres_migration_secret_arn" {
  description = "Reference du secret PostgreSQL de migration"
  value       = module.data.postgres_migration_secret_arn
  sensitive   = true
}

output "agent_password_secret_arn" {
  description = "Reference du secret du mot de passe agents"
  value       = module.data.agent_password_secret_arn
  sensitive   = true
}

output "secret_sync_policy_arn" {
  description = "Reference de la politique de synchronisation des secrets"
  value       = module.data.secret_sync_policy_arn
}

output "secret_sync_role_arn" {
  description = "Reference du role administratif de synchronisation"
  value       = module.data.secret_sync_role_arn
}
