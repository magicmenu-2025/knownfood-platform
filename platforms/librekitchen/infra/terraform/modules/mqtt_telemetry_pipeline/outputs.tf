output "connections_arn" {
  value = aws_dynamodb_table.connections.arn
}

output "connections_name" {
  value = aws_dynamodb_table.connections.name
}

output "ws_execution_arn" {
  value = aws_apigatewayv2_api.ws.execution_arn
}

output "callback_url" {
  value = local.callback
}

output "queue_url" {
  value = aws_sqs_queue.telemetry.url
}

output "policy_name" {
  value = aws_iot_policy.device.name
}

output "thing_type" {
  value = aws_iot_thing_type.gateway.name
}

output "ws_function" {
  value = module.socket.name
}

output "ingest_function" {
  value = module.ingest.name
}

output "alias" {
  value = try({ name = aws_apigatewayv2_domain_name.ws[0].domain_name_configuration[0].target_domain_name, zone_id = aws_apigatewayv2_domain_name.ws[0].domain_name_configuration[0].hosted_zone_id }, null)
}
