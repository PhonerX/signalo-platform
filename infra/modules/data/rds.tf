resource "aws_db_subnet_group" "postgres" {
  name        = "signalo-${var.environment}-postgres"
  description = "Sous-reseaux prives PostgreSQL Signalo"
  subnet_ids  = var.data_subnet_ids
}

resource "aws_db_parameter_group" "postgres" {
  name        = "signalo-${var.environment}-postgres15"
  family      = "postgres15"
  description = "Parametres PostgreSQL Signalo"

  parameter {
    name         = "rds.force_ssl"
    value        = "1"
    apply_method = "pending-reboot"
  }
}

resource "aws_db_instance" "postgres" {
  identifier          = "signalo-${var.environment}-postgres"
  snapshot_identifier = var.rds_snapshot_identifier

  engine                   = "postgres"
  engine_version           = var.rds_engine_version
  engine_lifecycle_support = "open-source-rds-extended-support-disabled"
  instance_class           = var.rds_instance_class

  allocated_storage = 20
  storage_type      = "gp3"
  storage_encrypted = true

  db_name                     = var.rds_snapshot_identifier == null ? "signalo" : null
  username                    = var.rds_snapshot_identifier == null ? "signalo_admin" : null
  manage_master_user_password = true

  port                   = 5432
  publicly_accessible    = false
  multi_az               = var.rds_multi_az
  db_subnet_group_name   = aws_db_subnet_group.postgres.name
  vpc_security_group_ids = [var.rds_security_group_id]
  parameter_group_name   = aws_db_parameter_group.postgres.name

  backup_retention_period = var.rds_backup_retention_days
  backup_window           = "02:00-03:00"
  maintenance_window      = "sun:04:00-sun:05:00"
  copy_tags_to_snapshot   = true

  auto_minor_version_upgrade  = true
  allow_major_version_upgrade = false

  deletion_protection = (
    var.environment == "prod" &&
    !var.rds_prod_suspension_mode
  )
  skip_final_snapshot = var.environment == "test"

  final_snapshot_identifier = var.environment == "prod" ? coalesce(
    var.rds_final_snapshot_identifier,
    "signalo-prod-postgres-final"
  ) : null
  delete_automated_backups = var.environment == "test"

  lifecycle {
    precondition {
      condition = (
        !var.rds_prod_suspension_mode ||
        (
          var.environment == "prod" &&
          var.rds_final_snapshot_identifier != null
        )
      )

      error_message = "La suspension RDS exige la production et un snapshot final explicite."
    }
  }

  tags = {
    Name = "signalo-${var.environment}-postgres"
  }
}
