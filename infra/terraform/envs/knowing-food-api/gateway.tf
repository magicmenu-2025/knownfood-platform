variable "gateway_zip" {
  type        = string
  description = "Linux Python 3.11 ZIP built by tools/package_gateway.py"
}

locals {
  gateway = "knowing-food-unified-api"
}

resource "aws_cloudwatch_log_group" "gateway" {
  name              = "/aws/lambda/${local.gateway}"
  retention_in_days = 30
}

resource "aws_dynamodb_table" "demo" {
  name         = "knowing-food-physics-demo-usage"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "id"
  attribute {
    name = "id"
    type = "S"
  }
  ttl {
    attribute_name = "expires_at"
    enabled        = true
  }
}

resource "aws_iam_role" "gateway" {
  name               = local.gateway
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" }, Action = "sts:AssumeRole" }] })
}

resource "aws_iam_role_policy" "gateway" {
  role = aws_iam_role.gateway.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${aws_cloudwatch_log_group.gateway.arn}:*" },
    { Effect = "Allow", Action = "dynamodb:UpdateItem", Resource = aws_dynamodb_table.demo.arn },
    { Effect = "Allow", Action = ["dynamodb:PutItem", "dynamodb:GetItem"], Resource = aws_dynamodb_table.demo.arn,
    Condition = { "ForAllValues:StringLike" = { "dynamodb:LeadingKeys" = ["job/*"] } } },
    { Effect = "Allow", Action = "lambda:InvokeFunction", Resource = "arn:aws:lambda:us-east-1:908244053445:function:knowing-food-physics-worker" },
    { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${aws_cloudwatch_log_group.worker.arn}:*" },
    { Effect = "Allow", Action = "bedrock:InvokeModel", Resource = concat(
      ["arn:aws:bedrock:us-east-1:908244053445:inference-profile/us.amazon.nova-pro-v1:0"],
      [for region in ["us-east-1", "us-east-2", "us-west-2"] : "arn:aws:bedrock:${region}::foundation-model/amazon.nova-pro-v1:0"]
    ) }
  ] })
}

resource "aws_lambda_function" "gateway" {
  function_name    = local.gateway
  filename         = var.gateway_zip
  source_code_hash = filebase64sha256(var.gateway_zip)
  role             = aws_iam_role.gateway.arn
  handler          = "services.gateway.main.handler"
  runtime          = "python3.11"
  architectures    = ["x86_64"]
  memory_size      = 1024
  timeout          = 29
  publish          = true
  environment {
    variables = {
      DIET_API_ORIGIN    = aws_apigatewayv2_api.diet_origin.api_endpoint
      FOOD_ORIGIN        = "https://xhtc40zn6j.execute-api.us-east-1.amazonaws.com"
      KITCHEN_ORIGIN     = "https://e891v7h9v0.execute-api.us-east-1.amazonaws.com"
      PHYSICS_WORKER     = aws_lambda_function.worker.function_name
      PHYSICS_MODEL_ID   = "us.amazon.nova-pro-v1:0"
      PHYSICS_DEMO_TABLE = aws_dynamodb_table.demo.name
    }
  }
  depends_on = [aws_iam_role_policy.gateway]
}
resource "aws_lambda_alias" "live" {
  name             = "live"
  function_name    = aws_lambda_function.gateway.function_name
  function_version = aws_lambda_function.gateway.version
}
resource "aws_apigatewayv2_api" "gateway" {
  name          = local.gateway
  protocol_type = "HTTP"
}
resource "aws_apigatewayv2_integration" "gateway" {
  api_id                 = aws_apigatewayv2_api.gateway.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_alias.live.invoke_arn
  payload_format_version = "2.0"
  timeout_milliseconds   = 30000
}
resource "aws_apigatewayv2_route" "gateway" {
  api_id    = aws_apigatewayv2_api.gateway.id
  route_key = "$default"
  target    = "integrations/${aws_apigatewayv2_integration.gateway.id}"
}
resource "aws_apigatewayv2_stage" "gateway" {
  api_id      = aws_apigatewayv2_api.gateway.id
  name        = "$default"
  auto_deploy = true
  default_route_settings {
    throttling_burst_limit = 100
    throttling_rate_limit  = 50
  }
}
resource "aws_lambda_permission" "gateway" {
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.gateway.function_name
  qualifier     = aws_lambda_alias.live.name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.gateway.execution_arn}/*"
}

resource "aws_apigatewayv2_domain_name" "api" {
  domain_name = local.domain
  domain_name_configuration {
    certificate_arn = aws_acm_certificate_validation.api.certificate_arn
    endpoint_type   = "REGIONAL"
    security_policy = "TLS_1_2"
  }
}
resource "aws_apigatewayv2_api_mapping" "api" {
  api_id      = aws_apigatewayv2_api.gateway.id
  domain_name = aws_apigatewayv2_domain_name.api.id
  stage       = aws_apigatewayv2_stage.gateway.id
}
resource "aws_route53_record" "api" {
  zone_id = data.aws_route53_zone.site.zone_id
  name    = local.domain
  type    = "A"
  alias {
    name                   = aws_apigatewayv2_domain_name.api.domain_name_configuration[0].target_domain_name
    zone_id                = aws_apigatewayv2_domain_name.api.domain_name_configuration[0].hosted_zone_id
    evaluate_target_health = false
  }
}

resource "aws_cloudwatch_log_group" "worker" {
  name              = "/aws/lambda/knowing-food-physics-worker"
  retention_in_days = 30
}
resource "aws_lambda_function" "worker" {
  function_name    = "knowing-food-physics-worker"
  filename         = var.gateway_zip
  source_code_hash = filebase64sha256(var.gateway_zip)
  role             = aws_iam_role.gateway.arn
  handler          = "services.gateway.jobs.worker"
  runtime          = "python3.11"
  architectures    = ["x86_64"]
  memory_size      = 1024
  timeout          = 180
  environment {
    variables = {
      PHYSICS_MODEL_ID   = "us.amazon.nova-pro-v1:0"
      PHYSICS_DEMO_TABLE = aws_dynamodb_table.demo.name
      FOOD_ORIGIN        = "https://xhtc40zn6j.execute-api.us-east-1.amazonaws.com"
      KITCHEN_ORIGIN     = "https://e891v7h9v0.execute-api.us-east-1.amazonaws.com"
    }
  }
  depends_on = [aws_iam_role_policy.gateway]
}
resource "aws_lambda_function_event_invoke_config" "worker" {
  function_name                = aws_lambda_function.worker.function_name
  maximum_retry_attempts       = 0
  maximum_event_age_in_seconds = 60
}
