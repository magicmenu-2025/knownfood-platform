module "repository" {
  source = "../ecr"
  name   = "librekitchen-api-${var.environment}"
}
resource "aws_sqs_queue" "dead" {
  name                      = "librekitchen-dag-worker-${var.environment}-dlq"
  message_retention_seconds = 1209600
  sqs_managed_sse_enabled   = true
}
resource "aws_sqs_queue" "worker" {
  name                       = "librekitchen-dag-worker-${var.environment}"
  sqs_managed_sse_enabled    = true
  visibility_timeout_seconds = 180
  redrive_policy             = jsonencode({ deadLetterTargetArn = aws_sqs_queue.dead.arn, maxReceiveCount = 5 })
}
locals {
  log_days = var.environment == "prod" ? 90 : 14
  image    = "${module.repository.url}${var.image}"
}
module "api" {
  source         = "../lambda_service"
  enabled        = var.enabled
  name           = "${var.name}-api"
  image          = local.image
  handler        = "app.lambda_handler.handler"
  subnets        = var.subnets
  security_group = var.lambda_sg
  log_days       = local.log_days
  concurrency    = var.reserved_concurrency
  environment    = { DATABASE_SECRET_ARN = var.app_secret, SCOPED_TOKEN_SECRET_ARN = var.token_secret, DB_HOST = var.db_host, KNOWNFOOD_API_URL = var.knownfood_url, DAG_WORKER_QUEUE_URL = aws_sqs_queue.worker.url, CONNECTIONS_TABLE = var.connections_name, WS_CALLBACK_URL = var.callback_url }
  permissions = jsonencode([
    { Effect = "Allow", Action = "secretsmanager:GetSecretValue", Resource = [var.app_secret, var.token_secret] },
    { Effect = "Allow", Action = ["sqs:SendMessage", "sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"], Resource = aws_sqs_queue.worker.arn },
    { Effect = "Allow", Action = "dynamodb:Query", Resource = "${var.connections_arn}/index/twin_id-index" },
    { Effect = "Allow", Action = "dynamodb:DeleteItem", Resource = var.connections_arn },
  { Effect = "Allow", Action = "execute-api:ManageConnections", Resource = "${var.ws_execution_arn}/live/POST/@connections/*" }])
}
module "migrate" {
  source         = "../lambda_service"
  enabled        = var.enabled
  name           = "${var.name}-migrate"
  image          = local.image
  handler        = "app.aws_runtime.migrate_handler"
  subnets        = var.subnets
  security_group = var.lambda_sg
  log_days       = local.log_days
  timeout        = 300
  concurrency    = var.reserved_concurrency == -1 ? -1 : 1
  environment    = { DATABASE_SECRET_ARN = var.app_secret, MASTER_SECRET_ARN = var.master_secret, DB_HOST = var.direct_db_host }
  permissions    = jsonencode([{ Effect = "Allow", Action = "secretsmanager:GetSecretValue", Resource = [var.app_secret, var.master_secret] }])
}
resource "aws_apigatewayv2_api" "http" {
  name          = "${var.name}-api"
  protocol_type = "HTTP"
  cors_configuration {
    allow_origins = ["https://${var.domain}", "https://www.${var.domain}"]
    allow_headers = ["Content-Type", "X-API-Key"]
    allow_methods = ["GET", "POST", "PATCH", "OPTIONS"]
    max_age       = 600
  }
}
resource "aws_cloudwatch_log_group" "http" {
  name              = "/aws/apigateway/${var.name}-api"
  retention_in_days = local.log_days
}
resource "aws_apigatewayv2_stage" "http" {
  api_id      = aws_apigatewayv2_api.http.id
  name        = "$default"
  auto_deploy = true
  default_route_settings {
    throttling_rate_limit  = 50
    throttling_burst_limit = 100
  }
  access_log_settings {
    destination_arn = aws_cloudwatch_log_group.http.arn
    format          = jsonencode({ requestId = "$context.requestId", route = "$context.routeKey", status = "$context.status", latency = "$context.responseLatency" })
  }
}
resource "aws_apigatewayv2_integration" "http" {
  count                  = var.enabled ? 1 : 0
  api_id                 = aws_apigatewayv2_api.http.id
  integration_type       = "AWS_PROXY"
  integration_uri        = module.api.invoke_arn
  payload_format_version = "2.0"
  timeout_milliseconds   = 29000
}
resource "aws_apigatewayv2_route" "http" {
  count     = var.enabled ? 1 : 0
  api_id    = aws_apigatewayv2_api.http.id
  route_key = "$default"
  target    = "integrations/${aws_apigatewayv2_integration.http[0].id}"
}
resource "aws_lambda_permission" "http" {
  count         = var.enabled ? 1 : 0
  action        = "lambda:InvokeFunction"
  function_name = trimsuffix(module.api.alias_arn, ":live")
  qualifier     = "live"
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.http.execution_arn}/*"
}

resource "aws_apigatewayv2_domain_name" "http" {
  count       = var.enable_domains ? 1 : 0
  domain_name = "api.${var.domain}"
  domain_name_configuration {
    certificate_arn = var.certificate_arn
    endpoint_type   = "REGIONAL"
    security_policy = "TLS_1_2"
  }
}
resource "aws_apigatewayv2_api_mapping" "http" {
  count       = var.enable_domains ? 1 : 0
  api_id      = aws_apigatewayv2_api.http.id
  domain_name = aws_apigatewayv2_domain_name.http[0].id
  stage       = aws_apigatewayv2_stage.http.id
}
