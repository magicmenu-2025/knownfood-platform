# Initialize one state per owning account. The original distributions and origins
# stay in their existing states; attach the published version using attach_edge.py.
terraform {
  required_version = ">= 1.9, < 2.0"
  required_providers {
    aws     = { source = "hashicorp/aws", version = "~> 6.0" }
    archive = { source = "hashicorp/archive", version = "~> 2.4" }
  }
  backend "s3" {
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true
  }
}
variable "owner" {
  type = string
  validation {
    condition     = contains(["food", "kitchen"], var.owner)
    error_message = "Select the food or kitchen account."
  }
}
locals {
  food       = var.owner == "food"
  account    = local.food ? "908244053445" : "935087864170"
  api_id     = local.food ? "xhtc40zn6j" : "e891v7h9v0"
  legacy_api = local.food ? "api.knownfood.org" : "api.librekitchen.org"
  families   = local.food ? toset(["dags", "diets", "twins", "runs", "telemetry", "physics", "compile", "personas", "pull-requests", "reservations", "revisions", "sourcing"]) : toset(["keys", "physics", "search", "products", "recalls", "resolve", "reviews", "sitemap", "stats"])
  routes     = setunion(toset(flatten([for f in local.families : ["ANY /v1/${f}", "ANY /v1/${f}/{proxy+}"]])), local.food ? toset([]) : toset(["POST /v1/dags/synthesize"]))
}
provider "aws" {
  region              = "us-east-1"
  allowed_account_ids = [local.account]
}

data "archive_file" "edge" {
  type        = "zip"
  source_file = "${path.module}/redirect.js"
  output_path = "${path.root}/.terraform/legacy-redirect.zip"
}
resource "aws_iam_role" "edge" {
  name               = "knowing-food-legacy-edge"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = ["lambda.amazonaws.com", "edgelambda.amazonaws.com"] }, Action = "sts:AssumeRole" }] })
}
resource "aws_lambda_function" "edge" {
  function_name    = "knowing-food-legacy-redirect"
  role             = aws_iam_role.edge.arn
  handler          = "redirect.handler"
  runtime          = "nodejs22.x"
  filename         = data.archive_file.edge.output_path
  source_code_hash = data.archive_file.edge.output_base64sha256
  publish          = true
  memory_size      = 128
  timeout          = 3
}

# Existing native routes retain their original signing, response and metering contracts.
# Add only the sibling service's routes and the new physics surface.
resource "aws_apigatewayv2_integration" "proxy" {
  api_id                 = local.api_id
  integration_type       = "HTTP_PROXY"
  integration_method     = "ANY"
  integration_uri        = "https://api.knowing.food"
  payload_format_version = "1.0"
  timeout_milliseconds   = 30000
  request_parameters = {
    "overwrite:path"                    = "$request.path"
    "overwrite:header.X-KF-Legacy-Host" = local.legacy_api
  }
}
resource "aws_apigatewayv2_route" "additional" {
  for_each  = local.routes
  api_id    = local.api_id
  route_key = each.value
  target    = "integrations/${aws_apigatewayv2_integration.proxy.id}"
}
output "edge_version" {
  value = aws_lambda_function.edge.qualified_arn
}
