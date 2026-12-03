resource "aws_route53_zone" "this" { name = var.domain }
resource "aws_route53_record" "dmarc" {
  zone_id = aws_route53_zone.this.zone_id
  name    = "_dmarc.${var.domain}"
  type    = "TXT"
  ttl     = 3600
  records = ["v=DMARC1; p=quarantine; adkim=r; aspf=r; rua=mailto:dmarc_rua@onsecureserver.net;"]
}
locals { labels = toset(["www", "api", "spec", "ws"]) }
resource "aws_acm_certificate" "this" {
  domain_name               = var.domain
  subject_alternative_names = [for label in sort(tolist(local.labels)) : "${label}.${var.domain}"]
  validation_method         = "DNS"
  lifecycle { create_before_destroy = true }
}
locals {
  validation_options = { for d in aws_acm_certificate.this.domain_validation_options : d.domain_name => d }
}
resource "aws_route53_record" "validation" {
  for_each = toset(concat([var.domain], [for label in local.labels : "${label}.${var.domain}"]))
  zone_id  = aws_route53_zone.this.zone_id
  name     = local.validation_options[each.key].resource_record_name
  type     = local.validation_options[each.key].resource_record_type
  ttl      = 60
  records  = [local.validation_options[each.key].resource_record_value]
}
resource "aws_acm_certificate_validation" "this" {
  count                   = var.enable_dns_validation_wait ? 1 : 0
  certificate_arn         = aws_acm_certificate.this.arn
  validation_record_fqdns = [for r in aws_route53_record.validation : r.fqdn]
}
resource "aws_route53_record" "aliases" {
  for_each = var.enable_dns_validation_wait ? var.aliases : {}
  zone_id  = aws_route53_zone.this.zone_id
  name     = each.key == "apex" ? var.domain : "${each.key}.${var.domain}"
  type     = "A"
  alias {
    name                   = each.value.name
    zone_id                = each.value.zone_id
    evaluate_target_health = false
  }
}
