variable "enable_cd" {
  description = "Activer le pipeline de deploiement continu de recette"
  type        = bool
  default     = false

  validation {
    condition     = !var.enable_cd || var.enable_eks
    error_message = "Le pipeline CD necessite le cluster EKS."
  }
}

locals {
  cd_project_name = "signalo-cd-test"
  cd_role_name    = "signalo-codebuild-cd-test"
  cd_region       = "eu-west-3"
}
