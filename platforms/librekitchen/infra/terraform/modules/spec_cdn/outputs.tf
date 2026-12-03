output "bucket" {
  value = aws_s3_bucket.spec.id
}

output "bucket_arn" {
  value = aws_s3_bucket.spec.arn
}

output "distribution_id" {
  value = try(aws_cloudfront_distribution.spec[0].id, null)
}

output "alias" {
  value = try({ name = aws_cloudfront_distribution.spec[0].domain_name, zone_id = aws_cloudfront_distribution.spec[0].hosted_zone_id }, null)
}
