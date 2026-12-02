variable "env" { type = string }
variable "config" {
  type = object({
    worker_cpu                   = optional(number, 1024)
    worker_memory                = optional(number, 2048)
    worker_ephemeral_storage_gib = optional(number, 30)
    ingest_alert_topic_arn       = optional(string, "")
    enable_offhours_rds_stop     = optional(bool, false)
    account_id                   = string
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
    ingest_batch_size            = optional(number, 1000)
    schedules_enabled            = optional(bool, false)
    feed_secret_arn              = optional(string, "")
  })
}
locals {
  c          = var.config
  name       = "knownfood-${var.env}"
  api_domain = var.env == "prod" ? "api.${local.c.domain}" : "api-${local.c.domain}"
}
module "network" {
  source = "../network"
  name   = local.name
  cidr   = var.env == "prod" ? "10.82.0.0/16" : "10.81.0.0/16"
}
module "database" {
  source                   = "../database"
  name                     = local.name
  private                  = module.network.private
  sg                       = module.network.sg
  instance_class           = local.c.instance_class
  enable_offhours_rds_stop = var.env == "staging" && local.c.enable_offhours_rds_stop
  prod                     = var.env == "prod"
  api_secret_arn           = local.c.api_secret_arn
}
module "datalake" {
  worker_cpu                   = local.c.worker_cpu
  worker_memory                = local.c.worker_memory
  worker_ephemeral_storage_gib = local.c.worker_ephemeral_storage_gib
  alert_topic_arn              = local.c.ingest_alert_topic_arn
  ingest_batch_size            = local.c.ingest_batch_size
  feed_secret                  = local.c.feed_secret_arn
  source                       = "../datalake"
  name                         = local.name
  account                      = local.c.account_id
  public                       = module.network.public
  sg                           = module.network.sg["jobs"]
  image                        = local.c.worker_image
  image_repo_arn               = local.c.worker_repo_arn
  secret                       = local.c.worker_secret_arn
  db_host                      = module.database.host
  schedules_enabled            = local.c.schedules_enabled
  feed_config                  = "s3://${local.name}-${local.c.account_id}-normalized-silver/config/feeds.json"
}
module "api" {
  source     = "../api"
  name       = local.name
  image      = local.c.api_image
  private    = module.network.private
  sg         = module.network.sg["api"]
  secret     = local.c.api_secret_arn
  proxy      = module.database.proxy
  domain     = local.api_domain
  web_domain = local.c.domain
  cert       = local.c.certificate_arn
  zone       = local.c.zone_id
}
variable "prepare_www_transfer" {
  type    = bool
  default = false
}
module "web" {
  prepare_www_transfer = var.prepare_www_transfer
  source               = "../web"
  redirect_www         = var.env == "prod"
  name                 = local.name
  account              = local.c.account_id
  domain               = local.c.domain
  api_domain           = local.api_domain
  cert                 = local.c.certificate_arn
  zone                 = local.c.zone_id
  server_image         = local.c.web_image
}
output "database_host" { value = module.database.host }
output "admin_secret_arn" { value = module.database.admin_secret_arn }
