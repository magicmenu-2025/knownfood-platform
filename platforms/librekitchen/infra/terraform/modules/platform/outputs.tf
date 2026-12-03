output "name_servers" {
  value = module.dns.name_servers
}

output "hosted_zone_id" {
  value = module.dns.zone_id
}

output "certificate_arn" {
  value = module.dns.certificate_arn
}

output "vpc_id" {
  value = module.network.vpc_id
}

output "private_subnets" {
  value = module.network.private_subnets
}

output "public_subnets" {
  value = module.network.public_subnets
}

output "db_host" {
  value = module.postgres.db_host
}

output "database_secret_arn" {
  value = module.postgres.app_secret_arn
}

output "scoped_token_secret_arn" {
  value = module.postgres.token_secret_arn
}

output "api_repository" {
  value = module.api.repository_url
}

output "web_repository" {
  value = module.web.repository_url
}

output "api_function" {
  value = module.api.function_name
}

output "migration_function" {
  value = module.api.migration_name
}

output "worker_queue_url" {
  value = module.api.queue_url
}

output "telemetry_queue_url" {
  value = module.telemetry.queue_url
}

output "websocket_function" {
  value = module.telemetry.ws_function
}

output "ingest_function" {
  value = module.telemetry.ingest_function
}

output "edge_thing_type" {
  value = module.telemetry.thing_type
}

output "edge_policy" {
  value = module.telemetry.policy_name
}

output "ecs_cluster" {
  value = module.web.cluster
}

output "ecs_service" {
  value = module.web.service
}

output "spec_bucket" {
  value = module.spec.bucket
}

output "spec_distribution_id" {
  value = module.spec.distribution_id
}

output "web_distribution_id" {
  value = module.web.distribution_id
}

output "http_endpoint" {
  value = module.api.api_endpoint
}

output "web_url" {
  value = "https://${var.domain_name}"
}

output "api_health_url" {
  value = "https://api.${var.domain_name}/healthz"
}

output "websocket_url" {
  value = "wss://ws.${var.domain_name}"
}

output "oidc_plan_role" {
  value = module.github.plan_arn
}

output "oidc_apply_role" {
  value = module.github.apply_arn
}

output "oidc_deploy_role" {
  value = module.github.app_deploy_arn
}

output "oidc_spec_role" {
  value = module.github.spec_sync_arn
}

output "alerts_topic" {
  value = module.finops.alerts_topic
}

output "anomaly_monitor_arn" {
  value = module.finops.anomaly_monitor_arn
}
