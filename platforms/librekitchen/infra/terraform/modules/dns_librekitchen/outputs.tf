output "zone_id" {
  value = aws_route53_zone.this.zone_id
}

output "name_servers" {
  value = aws_route53_zone.this.name_servers
}

output "certificate_arn" {
  value = var.enable_dns_validation_wait ? aws_acm_certificate_validation.this[0].certificate_arn : aws_acm_certificate.this.arn
}
