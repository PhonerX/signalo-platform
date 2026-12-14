variable "enable_cd_prod" {
  description = "Activer la chaine de livraison de production"
  type        = bool
  default     = false

  validation {
    condition     = !var.enable_cd_prod || var.enable_eks
    error_message = "La livraison de production necessite le cluster EKS."
  }
}

locals {
  cd_prod_project_name = "signalo-cd-prod"
  cd_prod_role_name    = "signalo-codebuild-cd-prod"
  cd_prod_region       = "eu-west-3"
}

# La disponibilite du pipeline est distincte de celle de l'application.
variable "cd_prod_endpoint_multi_az" {
  description = "Activer les endpoints CD production dans deux AZ"
  type        = bool
  default     = false
}
