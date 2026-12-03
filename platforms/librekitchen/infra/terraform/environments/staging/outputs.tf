output "name_servers" {
  value = module.platform.name_servers
}

output "hosted_zone_id" {
  value = module.platform.hosted_zone_id
}

output "certificate_arn" {
  value = module.platform.certificate_arn
}

output "vpc_id" {
  value = module.platform.vpc_id
}

output "private_subnets" {
  value = module.platform.private_subnets
}

output "public_subnets" {
  value = module.platform.public_subnets
}

output "db_host" {
  value = module.platform.db_host
}

output "database_secret_arn" {
  value = module.platform.database_secret_arn
}

output "scoped_token_secret_arn" {
  value = module.platform.scoped_token_secret_arn
}

output "api_repository" {
  value = module.platform.api_repository
}

output "web_repository" {
  value = module.platform.web_repository
}

output "api_function" {
  value = module.platform.api_function
}

output "migration_function" {
  value = module.platform.migration_function
}

output "worker_queue_url" {
  value = module.platform.worker_queue_url
}

output "telemetry_queue_url" {
  value = module.platform.telemetry_queue_url
}

output "websocket_function" {
  value = module.platform.websocket_function
}

output "ingest_function" {
  value = module.platform.ingest_function
}

output "edge_thing_type" {
  value = module.platform.edge_thing_type
}

output "edge_policy" {
  value = module.platform.edge_policy
}

output "ecs_cluster" {
  value = module.platform.ecs_cluster
}

output "ecs_service" {
  value = module.platform.ecs_service
}

output "spec_bucket" {
  value = module.platform.spec_bucket
}

output "spec_distribution_id" {
  value = module.platform.spec_distribution_id
}

output "web_distribution_id" {
  value = module.platform.web_distribution_id
}

output "http_endpoint" {
  value = module.platform.http_endpoint
}

output "web_url" {
  value = module.platform.web_url
}

output "api_health_url" {
  value = module.platform.api_health_url
}

output "websocket_url" {
  value = module.platform.websocket_url
}

output "oidc_plan_role" {
  value = module.platform.oidc_plan_role
}

output "oidc_apply_role" {
  value = module.platform.oidc_apply_role
}

output "oidc_deploy_role" {
  value = module.platform.oidc_deploy_role
}

output "oidc_spec_role" {
  value = module.platform.oidc_spec_role
}

output "alerts_topic" {
  value = module.platform.alerts_topic
}

output "anomaly_monitor_arn" {
  value = module.platform.anomaly_monitor_arn
}
