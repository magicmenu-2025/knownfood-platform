mock_provider "aws" {}
variables {
  account                      = "111111111111"
  name                         = "knownfood-prod"
  public                       = ["subnet-12345678"]
  sg                           = "sg-12345678"
  image                        = "example/backend@sha256:test"
  image_repo_arn               = "arn:aws:ecr:us-east-1:111111111111:repository/backend"
  secret                       = "arn:aws:secretsmanager:us-east-1:111111111111:secret:worker"
  feed_secret                  = ""
  feed_config                  = "s3://test/config/feeds.json"
  db_host                      = "postgres.example"
  worker_cpu                   = 1024
  worker_memory                = 2048
  worker_ephemeral_storage_gib = 30
  alert_topic_arn              = "arn:aws:sns:us-east-1:111111111111:ingestion"
  schedules_enabled            = true
}
run "phase_a_schedules_and_sizing" {
  command = plan
  assert {
    condition = (
      aws_ecs_task_definition.bulk.cpu == "1024" && aws_ecs_task_definition.bulk.memory == "2048" &&
      one(aws_ecs_task_definition.bulk.ephemeral_storage).size_in_gib == 30 &&
      toset(keys(aws_cloudwatch_event_rule.schedule)) == toset(["recalls", "pricing", "fdc", "cn"]) &&
      alltrue([for k, r in aws_cloudwatch_event_rule.schedule : r.state == "ENABLED" &&
      jsondecode(aws_cloudwatch_event_target.enqueue[k].input).job == k && length(aws_cloudwatch_event_target.enqueue[k].dead_letter_config) == 1]) &&
      aws_cloudwatch_metric_alarm.dead_letters.namespace == "AWS/SQS" &&
      aws_cloudwatch_metric_alarm.ingest_failures.metric_name == "ExecutionsFailed"
    )
    error_message = "Scheduled jobs require an enabled rule, the correct payload and a delivery DLQ."
  }
}
run "disabled_schedules" {
  command = plan
  variables {
    schedules_enabled            = false
    worker_ephemeral_storage_gib = 20
  }
  assert {
    condition     = alltrue([for r in aws_cloudwatch_event_rule.schedule : r.state == "DISABLED"]) && length(aws_ecs_task_definition.bulk.ephemeral_storage) == 0
    error_message = "Disabled schedules must stay disabled; 20 GiB uses Fargate default storage."
  }
}
run "unsupported_fargate_shape" {
  command = plan
  variables { worker_memory = 512 }
  expect_failures = [aws_ecs_task_definition.bulk]
}
