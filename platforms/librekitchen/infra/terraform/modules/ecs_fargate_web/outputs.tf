output "repository_url" {
  value = module.repository.url
}

output "repository_arn" {
  value = module.repository.arn
}

output "cluster" {
  value = try(aws_ecs_cluster.web[0].name, null)
}

output "service" {
  value = try(aws_ecs_service.web[0].name, null)
}

output "execution_role_arn" {
  value = try(aws_iam_role.execution[0].arn, null)
}

output "alias" {
  value = try({ name = aws_cloudfront_distribution.web[0].domain_name, zone_id = aws_cloudfront_distribution.web[0].hosted_zone_id }, null)
}

output "distribution_id" {
  value = try(aws_cloudfront_distribution.web[0].id, null)
}
