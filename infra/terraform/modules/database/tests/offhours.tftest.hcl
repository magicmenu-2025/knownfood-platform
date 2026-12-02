mock_provider "aws" {}
variables {
  name           = "knownfood-staging"
  private        = ["subnet-12345678", "subnet-23456789"]
  sg             = { db = "sg-12345678", proxy = "sg-23456789" }
  instance_class = "db.t4g.micro"
  prod           = false
  api_secret_arn = "arn:aws:secretsmanager:us-east-1:111111111111:secret:api"
}
run "staging_default" {
  command = plan
  assert {
    condition     = length(aws_scheduler_schedule.db_hours) == 0 && aws_db_instance.postgres.instance_class == "db.t4g.micro"
    error_message = "Staging RDS hours must be opt-in and the class configurable."
  }
}
run "staging_opt_in" {
  command = plan
  variables { enable_offhours_rds_stop = true }
  assert {
    condition = alltrue([for action in ["start", "stop"] :
      one(aws_scheduler_schedule.db_hours[action].target).arn == "arn:aws:scheduler:::aws-sdk:rds:${action}DBInstance" &&
    jsondecode(one(aws_scheduler_schedule.db_hours[action].target).input).DbInstanceIdentifier == var.name])
    error_message = "Use RDS start/stop on the staging instance."
  }
}
run "production" {
  command = plan
  variables {
    prod                     = true
    enable_offhours_rds_stop = true
  }
  assert {
    condition     = length(aws_scheduler_schedule.db_hours) == 0 && length(aws_iam_role.offhours) == 0
    error_message = "Production must have no scheduled RDS stop or associated IAM role."
  }
}
