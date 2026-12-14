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

  eks_workload_identity = try(
    data.terraform_remote_state.shared.outputs.eks_workload_identity,
    null
  )

  environment = "prod"

  data_subnet_ids = data.terraform_remote_state.shared.outputs.prod_data_subnet_ids

  rds_security_group_id   = data.terraform_remote_state.shared.outputs.security_group_ids["rds-prod"]
  redis_security_group_id = data.terraform_remote_state.shared.outputs.security_group_ids["redis-prod"]

  rds_instance_class = "db.t4g.small"
  rds_multi_az       = true

  rds_prod_suspension_mode      = var.rds_prod_suspension_mode
  rds_final_snapshot_identifier = var.rds_final_snapshot_identifier
  rds_snapshot_identifier       = var.rds_snapshot_identifier

  redis_node_count              = 2
  redis_snapshot_retention_days = 1

  redis_snapshot_name             = var.redis_snapshot_name
  redis_final_snapshot_identifier = var.redis_final_snapshot_identifier
  redis_auth_token                = var.redis_auth_token
  redis_auth_token_version        = var.redis_auth_token_version
  retention_dry_run               = var.retention_dry_run
  retention_reserved_concurrency  = var.retention_reserved_concurrency
}
