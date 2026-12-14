variable "environment" {
  description = "Environnement Signalo"
  type        = string

  validation {
    condition     = contains(["test", "prod"], var.environment)
    error_message = "L'environnement doit etre test ou prod."
  }
}

variable "data_subnet_ids" {
  description = "Sous-reseaux prives dedies aux donnees"
  type        = list(string)
}

variable "rds_security_group_id" {
  description = "Groupe de securite PostgreSQL"
  type        = string
}

variable "redis_security_group_id" {
  description = "Groupe de securite Redis"
  type        = string
}

variable "rds_instance_class" {
  description = "Type d'instance RDS PostgreSQL"
  type        = string
  default     = "db.t4g.small"
}

variable "rds_engine_version" {
  description = "Version PostgreSQL validee"
  type        = string
  default     = "15.20"
}

variable "rds_multi_az" {
  description = "Activation de la haute disponibilite RDS"
  type        = bool
}

variable "redis_node_type" {
  description = "Type de noeud ElastiCache"
  type        = string
  default     = "cache.t4g.micro"
}

variable "redis_engine_version" {
  description = "Version Redis OSS validee"
  type        = string
  default     = "7.1"
}

variable "redis_node_count" {
  description = "Nombre de noeuds Redis"
  type        = number

  validation {
    condition     = contains([1, 2], var.redis_node_count)
    error_message = "Le nombre de noeuds doit etre 1 ou 2."
  }
}

variable "redis_snapshot_retention_days" {
  description = "Duree de retention des snapshots Redis"
  type        = number
}

variable "redis_auth_token" {
  description = "Jeton d'authentification Redis"
  type        = string
  sensitive   = true
  ephemeral   = true

  validation {
    condition     = length(var.redis_auth_token) >= 16 && length(var.redis_auth_token) <= 128
    error_message = "Le jeton Redis doit contenir entre 16 et 128 caracteres."
  }
}

variable "redis_auth_token_version" {
  description = "Version du jeton Redis pour sa rotation"
  type        = number
  default     = 1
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

variable "retention_dry_run" {
  description = "Simulation de la purge S3 sans suppression definitive"
  type        = bool
  default     = true
}

variable "rds_backup_retention_days" {
  description = "Duree de retention des sauvegardes PostgreSQL"
  type        = number
  default     = 7

  validation {
    condition     = contains([1, 7], var.rds_backup_retention_days)
    error_message = "La retention doit etre de 1 ou 7 jours."
  }
}

variable "eks_workload_identity" {
  description = "Cluster EKS pour les associations Pod Identity"

  type = object({
    name = string
    arn  = string
  })

  default = null
}

variable "allow_data_without_eks" {
  description = "Autoriser exceptionnellement les donnees sans EKS"
  type        = bool
  default     = false
}

variable "secret_sync_principal_arn" {
  description = "Identite IAM autorisee a synchroniser les secrets"
  type        = string
  default     = null

  validation {
    condition = (
      var.secret_sync_principal_arn == null ||
      can(regex(
        "^arn:aws:iam::[0-9]{12}:(user|role)/[A-Za-z0-9_+=,.@/-]+$",
        var.secret_sync_principal_arn
      ))
    )

    error_message = "Une identite IAM utilisateur ou role valide est requise."
  }
}

variable "rds_snapshot_identifier" {
  description = "Snapshot RDS facultatif pour restaurer PostgreSQL"
  type        = string
  default     = null
}


variable "rds_prod_suspension_mode" {
  description = "Exception temporaire pour la suspension controlee de production"
  type        = bool
  default     = false
}

variable "rds_final_snapshot_identifier" {
  description = "Identifiant unique du snapshot final PostgreSQL de production"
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

    error_message = "Un identifiant de snapshot final production valide est requis."
  }
}


variable "redis_snapshot_name" {
  description = "Snapshot Redis facultatif pour restaurer les donnees"
  type        = string
  default     = null
}

variable "redis_final_snapshot_identifier" {
  description = "Identifiant du snapshot final Redis de production"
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

    error_message = "Un identifiant de snapshot final Redis valide est requis."
  }
}
