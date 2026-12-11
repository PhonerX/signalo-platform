variable "shared_state_bucket" {
  description = "Bucket prive contenant le state Terraform partage"
  type        = string
}

variable "rds_instance_class" {
  description = "Type RDS cible ou adapte aux essais de formation"
  type        = string
  default     = "db.t4g.small"
}

variable "redis_auth_token" {
  description = "Jeton Redis propre a l'environnement"
  type        = string
  sensitive   = true
  ephemeral   = true
}

variable "redis_auth_token_version" {
  description = "Version du jeton Redis"
  type        = number
  default     = 1
}

variable "retention_reserved_concurrency" {
  description = "Concurrence Lambda adaptee au compte de formation"
  type        = number
  default     = 1
}

variable "retention_dry_run" {
  description = "Activation du mode simulation de la retention S3"
  type        = bool
  default     = true
}

variable "rds_backup_retention_days" {
  description = "Retention PostgreSQL adaptee au compte de formation"
  type        = number
  default     = 7
}

variable "allow_data_without_eks" {
  description = "Autoriser les essais de donnees sans cluster EKS"
  type        = bool
  default     = false
}

variable "secret_sync_principal_arn" {
  description = "Identite autorisee a synchroniser les secrets"
  type        = string
  default     = null
}

variable "rds_snapshot_identifier" {
  description = "Snapshot RDS facultatif pour restaurer la base de recette"
  type        = string
  default     = null
}
