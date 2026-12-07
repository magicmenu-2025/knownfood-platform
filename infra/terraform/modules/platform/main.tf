variable "env" { type = string }
variable "config" {
  type = object({
    worker_cpu                      = optional(number, 1024)
    worker_memory                   = optional(number, 2048)
    worker_ephemeral_storage_gib    = optional(number, 30)
    ingest_alert_topic_arn          = optional(string, "")
    enable_offhours_rds_stop        = optional(bool, false)
    account_id                      = string
    zone_id                         = string
    certificate_arn                 = string
    domain                          = string
    food_api_upstream_url           = optional(string)
    api_domain                      = optional(string)
    mcp_domain                      = optional(string, "mcp.knowing.food")
    stream_domain                   = optional(string, "stream.knowing.food")
    contact_email                   = optional(string, "hello@knowing.food")
    redirect_zones                  = optional(map(string), {})
    web_domain                      = optional(string)
    web_zone_id                     = optional(string)
    web_certificate_arn             = optional(string)
    kitchen_api_upstream_url        = optional(string)
    librekitchen_api_url            = optional(string, "https://api.librekitchen.org")
    librekitchen_ws_url             = optional(string, "wss://ws.librekitchen.org")
    librekitchen_ws_transport       = optional(string, "apigateway")
    librekitchen_mock_mode          = optional(bool, false)
    knownfood_offers_api_url        = optional(string, "")
    reservation_partners_secret_arn = optional(string, "")
    api_image                       = string
    worker_image                    = string
    worker_repo_arn                 = string
    web_image                       = string
    api_secret_arn                  = string
    worker_secret_arn               = string
    instance_class                  = optional(string, "db.t4g.medium")
    ingest_batch_size               = optional(number, 1000)
    schedules_enabled               = optional(bool, false)
    feed_secret_arn                 = optional(string, "")
  })
  validation {
    condition = (
      alltrue([for value in [var.config.web_domain, var.config.web_zone_id, var.config.web_certificate_arn] : value == null]) ||
      alltrue([for value in [var.config.web_domain, var.config.web_zone_id, var.config.web_certificate_arn] : try(trimspace(value) != "", false)])
    )
    error_message = "Set web_domain, web_zone_id and web_certificate_arn together to nonempty values, or omit all three to retain the existing web domain."
  }
  validation {
    condition     = var.config.web_certificate_arn == null || can(regex("^arn:aws:acm:us-east-1:${var.config.account_id}:certificate/[A-Za-z0-9-]+$", var.config.web_certificate_arn))
    error_message = "The optional web certificate must be a us-east-1 ACM certificate owned by the KnownFood account."
  }
}
locals {
  c                   = var.config
  name                = "knownfood-${var.env}"
  api_domain          = coalesce(local.c.api_domain, var.env == "prod" ? "api.${local.c.domain}" : "api-${local.c.domain}")
  web_domain          = coalesce(local.c.web_domain, local.c.domain)
  web_zone_id         = coalesce(local.c.web_zone_id, local.c.zone_id)
  web_certificate_arn = coalesce(local.c.web_certificate_arn, local.c.certificate_arn)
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
  web_domain = local.web_domain
  cert       = local.c.certificate_arn
  zone       = local.c.zone_id
}
variable "prepare_www_transfer" {
  type    = bool
  default = false
}
module "web" {
  prepare_www_transfer            = var.prepare_www_transfer
  source                          = "../web"
  redirect_www                    = var.env == "prod"
  name                            = local.name
  account                         = local.c.account_id
  domain                          = local.web_domain
  api_domain                      = local.api_domain
  cert                            = local.web_certificate_arn
  zone                            = local.web_zone_id
  server_image                    = local.c.web_image
  food_api_upstream_url           = local.c.food_api_upstream_url
  mcp_domain                      = local.c.mcp_domain
  stream_domain                   = local.c.stream_domain
  contact_email                   = local.c.contact_email
  redirect_zones                  = local.c.redirect_zones
  librekitchen_api_url            = local.c.kitchen_api_upstream_url != null ? local.c.kitchen_api_upstream_url : local.c.librekitchen_api_url
  librekitchen_ws_url             = local.c.librekitchen_ws_url
  librekitchen_ws_transport       = local.c.librekitchen_ws_transport
  librekitchen_mock_mode          = local.c.librekitchen_mock_mode
  knownfood_offers_api_url        = local.c.knownfood_offers_api_url
  reservation_partners_secret_arn = local.c.reservation_partners_secret_arn
}
output "database_host" { value = module.database.host }
output "admin_secret_arn" { value = module.database.admin_secret_arn }
