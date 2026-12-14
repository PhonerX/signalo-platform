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
