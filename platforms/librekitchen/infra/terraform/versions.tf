terraform {
  required_version = ">= 1.10.0"
  required_providers {
    aws    = { source = "hashicorp/aws", version = "~> 6.0" }
    random = { source = "hashicorp/random", version = "~> 3.6" }
  }

}
provider "aws" {
  region              = "us-east-1"
  allowed_account_ids = ["935087864170"]
  default_tags {
    tags = { Project = "librekitchen", Ecosystem = "openfood", Environment = var.environment, ManagedBy = "terraform" }
  }
}
