variable "enable_eks" {
  description = "Activer le cluster EKS et ses composants"
  type        = bool
  default     = false

  validation {
    condition     = !var.enable_eks || var.enable_nat_gateways
    error_message = "Le cluster EKS necessite les NAT Gateways dans cette architecture."
  }
}

locals {
  eks_cluster_name = "signalo-eks"
  eks_version      = "1.36"
}

variable "eks_admin_principal_arn" {
  description = "Identite IAM autorisee a administrer le cluster EKS"
  type        = string
  default     = null

  validation {
    condition = !var.enable_eks || can(regex(
      "^arn:aws:iam::[0-9]{12}:(user|role)/.+$",
      var.eks_admin_principal_arn
    ))
    error_message = "Une identite IAM valide est requise pour administrer EKS."
  }
}
