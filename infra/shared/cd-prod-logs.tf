# Conservation des journaux de livraison de production.
# Le groupe est conserve pendant la suspension.

resource "aws_cloudwatch_log_group" "codebuild_cd_prod" {
  name              = "/aws/codebuild/${local.cd_prod_project_name}"
  retention_in_days = 90

  tags = {
    Name        = local.cd_prod_project_name
    Environment = "prod"
  }
}

output "cd_prod_log_group_name" {
  description = "Groupe CloudWatch des livraisons de production"
  value       = aws_cloudwatch_log_group.codebuild_cd_prod.name
}
