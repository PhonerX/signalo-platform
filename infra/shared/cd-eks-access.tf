# Association du role CodeBuild au groupe RBAC de recette.
resource "aws_eks_access_entry" "codebuild_cd" {
  count = var.enable_cd ? 1 : 0

  cluster_name  = aws_eks_cluster.main[0].name
  principal_arn = aws_iam_role.codebuild_cd[0].arn
  type          = "STANDARD"

  kubernetes_groups = [
    "signalo-deploy-test"
  ]

  tags = {
    Name        = local.cd_project_name
    Environment = "test"
  }
}
