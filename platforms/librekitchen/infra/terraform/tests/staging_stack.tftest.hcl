mock_provider "aws" {}
mock_provider "random" {}
run "account_guards" {
  command = plan
  assert {
    condition     = alltrue([for dir in [".", "bootstrap", "environments/staging", "environments/prod"] : can(regex("allowed_account_ids\\s*=\\s*\\[\"935087864170\"\\]", file("${path.root}/${dir}/versions.tf"))) && can(regex("region\\s*=\\s*\"us-east-1\"", file("${path.root}/${dir}/versions.tf")))])
    error_message = "Every AWS provider must enforce the member account and Virginia region."
  }
}
run "staging" {
  command = plan
  module { source = "./environments/staging" }
  assert {
    condition     = output.web_url == "https://librekitchen.org" && output.api_function == "librekitchen-staging-api" && output.websocket_url == "wss://ws.librekitchen.org"
    error_message = "Unexpected public service endpoints."
  }
}
run "postgres_secrets" {
  command = plan
  module { source = "./modules/postgres16" }
  variables {
    name             = "librekitchen-staging"
    production       = false
    enable_rds_proxy = false
    instance_class   = "db.t4g.micro"
    vpc_id           = "vpc-12345678"
    subnets          = ["subnet-12345678", "subnet-12345679"]
    ecs_sg           = "sg-12345678"
    lambda_sg        = "sg-12345679"
  }
  assert {
    condition     = aws_secretsmanager_secret.token.name == "librekitchen-staging/SCOPED_TOKEN_SECRET" && random_bytes.token.length == 48 && aws_db_instance.db.manage_master_user_password && !aws_db_instance.db.publicly_accessible && aws_db_instance.db.storage_encrypted && length(aws_db_proxy.db) == 0 && aws_db_instance.db.backup_retention_period == 3
    error_message = "Staging must isolate application and master credentials and the 48-byte signing key."
  }
}
run "prod_postgres" {
  command = plan
  module { source = "./modules/postgres16" }
  variables {
    name             = "librekitchen-prod"
    production       = true
    enable_rds_proxy = true
    instance_class   = "db.t4g.small"
    vpc_id           = "vpc-12345678"
    subnets          = ["subnet-12345678", "subnet-12345679"]
    ecs_sg           = "sg-12345678"
    lambda_sg        = "sg-12345679"
  }
  assert {
    condition     = aws_db_instance.db.multi_az && aws_db_instance.db.deletion_protection && aws_db_instance.db.backup_retention_period == 14 && aws_db_proxy.db[0].require_tls
    error_message = "Production requires multi-AZ storage, protected backups and TLS on the proxy."
  }
}
