output "repository_url" {
  value = module.repository.url
}

output "repository_arn" {
  value = module.repository.arn
}

output "function_name" {
  value = module.api.name
}

output "migration_name" {
  value = module.migrate.name
}

output "api_endpoint" {
  value = aws_apigatewayv2_api.http.api_endpoint
}

output "queue_url" {
  value = aws_sqs_queue.worker.url
}

output "alias" {
  value = try({ name = aws_apigatewayv2_domain_name.http[0].domain_name_configuration[0].target_domain_name, zone_id = aws_apigatewayv2_domain_name.http[0].domain_name_configuration[0].hosted_zone_id }, null)
}
