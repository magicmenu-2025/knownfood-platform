# api.knownfood.org retains its legacy diet relay. Give the unified gateway a
# native HTTPS origin for the metered clinical API that cannot route back to it.
data "aws_lambda_function" "diet_backend" {
  function_name = "knownfood-prod"
}

resource "aws_apigatewayv2_api" "diet_origin" {
  name          = "knownfood-prod-diet-origin"
  protocol_type = "HTTP"
}

resource "aws_apigatewayv2_integration" "diet_origin" {
  api_id                 = aws_apigatewayv2_api.diet_origin.id
  integration_type       = "AWS_PROXY"
  integration_uri        = data.aws_lambda_function.diet_backend.invoke_arn
  payload_format_version = "2.0"
  timeout_milliseconds   = 30000
}

resource "aws_apigatewayv2_route" "diet_origin" {
  for_each  = toset(["GET /v1/diets", "GET /v1/diets/{slug}", "POST /v1/diets/{proxy+}"])
  api_id    = aws_apigatewayv2_api.diet_origin.id
  route_key = each.value
  target    = "integrations/${aws_apigatewayv2_integration.diet_origin.id}"
}

resource "aws_apigatewayv2_stage" "diet_origin" {
  api_id      = aws_apigatewayv2_api.diet_origin.id
  name        = "$default"
  auto_deploy = true
  default_route_settings {
    throttling_burst_limit = 100
    throttling_rate_limit  = 50
  }
}

resource "aws_lambda_permission" "diet_origin" {
  statement_id  = "AllowDietOriginGateway"
  action        = "lambda:InvokeFunction"
  function_name = data.aws_lambda_function.diet_backend.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.diet_origin.execution_arn}/$default/*/v1/diets*"
}
