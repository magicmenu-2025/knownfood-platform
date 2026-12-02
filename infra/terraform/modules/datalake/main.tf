variable "name" { type = string }
variable "account" { type = string }
variable "public" { type = list(string) }
variable "sg" { type = string }
variable "image" { type = string }
variable "image_repo_arn" { type = string }
variable "secret" { type = string }
variable "db_host" { type = string }
variable "schedules_enabled" { type = bool }
variable "feed_secret" { type = string }
variable "feed_config" { type = string }
variable "worker_cpu" { type = number }
variable "worker_memory" { type = number }
variable "alert_topic_arn" { type = string }
variable "worker_ephemeral_storage_gib" {
  type = number
  validation {
    condition     = floor(var.worker_ephemeral_storage_gib) == var.worker_ephemeral_storage_gib && var.worker_ephemeral_storage_gib >= 20 && var.worker_ephemeral_storage_gib <= 200
    error_message = "Fargate scratch storage accepts 20–200 whole GiB."
  }
}
variable "ingest_batch_size" {
  type    = number
  default = 1000
  validation {
    condition     = var.ingest_batch_size >= 1 && var.ingest_batch_size <= 2500 && floor(var.ingest_batch_size) == var.ingest_batch_size
    error_message = "Choose an integer ingestion batch size between 1 and 2500."
  }
}
resource "aws_s3_bucket" "lake" {
  for_each = toset(["raw-bronze", "normalized-silver", "exports-gold"])
  bucket   = "${var.name}-${var.account}-${each.key}"
}
resource "aws_s3_bucket_public_access_block" "private" {
  for_each                = aws_s3_bucket.lake
  bucket                  = each.value.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
resource "aws_s3_bucket_versioning" "versioning" {
  for_each = aws_s3_bucket.lake
  bucket   = each.value.id
  versioning_configuration { status = "Enabled" }
}
resource "aws_s3_bucket_lifecycle_configuration" "tier" {
  for_each = aws_s3_bucket.lake
  bucket   = each.value.id
  rule {
    id     = "tier-objects"
    status = "Enabled"
    filter {}
    transition {
      days          = 30
      storage_class = "INTELLIGENT_TIERING"
    }
  }
}
resource "aws_sqs_queue" "dlq" {
  name                      = "${var.name}-dlq"
  message_retention_seconds = 1209600
  sqs_managed_sse_enabled   = true
}
resource "aws_sqs_queue" "ingress" {
  name                    = "${var.name}-ingestion"
  sqs_managed_sse_enabled = true
  redrive_policy          = jsonencode({ deadLetterTargetArn = aws_sqs_queue.dlq.arn, maxReceiveCount = 5 })
}
resource "aws_ecs_cluster" "bulk" { name = var.name }
resource "aws_ecs_cluster_capacity_providers" "spot" {
  cluster_name       = aws_ecs_cluster.bulk.name
  capacity_providers = ["FARGATE_SPOT"]
}
resource "aws_cloudwatch_log_group" "jobs" {
  name              = "/ecs/${var.name}"
  retention_in_days = 14
}
locals {
  trust = { for svc in ["ecs-tasks", "states", "events", "pipes"] : svc => jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "${svc}.amazonaws.com" }, Action = "sts:AssumeRole" }] }) }
}
resource "aws_iam_role" "exec" {
  name               = "${var.name}-ecs-execution"
  assume_role_policy = local.trust["ecs-tasks"]
}
resource "aws_iam_role" "task" {
  name               = "${var.name}-ingest"
  assume_role_policy = local.trust["ecs-tasks"]
}
resource "aws_iam_role_policy" "exec" {
  role = aws_iam_role.exec.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = "ecr:GetAuthorizationToken", Resource = "*" },
    { Effect = "Allow", Action = ["ecr:GetDownloadUrlForLayer", "ecr:BatchGetImage", "ecr:BatchCheckLayerAvailability"], Resource = var.image_repo_arn },
  { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${aws_cloudwatch_log_group.jobs.arn}:*" }] })
}
resource "aws_iam_role_policy" "task" {
  role = aws_iam_role.task.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = "s3:PutObject", Resource = ["${aws_s3_bucket.lake["raw-bronze"].arn}/*", "${aws_s3_bucket.lake["normalized-silver"].arn}/indices/latest.json"] },
    { Effect = "Allow", Action = "s3:ListBucket", Resource = aws_s3_bucket.lake["raw-bronze"].arn, Condition = { StringLike = { "s3:prefix" = ["usda_fdc/*", "usda_cn/*", "public_bids/*"] } } },
    { Effect = "Allow", Action = "s3:AbortMultipartUpload", Resource = "${aws_s3_bucket.lake["raw-bronze"].arn}/*" },
    { Effect = "Allow", Action = "s3:ListBucket", Resource = aws_s3_bucket.lake["normalized-silver"].arn, Condition = { StringLike = { "s3:prefix" = "indices/*" } } },
    { Effect = "Allow", Action = "s3:GetObject", Resource = ["${aws_s3_bucket.lake["normalized-silver"].arn}/config/feeds.json", "${aws_s3_bucket.lake["normalized-silver"].arn}/indices/*"] },
  { Effect = "Allow", Action = "secretsmanager:GetSecretValue", Resource = compact([var.secret, var.feed_secret]) }] })
}
resource "aws_ecs_task_definition" "bulk" {
  family = var.name
  cpu    = var.worker_cpu
  memory = var.worker_memory
  dynamic "ephemeral_storage" {
    for_each = var.worker_ephemeral_storage_gib == 20 ? [] : [var.worker_ephemeral_storage_gib]
    content { size_in_gib = ephemeral_storage.value }
  }
  lifecycle {
    precondition {
      condition = contains(lookup({
        "256"   = [512, 1024, 2048], "512" = range(1024, 4097, 1024),
        "1024"  = range(2048, 8193, 1024), "2048" = range(4096, 16385, 1024),
        "4096"  = range(8192, 30721, 1024), "8192" = range(16384, 61441, 4096),
        "16384" = range(32768, 122881, 8192)
      }, tostring(var.worker_cpu), []), var.worker_memory)
      error_message = "Choose a supported Fargate CPU and memory (MiB) combination."
    }
  }
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  execution_role_arn       = aws_iam_role.exec.arn
  task_role_arn            = aws_iam_role.task.arn
  container_definitions = jsonencode([{ name = "ingest", image = var.image, essential = true,
    entryPoint  = ["python", "-m", "services.pipelines.run_job"],
    environment = [for k, v in { INGEST_BATCH_SIZE = tostring(var.ingest_batch_size), DATABASE_HOST = var.db_host, DATABASE_SECRET_ARN = var.secret, S3_BUCKET_BRONZE = aws_s3_bucket.lake["raw-bronze"].id, FEED_CONFIG_S3_URI = var.feed_config, FEED_SECRET_ARN = var.feed_secret } : { name = k, value = v }],
  logConfiguration = { logDriver = "awslogs", options = { "awslogs-group" = aws_cloudwatch_log_group.jobs.name, "awslogs-region" = "us-east-1", "awslogs-stream-prefix" = "jobs" } } }])
}
resource "aws_iam_role" "state" {
  name               = "${var.name}-workflow"
  assume_role_policy = local.trust["states"]
}
resource "aws_iam_role_policy" "state" {
  role = aws_iam_role.state.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = "ecs:RunTask", Resource = aws_ecs_task_definition.bulk.arn, Condition = { ArnEquals = { "ecs:cluster" = aws_ecs_cluster.bulk.arn } } },
    { Effect = "Allow", Action = ["ecs:StopTask", "ecs:DescribeTasks"], Resource = "arn:aws:ecs:us-east-1:${var.account}:task/${var.name}/*" },
    { Effect = "Allow", Action = "iam:PassRole", Resource = [aws_iam_role.task.arn, aws_iam_role.exec.arn], Condition = { StringEquals = { "iam:PassedToService" = "ecs-tasks.amazonaws.com" } } },
    { Effect = "Allow", Action = ["events:PutTargets", "events:PutRule", "events:DescribeRule"], Resource = "arn:aws:events:us-east-1:${var.account}:rule/StepFunctionsGetEventsForECSTaskRule" }
  ] })
}
resource "aws_sfn_state_machine" "ingest" {
  name     = var.name
  role_arn = aws_iam_role.state.arn
  definition = jsonencode({ StartAt = "BulkIngestion", States = { BulkIngestion = { Type = "Task", Resource = "arn:aws:states:::ecs:runTask.sync", TimeoutSeconds = 86400, Parameters = {
    Cluster                  = aws_ecs_cluster.bulk.arn, TaskDefinition = aws_ecs_task_definition.bulk.arn,
    CapacityProviderStrategy = [{ CapacityProvider = "FARGATE_SPOT", Weight = 1 }],
    NetworkConfiguration     = { AwsvpcConfiguration = { Subnets = var.public, SecurityGroups = [var.sg], AssignPublicIp = "ENABLED" } },
    Overrides                = { ContainerOverrides = [{ Name = "ingest", "Command.$" = "States.Array($[0].job)" }] }
  }, Retry = [{ ErrorEquals = ["States.TaskFailed"], IntervalSeconds = 60, MaxAttempts = 2, BackoffRate = 2 }], End = true } } })
  depends_on = [aws_iam_role_policy.state]
}
resource "aws_cloudwatch_event_rule" "schedule" {
  for_each            = { recalls = "cron(0 6 * * ? *)", pricing = "cron(0 7 ? * MON *)", fdc = "cron(0 8 1 * ? *)", cn = "cron(0 8 2 * ? *)" }
  name                = "${var.name}-${each.key}"
  schedule_expression = each.value
  state               = var.schedules_enabled ? "ENABLED" : "DISABLED"
}
resource "aws_sqs_queue_policy" "events" {
  queue_url = aws_sqs_queue.ingress.id
  policy    = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "events.amazonaws.com" }, Action = "sqs:SendMessage", Resource = aws_sqs_queue.ingress.arn, Condition = { ArnEquals = { "aws:SourceArn" = [for r in aws_cloudwatch_event_rule.schedule : r.arn] } } }] })
}
resource "aws_cloudwatch_event_target" "enqueue" {
  for_each = aws_cloudwatch_event_rule.schedule
  rule     = each.value.name
  arn      = aws_sqs_queue.ingress.arn
  input    = jsonencode({ job = each.key })
  dead_letter_config { arn = aws_sqs_queue.dlq.arn }
  depends_on = [aws_sqs_queue_policy.event_dlq]
}
resource "aws_iam_role" "pipe" {
  name               = "${var.name}-pipe"
  assume_role_policy = local.trust["pipes"]
}
resource "aws_iam_role_policy" "pipe" {
  role = aws_iam_role.pipe.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"], Resource = aws_sqs_queue.ingress.arn },
  { Effect = "Allow", Action = "states:StartExecution", Resource = aws_sfn_state_machine.ingest.arn }] })
}
resource "aws_pipes_pipe" "jobs" {
  name     = var.name
  role_arn = aws_iam_role.pipe.arn
  source   = aws_sqs_queue.ingress.arn
  target   = aws_sfn_state_machine.ingest.arn
  source_parameters {
    sqs_queue_parameters { batch_size = 1 }
  }
  target_parameters {
    input_template = "{\"job\":<$.body.job>}"
    step_function_state_machine_parameters { invocation_type = "FIRE_AND_FORGET" }
  }
  depends_on = [aws_iam_role_policy.pipe]
}

resource "aws_cloudwatch_metric_alarm" "ingest_failures" {
  alarm_name          = "${var.name}-ingestion-failures"
  namespace           = "AWS/States"
  metric_name         = "ExecutionsFailed"
  dimensions          = { StateMachineArn = aws_sfn_state_machine.ingest.arn }
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
}

resource "aws_sqs_queue_policy" "event_dlq" {
  queue_url = aws_sqs_queue.dlq.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect   = "Allow", Principal = { Service = "events.amazonaws.com" }, Action = "sqs:SendMessage",
    Resource = aws_sqs_queue.dlq.arn, Condition = { ArnEquals = { "aws:SourceArn" = [for r in aws_cloudwatch_event_rule.schedule : r.arn] } }
  }] })
}

resource "aws_cloudwatch_metric_alarm" "dead_letters" {
  alarm_name          = "${var.name}-ingestion-dlq"
  namespace           = "AWS/SQS"
  metric_name         = "ApproximateNumberOfMessagesVisible"
  dimensions          = { QueueName = aws_sqs_queue.dlq.name }
  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  threshold           = 1
  treat_missing_data  = "notBreaching"
  alarm_actions       = compact([var.alert_topic_arn])
}
