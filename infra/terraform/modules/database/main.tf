variable "name" { type = string }
variable "private" { type = list(string) }
variable "sg" { type = map(string) }
variable "instance_class" { type = string }
variable "prod" { type = bool }
variable "api_secret_arn" { type = string }
resource "aws_kms_key" "db" {
  description         = "KnownFood database encryption"
  enable_key_rotation = true
}
resource "aws_db_subnet_group" "db" {
  name       = var.name
  subnet_ids = var.private
}
resource "aws_db_instance" "postgres" {
  identifier                    = var.name
  engine                        = "postgres"
  engine_version                = "16"
  instance_class                = var.instance_class
  db_name                       = "knownfood"
  username                      = "knownfood_admin"
  manage_master_user_password   = true
  master_user_secret_kms_key_id = aws_kms_key.db.arn
  allocated_storage             = 20
  max_allocated_storage         = 100
  storage_type                  = "gp3"
  storage_encrypted             = true
  kms_key_id                    = aws_kms_key.db.arn
  backup_retention_period       = var.prod ? 14 : 7
  multi_az                      = var.prod
  auto_minor_version_upgrade    = true
  publicly_accessible           = false
  db_subnet_group_name          = aws_db_subnet_group.db.name
  vpc_security_group_ids        = [var.sg["db"]]
  deletion_protection           = var.prod
  skip_final_snapshot           = !var.prod
  final_snapshot_identifier     = "${var.name}-final"
}
resource "aws_iam_role" "proxy" {
  name               = "${var.name}-proxy"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "rds.amazonaws.com" }, Action = "sts:AssumeRole" }] })
}
resource "aws_iam_role_policy" "secret" {
  role   = aws_iam_role.proxy.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Action = "secretsmanager:GetSecretValue", Resource = var.api_secret_arn }] })
}
resource "aws_db_proxy" "proxy" {
  name                   = var.name
  engine_family          = "POSTGRESQL"
  role_arn               = aws_iam_role.proxy.arn
  require_tls            = true
  vpc_subnet_ids         = var.private
  vpc_security_group_ids = [var.sg["proxy"]]
  auth {
    auth_scheme = "SECRETS"
    iam_auth    = "DISABLED"
    secret_arn  = var.api_secret_arn
  }
}
resource "aws_db_proxy_default_target_group" "main" {
  db_proxy_name = aws_db_proxy.proxy.name
  connection_pool_config {
    max_connections_percent      = 80
    max_idle_connections_percent = 40
  }
}
resource "aws_db_proxy_target" "db" {
  db_instance_identifier = aws_db_instance.postgres.identifier
  db_proxy_name          = aws_db_proxy.proxy.name
  target_group_name      = aws_db_proxy_default_target_group.main.name
}
output "proxy" { value = aws_db_proxy.proxy.endpoint }
output "host" { value = aws_db_instance.postgres.address }
output "admin_secret_arn" { value = aws_db_instance.postgres.master_user_secret[0].secret_arn }
output "admin_kms_arn" { value = aws_kms_key.db.arn }
