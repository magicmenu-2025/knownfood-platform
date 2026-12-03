resource "aws_cloudwatch_log_group" "logs" {
  count             = var.enabled ? 1 : 0
  name              = "/aws/lambda/${var.name}"
  retention_in_days = var.log_days
}
resource "aws_iam_role" "function" {
  permissions_boundary = "arn:aws:iam::935087864170:policy/${join("-", slice(split("-", var.name), 0, 2))}-runtime-boundary"
  count                = var.enabled ? 1 : 0
  name                 = "${var.name}-runtime"
  assume_role_policy   = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" }, Action = "sts:AssumeRole" }] })
}
resource "aws_iam_role_policy" "runtime" {
  count = var.enabled ? 1 : 0
  role  = aws_iam_role.function[0].id
  policy = jsonencode({ Version = "2012-10-17", Statement = concat([
    { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${aws_cloudwatch_log_group.logs[0].arn}:*" },
    { Effect = "Allow", Action = ["ec2:CreateNetworkInterface", "ec2:DescribeNetworkInterfaces", "ec2:DescribeSubnets", "ec2:DeleteNetworkInterface", "ec2:AssignPrivateIpAddresses", "ec2:UnassignPrivateIpAddresses"], Resource = "*", Condition = { StringEquals = { "aws:RequestedRegion" = "us-east-1" } } },
    { Effect = "Deny", Action = ["ec2:CreateNetworkInterface", "ec2:DeleteNetworkInterface", "ec2:AssignPrivateIpAddresses", "ec2:UnassignPrivateIpAddresses"], Resource = "*", Condition = { ArnEquals = { "lambda:SourceFunctionArn" = "arn:aws:lambda:us-east-1:935087864170:function:${var.name}" } } }
  ], jsondecode(var.permissions)) })
}
resource "aws_lambda_function" "this" {
  count                          = var.enabled ? 1 : 0
  function_name                  = var.name
  role                           = aws_iam_role.function[0].arn
  package_type                   = "Image"
  image_uri                      = var.image
  architectures                  = ["arm64"]
  memory_size                    = 512
  timeout                        = var.timeout
  reserved_concurrent_executions = var.concurrency
  publish                        = true
  image_config { command = [var.handler] }
  vpc_config {
    subnet_ids         = var.subnets
    security_group_ids = [var.security_group]
  }
  environment { variables = var.environment }
  depends_on = [aws_iam_role_policy.runtime]
  lifecycle { ignore_changes = [image_uri] }
}
resource "aws_lambda_alias" "live" {
  count            = var.enabled ? 1 : 0
  name             = "live"
  function_name    = aws_lambda_function.this[0].function_name
  function_version = aws_lambda_function.this[0].version
  lifecycle { ignore_changes = [function_version] }
}
