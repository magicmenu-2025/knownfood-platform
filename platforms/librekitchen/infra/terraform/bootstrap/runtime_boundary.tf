# Owned by the bootstrap operator. CI can create service roles only with this ceiling.
resource "aws_iam_policy" "runtime_boundary" {
  for_each = toset(["staging", "prod"])
  name     = "librekitchen-${each.key}-runtime-boundary"
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "arn:aws:logs:us-east-1:935087864170:log-group:*/librekitchen-${each.key}-*:*" },
    { Effect = "Allow", Action = ["ec2:CreateNetworkInterface", "ec2:DescribeNetworkInterfaces", "ec2:DescribeSubnets", "ec2:DeleteNetworkInterface", "ec2:AssignPrivateIpAddresses", "ec2:UnassignPrivateIpAddresses"], Resource = "*", Condition = { StringEquals = { "aws:RequestedRegion" = "us-east-1" }, Null = { "lambda:SourceFunctionArn" = "true" } } },
    { Effect = "Allow", Action = "secretsmanager:GetSecretValue", Resource = "arn:aws:secretsmanager:us-east-1:935087864170:secret:librekitchen-${each.key}/*" },
    { Effect = "Allow", Action = "secretsmanager:GetSecretValue", Resource = "arn:aws:secretsmanager:us-east-1:935087864170:secret:rds!db-*", Condition = { ArnEquals = { "aws:PrincipalArn" = "arn:aws:iam::935087864170:role/librekitchen-${each.key}-migrate-runtime" } } },
    { Effect = "Allow", Action = ["sqs:SendMessage", "sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"], Resource = ["arn:aws:sqs:us-east-1:935087864170:librekitchen-dag-worker-${each.key}", "arn:aws:sqs:us-east-1:935087864170:librekitchen-${each.key}-telemetry"] },
    { Effect = "Allow", Action = ["dynamodb:Query", "dynamodb:PutItem", "dynamodb:DeleteItem"], Resource = ["arn:aws:dynamodb:us-east-1:935087864170:table/librekitchen-${each.key}-connections", "arn:aws:dynamodb:us-east-1:935087864170:table/librekitchen-${each.key}-connections/index/twin_id-index"] },
    { Effect = "Allow", Action = "execute-api:ManageConnections", Resource = "arn:aws:execute-api:us-east-1:935087864170:*/live/POST/@connections/*" },
    { Effect = "Allow", Action = "ecr:GetAuthorizationToken", Resource = "*" },
    { Effect = "Allow", Action = ["ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer", "ecr:BatchCheckLayerAvailability"], Resource = "arn:aws:ecr:us-east-1:935087864170:repository/librekitchen-web-${each.key}" }
  ] })
}
