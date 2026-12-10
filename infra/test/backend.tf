terraform {
  backend "s3" {
    region       = "eu-west-3"
    key          = "test/terraform.tfstate"
    encrypt      = true
    use_lockfile = true
  }
}
