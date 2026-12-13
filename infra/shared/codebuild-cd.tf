# Conservation des journaux du pipeline CD.
# Le groupe est conserve pendant la suspension de l'infrastructure.
resource "aws_cloudwatch_log_group" "codebuild_cd" {
  name              = "/aws/codebuild/${local.cd_project_name}"
  retention_in_days = 90

  tags = {
    Name        = local.cd_project_name
    Environment = "test"
  }
}

# Pipeline de deploiement continu de recette.
resource "aws_codebuild_project" "cd_test" {
  count = var.enable_cd ? 1 : 0

  name        = local.cd_project_name
  description = "Deploiement continu et recette automatisee Signalo"

  service_role = aws_iam_role.codebuild_cd[0].arn

  build_timeout          = 45
  queued_timeout         = 15
  concurrent_build_limit = 1

  project_visibility = "PRIVATE"

  artifacts {
    type = "NO_ARTIFACTS"
  }

  cache {
    type = "NO_CACHE"
  }

  environment {
    compute_type                = "BUILD_GENERAL1_SMALL"
    image                       = "aws/codebuild/standard:7.0"
    type                        = "LINUX_CONTAINER"
    image_pull_credentials_type = "CODEBUILD"
    privileged_mode             = false

    environment_variable {
      name  = "DELIVERY_MODE"
      value = "standard"
    }

    environment_variable {
      name  = "SIGNALO_VERSION"
      value = "1.0.0"
    }

    environment_variable {
      name  = "ACCEPT_TRAINING_EXCEPTION"
      value = "false"
    }

    environment_variable {
      name  = "CI_BUCKET"
      value = aws_s3_bucket.ci_sources.bucket
    }
  }

  source {
    type                = "GITHUB"
    location            = "https://github.com/PhonerX/signalo-platform.git"
    git_clone_depth     = 1
    buildspec           = "codebuild/cd-test.yml"
    report_build_status = false
    insecure_ssl        = false
  }

  source_version = "refs/heads/main"

  vpc_config {
    vpc_id = aws_vpc.main.id

    subnets = values(aws_subnet.app)[*].id

    security_group_ids = [
      aws_security_group.codebuild_cd[0].id
    ]
  }

  logs_config {
    cloudwatch_logs {
      status      = "ENABLED"
      group_name  = aws_cloudwatch_log_group.codebuild_cd.name
      stream_name = "deployment"
    }

    s3_logs {
      status = "DISABLED"
    }
  }

  depends_on = [
    aws_iam_role_policy.codebuild_cd,
    aws_eks_access_entry.codebuild_cd,
    aws_vpc_security_group_egress_rule.codebuild_https,
    aws_vpc_security_group_ingress_rule.eks_cd_api,
    aws_route.app_internet
  ]

  tags = {
    Name        = local.cd_project_name
    Environment = "test"
  }
}

output "cd_project_name" {
  description = "Nom du projet CodeBuild de recette"
  value       = var.enable_cd ? aws_codebuild_project.cd_test[0].name : null
}

output "cd_role_arn" {
  description = "ARN du role de deploiement continu"
  value       = var.enable_cd ? aws_iam_role.codebuild_cd[0].arn : null
}

output "cd_log_group_name" {
  description = "Groupe CloudWatch des executions CD"
  value       = aws_cloudwatch_log_group.codebuild_cd.name
}
