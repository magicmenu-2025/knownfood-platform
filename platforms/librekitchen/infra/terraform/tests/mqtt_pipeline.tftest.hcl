mock_provider "aws" {}
run "delivery_contract" {
  command = plan
  module { source = "./modules/mqtt_telemetry_pipeline" }
  variables {
    name            = "librekitchen-staging"
    environment     = "staging"
    domain          = "librekitchen.org"
    enabled         = true
    enable_domains  = false
    certificate_arn = "arn:aws:acm:us-east-1:935087864170:certificate/00000000-0000-0000-0000-000000000001"
    subnets         = ["subnet-12345678", "subnet-12345679"]
    lambda_sg       = "sg-12345678"
    app_secret      = "arn:aws:secretsmanager:us-east-1:935087864170:secret:app"
    token_secret    = "arn:aws:secretsmanager:us-east-1:935087864170:secret:token"
    db_host         = "postgres.internal"
    image           = "935087864170.dkr.ecr.us-east-1.amazonaws.com/librekitchen-api-staging:bootstrap"
  }
  assert {
    condition     = aws_lambda_event_source_mapping.telemetry[0].batch_size == 50 && aws_lambda_event_source_mapping.telemetry[0].maximum_batching_window_in_seconds == 5 && one(aws_lambda_event_source_mapping.telemetry[0].scaling_config).maximum_concurrency == 5 && contains(aws_lambda_event_source_mapping.telemetry[0].function_response_types, "ReportBatchItemFailures")
    error_message = "Preserve bounded concurrency and partial batch retries."
  }
  assert {
    condition     = aws_dynamodb_table.connections.billing_mode == "PAY_PER_REQUEST" && one(aws_dynamodb_table.connections.ttl).attribute_name == "expires_at" && one(aws_dynamodb_table.connections.global_secondary_index).name == "twin_id-index" && strcontains(aws_iot_policy.device.policy, "topic/librekitchen/$${iot:Connection.Thing.ThingName}/telemetry")
    error_message = "Constrain device identity and expire WebSocket registrations."
  }
}
