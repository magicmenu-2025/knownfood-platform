terraform {
  required_providers {
    aws     = { source = "hashicorp/aws", version = "~> 6.0" }
    archive = { source = "hashicorp/archive", version = "~> 2.7" }
  }
}

locals {
  vanity_paths = {
    "knownfood.org"        = ""
    "www.knownfood.org"    = ""
    "knowingfood.org"      = ""
    "www.knowingfood.org"  = ""
    "knowing.recipes"      = "/recipes"
    "knowingrecipes.com"   = "/recipes"
    "knowingrecipes.org"   = "/recipes"
    "knowing.kitchen"      = "/kitchens"
    "knowing.cooking"      = "/kitchens"
    "knowingkitchens.com"  = "/kitchens"
    "knowingkitchens.org"  = "/kitchens"
    "librekitchen.org"     = ""
    "www.librekitchen.org" = ""
  }
  vanity_records = { for pair in setproduct(keys(var.redirect_zones), ["A", "AAAA"]) :
    "${pair[0]}:${pair[1]}" => { host = pair[0], type = pair[1] }
  }
}

# Lambda@Edge exposes the original query as a string, including repeated and bare keys.
data "archive_file" "www_redirect" {
  count       = var.redirect_www ? 1 : 0
  type        = "zip"
  output_path = "${path.root}/.terraform/${var.name}-www-redirect.zip"
  source {
    filename = "index.js"
    content  = file("${path.module}/www_redirect.js")
  }
  source {
    filename = "domain.json"
    content  = jsonencode({ domain = var.domain, paths = { for host in keys(var.redirect_zones) : host => local.vanity_paths[host] } })
  }
}

resource "aws_iam_role" "www_redirect" {
  count = var.redirect_www ? 1 : 0
  name  = "${var.name}-www-redirect"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRole"
      Principal = { Service = ["lambda.amazonaws.com", "edgelambda.amazonaws.com"] }
    }]
  })
}

resource "aws_iam_role_policy_attachment" "www_logs" {
  count      = var.redirect_www ? 1 : 0
  role       = aws_iam_role.www_redirect[0].name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_lambda_function" "www_redirect" {
  count            = var.redirect_www ? 1 : 0
  function_name    = "${var.name}-www-redirect"
  role             = aws_iam_role.www_redirect[0].arn
  filename         = data.archive_file.www_redirect[0].output_path
  source_code_hash = data.archive_file.www_redirect[0].output_base64sha256
  handler          = "index.handler"
  runtime          = "nodejs22.x"
  publish          = true
  depends_on       = [aws_iam_role_policy_attachment.www_logs]
}

# Used only while preparing an alias-free transfer target in an existing production account.
variable "prepare_www_transfer" {
  type    = bool
  default = false
}
resource "aws_cloudfront_distribution" "redirect" {
  count           = var.redirect_www ? 1 : 0
  enabled         = true
  comment         = "${var.name} www HTTPS redirect"
  is_ipv6_enabled = true
  aliases         = var.prepare_www_transfer ? [] : concat(["www.${var.domain}"], keys(var.redirect_zones))
  price_class     = "PriceClass_100"
  origin {
    domain_name              = aws_s3_bucket.assets.bucket_regional_domain_name
    origin_id                = "private-fallback"
    origin_access_control_id = aws_cloudfront_origin_access_control.assets.id
  }
  default_cache_behavior {
    target_origin_id       = "private-fallback"
    viewer_protocol_policy = "allow-all"
    allowed_methods        = ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"]
    cached_methods         = ["GET", "HEAD"]
    cache_policy_id        = data.aws_cloudfront_cache_policy.disabled.id
    lambda_function_association {
      event_type = "viewer-request"
      lambda_arn = aws_lambda_function.www_redirect[0].qualified_arn
    }
  }
  restrictions {
    geo_restriction { restriction_type = "none" }
  }
  viewer_certificate {
    acm_certificate_arn      = var.cert
    ssl_support_method       = "sni-only"
    minimum_protocol_version = "TLSv1.2_2021"
  }
}
resource "aws_route53_record" "www_alias" {
  for_each = var.redirect_www ? toset(["A", "AAAA"]) : toset([])
  zone_id  = var.zone
  name     = "www.${var.domain}"
  type     = each.key
  alias {
    name                   = aws_cloudfront_distribution.redirect[0].domain_name
    zone_id                = aws_cloudfront_distribution.redirect[0].hosted_zone_id
    evaluate_target_health = false
  }
}

resource "aws_route53_record" "vanity" {
  for_each = var.redirect_www && !var.prepare_www_transfer ? local.vanity_records : {}
  zone_id  = var.redirect_zones[each.value.host]
  name     = each.value.host
  type     = each.value.type
  alias {
    name                   = aws_cloudfront_distribution.redirect[0].domain_name
    zone_id                = aws_cloudfront_distribution.redirect[0].hosted_zone_id
    evaluate_target_health = false
  }
}
