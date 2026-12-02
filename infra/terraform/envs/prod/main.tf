terraform {
  required_version = ">= 1.6, < 2.0"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 6.0" }
  }
  # Supply the bootstrapped state bucket and DynamoDB lock table at init.
  backend "s3" {
    region  = "us-east-1"
    key     = "knownfood/prod/terraform.tfstate"
    encrypt = true
  }
}
variable "config" {
  type = object({
    account_id                   = string
    magicmenu_account_id         = string
    zone_id                      = string
    certificate_arn              = string
    domain                       = string
    api_image                    = string
    worker_image                 = string
    worker_repo_arn              = string
    web_image                    = string
    api_secret_arn               = string
    worker_secret_arn            = string
    instance_class               = optional(string, "db.t4g.medium")
    worker_cpu                   = optional(number, 1024)
    worker_memory                = optional(number, 2048)
    worker_ephemeral_storage_gib = optional(number, 30)
    ingest_alert_topic_arn       = optional(string, "")
    ingest_batch_size            = optional(number, 1000)
    schedules_enabled            = optional(bool, false)
    feed_secret_arn              = optional(string, "")
  })
  validation {
    condition     = can(regex("^[0-9]{12}$", var.config.account_id)) && can(regex("^[0-9]{12}$", var.config.magicmenu_account_id)) && var.config.account_id != var.config.magicmenu_account_id
    error_message = "Supply distinct verified KnownFood and MagicMenu account IDs."
  }
  validation {
    condition = alltrue([for image in [var.config.api_image, var.config.worker_image, var.config.web_image] :
    startswith(image, "${var.config.account_id}.dkr.ecr.us-east-1.amazonaws.com/") && can(regex("@sha256:[0-9a-f]{64}$", image))])
    error_message = "Use immutable image digests in KnownFood-owned us-east-1 ECR repositories."
  }
  validation {
    condition = alltrue([for arn in compact([var.config.api_secret_arn, var.config.worker_secret_arn, var.config.feed_secret_arn]) :
    startswith(arn, "arn:aws:secretsmanager:us-east-1:${var.config.account_id}:secret:")]) && var.config.api_secret_arn != var.config.worker_secret_arn
    error_message = "Use distinct application and ingestion credentials owned by the KnownFood account."
  }
}
provider "aws" {
  region              = "us-east-1"
  allowed_account_ids = [var.config.account_id]
  default_tags {
    tags = { Project = "knownfood", Environment = "prod", BillingEntity = "knownfood-nonprofit" }
  }
}
variable "prepare_www_transfer" {
  type    = bool
  default = false
}
module "platform" {
  prepare_www_transfer = var.prepare_www_transfer
  source               = "../../modules/platform"
  env                  = "prod"
  config               = var.config
}
output "database_host" { value = module.platform.database_host }
output "admin_secret_arn" { value = module.platform.admin_secret_arn }
