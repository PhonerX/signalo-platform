terraform {
  required_version = "= 1.17.3"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "6.75.0"
    }
  }
}

provider "aws" {
  region = "eu-west-3"

  default_tags {
    tags = {
      Project     = "Signalo"
      ManagedBy   = "Terraform"
      Scope       = "Test"
      Environment = "test"
    }
  }
}
