data "terraform_remote_state" "shared" {
  backend = "s3"

  config = {
    bucket  = var.shared_state_bucket
    key     = "shared/terraform.tfstate"
    region  = "eu-west-3"
    encrypt = true
  }
}

module "data" {
  source = "../modules/data"

  secret_sync_principal_arn = var.secret_sync_principal_arn

  allow_data_without_eks = var.allow_data_without_eks

  eks_workload_identity = try(
    data.terraform_remote_state.shared.outputs.eks_workload_identity,
    null
  )

  environment = "test"

  data_subnet_ids = data.terraform_remote_state.shared.outputs.test_data_subnet_ids

  rds_security_group_id   = data.terraform_remote_state.shared.outputs.security_group_ids["rds-test"]
  redis_security_group_id = data.terraform_remote_state.shared.outputs.security_group_ids["redis-test"]

  rds_instance_class        = var.rds_instance_class
  rds_backup_retention_days = var.rds_backup_retention_days
  rds_multi_az              = false
  rds_snapshot_identifier   = var.rds_snapshot_identifier

  redis_node_count               = 1
  redis_snapshot_retention_days  = 0
  redis_auth_token               = var.redis_auth_token
  redis_auth_token_version       = var.redis_auth_token_version
  retention_dry_run              = var.retention_dry_run
  retention_reserved_concurrency = var.retention_reserved_concurrency
}
