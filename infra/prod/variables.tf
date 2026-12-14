variable "shared_state_bucket" {
  description = "Bucket prive contenant le state Terraform partage"
  type        = string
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

variable "retention_dry_run" {
  description = "Activation du mode simulation de la retention S3"
  type        = bool
  default     = true
}

variable "secret_sync_principal_arn" {
  description = "Identite autorisee a synchroniser les secrets"
  type        = string
  default     = null
}

variable "retention_reserved_concurrency" {
  description = "Concurrence reservee Lambda retention (-1 sans reservation)"
  type        = number
  default     = 1

  validation {
    condition     = contains([-1, 1], var.retention_reserved_concurrency)
    error_message = "La concurrence doit etre -1 ou 1."
  }
}


variable "rds_prod_suspension_mode" {
  description = "Activation temporaire de la suspension RDS production"
  type        = bool
  default     = false
}

variable "rds_final_snapshot_identifier" {
  description = "Identifiant unique du snapshot final production"
  type        = string
  default     = null

  validation {
    condition = (
      var.rds_final_snapshot_identifier == null ||
      can(regex(
        "^signalo-prod-postgres-final-[0-9]{8}-[0-9]{6}$",
        var.rds_final_snapshot_identifier
      ))
    )

    error_message = "Identifiant du snapshot final production invalide."
  }
}

variable "rds_snapshot_identifier" {
  description = "Snapshot PostgreSQL de production a restaurer"
  type        = string
  default     = null

  validation {
    condition = (
      var.rds_snapshot_identifier == null ||
      can(regex(
        "^signalo-prod-postgres-(backup|final)-[0-9]{8}-[0-9]{6}$",
        var.rds_snapshot_identifier
      ))
    )

    error_message = "Un snapshot PostgreSQL de production est requis."
  }
}


variable "redis_snapshot_name" {
  description = "Snapshot Redis de production a restaurer"
  type        = string
  default     = null

  validation {
    condition = (
      var.redis_snapshot_name == null ||
      can(regex(
        "^signalo-prod-redis-(backup|final)-[0-9]{8}-[0-9]{6}$",
        var.redis_snapshot_name
      ))
    )

    error_message = "Un snapshot Redis de production est requis."
  }
}

variable "redis_final_snapshot_identifier" {
  description = "Identifiant unique du snapshot final Redis de production"
  type        = string
  default     = null

  validation {
    condition = (
      var.redis_final_snapshot_identifier == null ||
      can(regex(
        "^signalo-prod-redis-final-[0-9]{8}-[0-9]{6}$",
        var.redis_final_snapshot_identifier
      ))
    )

    error_message = "Identifiant du snapshot final Redis invalide."
  }
}
