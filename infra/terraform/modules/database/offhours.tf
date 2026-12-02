variable "enable_offhours_rds_stop" {
  type    = bool
  default = false
}
locals {
  offhours = var.enable_offhours_rds_stop && !var.prod
}
resource "aws_iam_role" "offhours" {
  count = local.offhours ? 1 : 0
  name  = "${var.name}-db-hours"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect    = "Allow", Principal = { Service = "scheduler.amazonaws.com" }, Action = "sts:AssumeRole",
    Condition = { StringEquals = { "aws:SourceAccount" = split(":", aws_db_instance.postgres.arn)[4] } }
  }] })
}
resource "aws_iam_role_policy" "offhours" {
  count = local.offhours ? 1 : 0
  role  = aws_iam_role.offhours[0].id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect = "Allow", Action = ["rds:StartDBInstance", "rds:StopDBInstance"], Resource = aws_db_instance.postgres.arn
  }] })
}
resource "aws_scheduler_schedule" "db_hours" {
  for_each                     = local.offhours ? { start = "cron(0 7 ? * MON-FRI *)", stop = "cron(0 18 ? * MON-FRI *)" } : {}
  name                         = "${var.name}-db-${each.key}"
  schedule_expression          = each.value
  schedule_expression_timezone = "America/Denver"
  flexible_time_window { mode = "OFF" }
  target {
    arn      = "arn:aws:scheduler:::aws-sdk:rds:${each.key}DBInstance"
    role_arn = aws_iam_role.offhours[0].arn
    input    = jsonencode({ DbInstanceIdentifier = aws_db_instance.postgres.identifier })
    retry_policy {
      maximum_retry_attempts       = 3
      maximum_event_age_in_seconds = 1800
    }
  }
  depends_on = [aws_iam_role_policy.offhours]
}
