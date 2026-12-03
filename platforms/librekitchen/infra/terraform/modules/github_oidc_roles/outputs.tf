output "plan_arn" {
  value = "arn:aws:iam::935087864170:role/librekitchen-gha-tf-plan"
}

output "apply_arn" {
  value = aws_iam_role.apply.arn
}

output "spec_sync_arn" {
  value = aws_iam_role.spec.arn
}

output "app_deploy_arn" {
  value = aws_iam_role.deploy.arn
}

output "subjects" {
  value = local.subjects
}
