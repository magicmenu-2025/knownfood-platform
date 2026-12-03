output "alias_arn" {
  value = try(aws_lambda_alias.live[0].arn, null)
}

output "invoke_arn" {
  value = try(aws_lambda_alias.live[0].invoke_arn, null)
}

output "name" {
  value = var.name
}

output "role_arn" {
  value = try(aws_iam_role.function[0].arn, null)
}
