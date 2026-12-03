resource "aws_db_subnet_group" "db" {
  name       = var.name
  subnet_ids = var.subnets
}
resource "aws_db_parameter_group" "db" {
  name   = "${var.name}-pg16"
  family = "postgres16"
  parameter {
    name         = "rds.force_ssl"
    value        = "1"
    apply_method = "pending-reboot"
  }
  parameter {
    name  = "log_min_duration_statement"
    value = "1000"
  }
}
resource "aws_security_group" "db" {
  name_prefix = "${var.name}-postgres-"
  vpc_id      = var.vpc_id
}
locals { clients = { lambda = var.lambda_sg, ecs = var.ecs_sg } }
resource "aws_vpc_security_group_ingress_rule" "db" {
  for_each                     = local.clients
  security_group_id            = aws_security_group.db.id
  referenced_security_group_id = each.value
  ip_protocol                  = "tcp"
  from_port                    = 5432
  to_port                      = 5432
}
resource "aws_vpc_security_group_egress_rule" "db" {
  for_each                     = local.clients
  security_group_id            = each.value
  referenced_security_group_id = aws_security_group.db.id
  ip_protocol                  = "tcp"
  from_port                    = 5432
  to_port                      = 5432
}
resource "random_id" "snapshot" { byte_length = 4 }
resource "aws_db_instance" "db" {
  identifier                  = var.name
  engine                      = "postgres"
  engine_version              = "16"
  instance_class              = var.instance_class
  db_name                     = "librekitchen"
  username                    = "lk_admin"
  manage_master_user_password = true
  allocated_storage           = 20
  storage_type                = "gp3"
  storage_encrypted           = true
  publicly_accessible         = false
  multi_az                    = var.production
  deletion_protection         = var.production
  backup_retention_period     = var.production ? 14 : 3
  skip_final_snapshot         = !var.production
  final_snapshot_identifier   = "${var.name}-final-${random_id.snapshot.hex}"
  db_subnet_group_name        = aws_db_subnet_group.db.name
  parameter_group_name        = aws_db_parameter_group.db.name
  vpc_security_group_ids      = [aws_security_group.db.id]
  copy_tags_to_snapshot       = true
  auto_minor_version_upgrade  = true
}
resource "random_password" "app" {
  length  = 48
  special = false
}
resource "random_bytes" "token" { length = 48 }
resource "aws_secretsmanager_secret" "app" { name = "${var.name}/database" }
resource "aws_secretsmanager_secret_version" "app" {
  secret_id     = aws_secretsmanager_secret.app.id
  secret_string = jsonencode({ username = "lk_app", password = random_password.app.result, dbname = "librekitchen", port = 5432, host = aws_db_instance.db.address })
}
resource "aws_secretsmanager_secret" "token" { name = "${var.name}/SCOPED_TOKEN_SECRET" }
resource "aws_secretsmanager_secret_version" "token" {
  secret_id     = aws_secretsmanager_secret.token.id
  secret_string = random_bytes.token.base64
}
resource "aws_iam_role" "proxy" {
  permissions_boundary = "arn:aws:iam::935087864170:policy/${var.name}-runtime-boundary"
  count                = var.enable_rds_proxy ? 1 : 0
  name                 = "${var.name}-rds-proxy"
  assume_role_policy   = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "rds.amazonaws.com" }, Action = "sts:AssumeRole" }] })
}
resource "aws_iam_role_policy" "proxy" {
  count  = var.enable_rds_proxy ? 1 : 0
  role   = aws_iam_role.proxy[0].id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Action = "secretsmanager:GetSecretValue", Resource = aws_secretsmanager_secret.app.arn }] })
}
resource "aws_db_proxy" "db" {
  count          = var.enable_rds_proxy ? 1 : 0
  name           = var.name
  engine_family  = "POSTGRESQL"
  require_tls    = true
  role_arn       = aws_iam_role.proxy[0].arn
  vpc_subnet_ids = var.subnets
  # The listener accepts only workload SGs. Its backend connections carry the Lambda client SG.
  vpc_security_group_ids = [aws_security_group.db.id, var.lambda_sg]
  auth {
    auth_scheme               = "SECRETS"
    iam_auth                  = "DISABLED"
    secret_arn                = aws_secretsmanager_secret.app.arn
    client_password_auth_type = "POSTGRES_SCRAM_SHA_256"
  }
  depends_on = [aws_secretsmanager_secret_version.app, aws_iam_role_policy.proxy]
}
resource "aws_db_proxy_target" "db" {
  count                  = var.enable_rds_proxy ? 1 : 0
  db_instance_identifier = aws_db_instance.db.identifier
  db_proxy_name          = aws_db_proxy.db[0].name
  target_group_name      = "default"
}
