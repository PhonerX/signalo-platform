# Association du role CodeBuild au groupe RBAC de production.
# Aucun droit administrateur EKS n'est attribue.

resource "aws_eks_access_entry" "codebuild_cd_prod" {
  count = var.enable_cd_prod ? 1 : 0

  cluster_name  = aws_eks_cluster.main[0].name
  principal_arn = aws_iam_role.codebuild_cd_prod[0].arn
  type          = "STANDARD"

  kubernetes_groups = [
    "signalo-deploy-prod"
  ]

  tags = {
    Name        = local.cd_prod_project_name
    Environment = "prod"
  }
}
