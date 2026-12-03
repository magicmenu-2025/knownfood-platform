output "app_secret_arn" {
  value = aws_secretsmanager_secret.app.arn
}

output "token_secret_arn" {
  value = aws_secretsmanager_secret.token.arn
}

output "master_secret_arn" {
  value = aws_db_instance.db.master_user_secret[0].secret_arn
}

output "db_host" {
  value = var.enable_rds_proxy ? aws_db_proxy.db[0].endpoint : aws_db_instance.db.address
}

output "direct_db_host" {
  value = aws_db_instance.db.address
}

output "db_identifier" {
  value = aws_db_instance.db.id
}

output "db_sg" {
  value = aws_security_group.db.id
}
