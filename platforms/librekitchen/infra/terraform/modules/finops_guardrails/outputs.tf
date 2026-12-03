output "alerts_topic" {
  value = aws_sns_topic.alerts.arn
}

output "anomaly_monitor_arn" {
  value = one(aws_ce_anomaly_subscription.alerts.monitor_arn_list)
}
