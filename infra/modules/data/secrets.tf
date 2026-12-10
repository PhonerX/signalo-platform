resource "aws_secretsmanager_secret" "redis" {
  name        = "signalo/${var.environment}/redis"
  description = "Authentification Redis Signalo"

  recovery_window_in_days = var.environment == "prod" ? 30 : 0
}

resource "aws_secretsmanager_secret_version" "redis" {
  secret_id = aws_secretsmanager_secret.redis.id

  secret_string_wo = jsonencode({
    auth_token = var.redis_auth_token
  })

  secret_string_wo_version = var.redis_auth_token_version
}

resource "aws_secretsmanager_secret" "postgres_application" {
  name        = "signalo/${var.environment}/postgres-application"
  description = "Identifiants PostgreSQL applicatifs Signalo"

  recovery_window_in_days = var.environment == "prod" ? 30 : 0
}

# Identifiants PostgreSQL reserves aux migrations — D-11
resource "aws_secretsmanager_secret" "postgres_migration" {
  name        = "signalo/${var.environment}/postgres-migration"
  description = "Identifiants PostgreSQL pour les migrations Signalo"

  recovery_window_in_days = var.environment == "prod" ? 30 : 0
}

# Authentification des agents — D-11
resource "aws_secretsmanager_secret" "agent_password" {
  name        = "signalo/${var.environment}/agent-password"
  description = "Mot de passe des agents Signalo"

  recovery_window_in_days = var.environment == "prod" ? 30 : 0
}
