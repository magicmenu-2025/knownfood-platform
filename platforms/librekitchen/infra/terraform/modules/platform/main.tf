locals {
  name       = "librekitchen-${var.environment}"
  production = var.environment == "prod"
}
module "network" {
  source   = "../network"
  name     = local.name
  cidr     = var.vpc_cidr
  nat_mode = var.nat_mode
}
module "postgres" {
  source           = "../postgres16"
  name             = local.name
  production       = local.production
  instance_class   = var.db_instance_class
  enable_rds_proxy = var.enable_rds_proxy
  vpc_id           = module.network.vpc_id
  subnets          = module.network.private_subnets
  lambda_sg        = module.network.lambda_sg
  ecs_sg           = module.network.ecs_sg
}
module "dns" {
  source                     = "../dns_librekitchen"
  domain                     = var.domain_name
  enable_dns_validation_wait = var.enable_dns_validation_wait
  aliases                    = merge({ api = module.api.alias, ws = module.telemetry.alias, spec = module.spec.alias }, var.enable_compute && var.enable_ecs_web ? { apex = module.web.alias, www = module.web.alias } : {})
}
module "spec" {
  source          = "../spec_cdn"
  name            = local.name
  domain          = var.domain_name
  enable_domains  = var.enable_dns_validation_wait
  certificate_arn = module.dns.certificate_arn
}
module "api" {
  source               = "../fastapi_lambda_api"
  name                 = local.name
  environment          = var.environment
  enabled              = var.enable_compute
  domain               = var.domain_name
  enable_domains       = var.enable_dns_validation_wait
  certificate_arn      = module.dns.certificate_arn
  subnets              = module.network.private_subnets
  lambda_sg            = module.network.lambda_sg
  app_secret           = module.postgres.app_secret_arn
  token_secret         = module.postgres.token_secret_arn
  db_host              = module.postgres.db_host
  direct_db_host       = module.postgres.direct_db_host
  master_secret        = module.postgres.master_secret_arn
  image                = var.api_image
  knownfood_url        = var.knownfood_api_url
  reserved_concurrency = var.reserved_concurrent_executions
  connections_arn      = module.telemetry.connections_arn
  connections_name     = module.telemetry.connections_name
  ws_execution_arn     = module.telemetry.ws_execution_arn
  callback_url         = module.telemetry.callback_url
}
module "telemetry" {
  source          = "../mqtt_telemetry_pipeline"
  name            = local.name
  environment     = var.environment
  enabled         = var.enable_compute
  domain          = var.domain_name
  enable_domains  = var.enable_dns_validation_wait
  certificate_arn = module.dns.certificate_arn
  subnets         = module.network.private_subnets
  lambda_sg       = module.network.lambda_sg
  app_secret      = module.postgres.app_secret_arn
  token_secret    = module.postgres.token_secret_arn
  db_host         = module.postgres.db_host
  image           = "${module.api.repository_url}${var.api_image}"
}
module "web" {
  source          = "../ecs_fargate_web"
  enabled         = var.enable_compute && var.enable_ecs_web
  enable_domains  = var.enable_dns_validation_wait
  name            = local.name
  environment     = var.environment
  domain          = var.domain_name
  certificate_arn = module.dns.certificate_arn
  image           = var.web_image
  knownfood_url   = var.knownfood_api_url
  vpc_id          = module.network.vpc_id
  public_subnets  = module.network.public_subnets
  private_subnets = module.network.private_subnets
  ecs_sg          = module.network.ecs_sg
}
module "finops" {
  source               = "../finops_guardrails"
  name                 = local.name
  email                = var.alert_email
  budget               = local.production ? 500 : 100
  anomaly_threshold    = local.production ? 50 : 15
  existing_monitor_arn = var.existing_anomaly_monitor_arn
}
module "github" {
  source               = "../github_oidc_roles"
  environment          = var.environment
  repos                = var.repos
  domain               = var.domain_name
  create_oidc_provider = var.create_oidc_provider
  manage_plan_role     = var.manage_plan_role
  spec_bucket_arn      = module.spec.bucket_arn
  spec_distribution_id = module.spec.distribution_id
}
