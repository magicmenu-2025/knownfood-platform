resource "aws_iot_thing_type" "gateway" { name = "librekitchen-edge-gateway-${var.environment}" }
locals {
  thing       = "$${iot:Connection.Thing.ThingName}"
  account     = "arn:aws:iot:us-east-1:935087864170"
  log_days    = var.environment == "prod" ? 90 : 14
  callback    = "${replace(aws_apigatewayv2_api.ws.api_endpoint, "wss://", "https://")}/live"
  environment = { DATABASE_SECRET_ARN = var.app_secret, DB_HOST = var.db_host, CONNECTIONS_TABLE = aws_dynamodb_table.connections.name, WS_CALLBACK_URL = local.callback }
}
resource "aws_iot_policy" "device" {
  name = "${var.name}-edge-publish"
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = "iot:Connect", Resource = "${local.account}:client/${local.thing}", Condition = { Bool = { "iot:Connection.Thing.IsAttached" = "true" } } },
  { Effect = "Allow", Action = "iot:Publish", Resource = "${local.account}:topic/librekitchen/${local.thing}/telemetry" }] })
}
resource "aws_sqs_queue" "dead" {
  name                      = "${var.name}-telemetry-dlq"
  message_retention_seconds = 1209600
  sqs_managed_sse_enabled   = true
}
resource "aws_sqs_queue" "telemetry" {
  name                       = "${var.name}-telemetry"
  sqs_managed_sse_enabled    = true
  visibility_timeout_seconds = 365
  redrive_policy             = jsonencode({ deadLetterTargetArn = aws_sqs_queue.dead.arn, maxReceiveCount = 5 })
}
locals { rule_name = replace("${var.name}_telemetry", "-", "_") }
resource "aws_iam_role" "rule" {
  permissions_boundary = "arn:aws:iam::935087864170:policy/${var.name}-runtime-boundary"
  name                 = "${var.name}-iot-rule"
  assume_role_policy   = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "iot.amazonaws.com" }, Condition = { StringEquals = { "aws:SourceAccount" = "935087864170" }, ArnEquals = { "aws:SourceArn" = "${local.account}:rule/${local.rule_name}" } } }] })
}
resource "aws_iam_role_policy" "send" {
  role   = aws_iam_role.rule.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Action = "sqs:SendMessage", Resource = aws_sqs_queue.telemetry.arn }] })
}
resource "aws_iot_topic_rule" "telemetry" {
  name        = local.rule_name
  enabled     = true
  sql_version = "2016-03-23"
  sql         = "SELECT *, topic(2) AS twin_id, timestamp() AS broker_ts FROM 'librekitchen/+/telemetry' WHERE isUndefined(twin_id) OR twin_id = topic(2)"
  sqs {
    queue_url  = aws_sqs_queue.telemetry.url
    role_arn   = aws_iam_role.rule.arn
    use_base64 = false
  }
  depends_on = [aws_iam_role_policy.send]
}
resource "aws_dynamodb_table" "connections" {
  name         = "${var.name}-connections"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "connection_id"
  attribute {
    name = "connection_id"
    type = "S"
  }
  attribute {
    name = "twin_id"
    type = "S"
  }
  global_secondary_index {
    name = "twin_id-index"
    key_schema {
      attribute_name = "twin_id"
      key_type       = "HASH"
    }
    projection_type = "ALL"
  }
  ttl {
    attribute_name = "expires_at"
    enabled        = true
  }
}
resource "aws_apigatewayv2_api" "ws" {
  name                       = "${var.name}-ws"
  protocol_type              = "WEBSOCKET"
  route_selection_expression = "$request.body.action"
}
resource "aws_apigatewayv2_stage" "ws" {
  api_id      = aws_apigatewayv2_api.ws.id
  name        = "live"
  auto_deploy = true
}
module "socket" {
  source         = "../lambda_service"
  name           = "${var.name}-ws"
  enabled        = var.enabled
  image          = var.image
  handler        = "app.aws_runtime.websocket_handler"
  subnets        = var.subnets
  security_group = var.lambda_sg
  log_days       = local.log_days
  environment    = merge(local.environment, { SCOPED_TOKEN_SECRET_ARN = var.token_secret })
  permissions = jsonencode([
    { Effect = "Allow", Action = "secretsmanager:GetSecretValue", Resource = [var.app_secret, var.token_secret] },
  { Effect = "Allow", Action = ["dynamodb:PutItem", "dynamodb:DeleteItem"], Resource = aws_dynamodb_table.connections.arn }])
}
resource "aws_apigatewayv2_integration" "ws" {
  count              = var.enabled ? 1 : 0
  api_id             = aws_apigatewayv2_api.ws.id
  integration_type   = "AWS_PROXY"
  integration_method = "POST"
  integration_uri    = module.socket.invoke_arn
}
resource "aws_apigatewayv2_route" "ws" {
  for_each  = var.enabled ? toset(["$connect", "$disconnect", "$default"]) : toset([])
  api_id    = aws_apigatewayv2_api.ws.id
  route_key = each.key
  target    = "integrations/${aws_apigatewayv2_integration.ws[0].id}"
}
resource "aws_lambda_permission" "ws" {
  count         = var.enabled ? 1 : 0
  action        = "lambda:InvokeFunction"
  function_name = trimsuffix(module.socket.alias_arn, ":live")
  qualifier     = "live"
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.ws.execution_arn}/live/*"
}
module "ingest" {
  source         = "../lambda_service"
  name           = "${var.name}-ingest"
  enabled        = var.enabled
  image          = var.image
  handler        = "app.aws_runtime.ingest_handler"
  subnets        = var.subnets
  security_group = var.lambda_sg
  log_days       = local.log_days
  timeout        = 60
  environment    = local.environment
  permissions = jsonencode([
    { Effect = "Allow", Action = "secretsmanager:GetSecretValue", Resource = var.app_secret },
    { Effect = "Allow", Action = ["sqs:GetQueueAttributes", "sqs:ReceiveMessage", "sqs:DeleteMessage"], Resource = aws_sqs_queue.telemetry.arn },
    { Effect = "Allow", Action = "dynamodb:Query", Resource = "${aws_dynamodb_table.connections.arn}/index/twin_id-index" },
    { Effect = "Allow", Action = "dynamodb:DeleteItem", Resource = aws_dynamodb_table.connections.arn },
  { Effect = "Allow", Action = "execute-api:ManageConnections", Resource = "${aws_apigatewayv2_api.ws.execution_arn}/live/POST/@connections/*" }])
}
resource "aws_lambda_event_source_mapping" "telemetry" {
  count                              = var.enabled ? 1 : 0
  event_source_arn                   = aws_sqs_queue.telemetry.arn
  function_name                      = module.ingest.alias_arn
  batch_size                         = 50
  maximum_batching_window_in_seconds = 5
  function_response_types            = ["ReportBatchItemFailures"]
  scaling_config { maximum_concurrency = 5 }
}

resource "aws_apigatewayv2_domain_name" "ws" {
  count       = var.enable_domains ? 1 : 0
  domain_name = "ws.${var.domain}"
  domain_name_configuration {
    certificate_arn = var.certificate_arn
    endpoint_type   = "REGIONAL"
    security_policy = "TLS_1_2"
  }
}
resource "aws_apigatewayv2_api_mapping" "ws" {
  count       = var.enable_domains ? 1 : 0
  api_id      = aws_apigatewayv2_api.ws.id
  domain_name = aws_apigatewayv2_domain_name.ws[0].id
  stage       = aws_apigatewayv2_stage.ws.id
}
