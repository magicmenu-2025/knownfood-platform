variable "name" { type = string }
variable "account" { type = string }
variable "domain" { type = string }
variable "api_domain" { type = string }
variable "cert" { type = string }
variable "zone" { type = string }
variable "food_api_upstream_url" {
  type    = string
  default = null
}
variable "mcp_domain" {
  type    = string
  default = "mcp.knowing.food"
}
variable "stream_domain" {
  type    = string
  default = "stream.knowing.food"
}
variable "contact_email" {
  type    = string
  default = "hello@knowing.food"
}
variable "redirect_zones" {
  description = "Map enabled vanity hosts to their Route 53 zone IDs after verifying domain ownership and ACM coverage."
  type        = map(string)
  default     = {}
}
variable "server_image" { type = string }
variable "redirect_www" { type = bool }
variable "librekitchen_api_url" {
  type    = string
  default = null
  validation {
    condition     = var.librekitchen_api_url == null || can(regex("^https://[^/?#@[:space:]]+(/[^?#[:space:]]*)?$", var.librekitchen_api_url))
    error_message = "Use an HTTPS LibreKitchen API base URL without credentials, query parameters or fragments."
  }
}
variable "librekitchen_ws_url" {
  type    = string
  default = "wss://ws.librekitchen.org"
  validation {
    condition     = can(regex("^wss://[^/?#@[:space:]]+(/[^?#[:space:]]*)?$", var.librekitchen_ws_url))
    error_message = "Use a WSS LibreKitchen WebSocket base URL without credentials, query parameters or fragments."
  }
}
variable "librekitchen_ws_transport" {
  type    = string
  default = "apigateway"
  validation {
    condition     = contains(["apigateway", "native"], var.librekitchen_ws_transport)
    error_message = "LibreKitchen WebSocket transport must be apigateway or native."
  }
}
variable "librekitchen_mock_mode" {
  type    = bool
  default = false
}
variable "knownfood_offers_api_url" {
  description = "Optional verified supplier-offer service base URL; empty disables live offer preview."
  type        = string
  default     = ""
  nullable    = false
  validation {
    condition     = var.knownfood_offers_api_url == "" || can(regex("^https://[^/?#@[:space:]]+(/[^?#[:space:]]*)?$", var.knownfood_offers_api_url))
    error_message = "Use an HTTPS offer-service base URL without credentials, query parameters or fragments, or leave it empty."
  }
}
variable "reservation_partners_secret_arn" {
  description = "Optional full ARN of the KnownFood-owned, us-east-1 Secrets Manager partner JSON secret, encrypted with aws/secretsmanager."
  type        = string
  default     = ""
  nullable    = false
  validation {
    condition     = var.reservation_partners_secret_arn == "" || can(regex("^arn:aws:secretsmanager:us-east-1:[0-9]{12}:secret:[A-Za-z0-9/_+=.@-]+-[A-Za-z0-9]{6}$", var.reservation_partners_secret_arn))
    error_message = "Use a complete us-east-1 Secrets Manager secret ARN including its generated six-character suffix, or leave it empty."
  }
}
locals {
  # Preserve the pinned LibreKitchen deployment's public service endpoints and
  # live-only mode. Each KnownFood environment can override these independently.
  web_environment = merge({
    FOOD_API_UPSTREAM_URL     = coalesce(var.food_api_upstream_url, "https://${var.api_domain}")
    NEXT_PUBLIC_API_URL       = "https://${var.api_domain}"
    NEXT_PUBLIC_SITE_URL      = "https://${var.domain}"
    NEXT_PUBLIC_STREAM_URL    = "wss://${var.stream_domain}"
    NEXT_PUBLIC_MCP_URL       = var.api_domain == "api.knowing.food" ? "https://${var.api_domain}/mcp" : "https://${var.mcp_domain}"
    NEXT_PUBLIC_CONTACT_EMAIL = var.contact_email
    SPEC_FEEDBACK_BUCKET      = aws_s3_bucket.assets.bucket
    SITE_URL                  = "https://${var.domain}"
    PORT                      = "8080"
    AWS_LWA_PORT              = "8080"
    AWS_LWA_INVOKE_MODE       = "response_stream"
    KITCHEN_WS_URL            = var.librekitchen_ws_url
    KITCHEN_WS_TRANSPORT      = var.librekitchen_ws_transport
    NEXT_PUBLIC_MOCK_MODE     = tostring(var.librekitchen_mock_mode)
    }, var.librekitchen_api_url == null ? {} : {
    KITCHEN_API_UPSTREAM_URL = var.librekitchen_api_url
    }, var.knownfood_offers_api_url == "" ? {} : {
    KNOWNFOOD_OFFERS_API_URL = var.knownfood_offers_api_url
    }, var.reservation_partners_secret_arn == "" ? {} : {
    RESERVATION_PARTNERS_SECRET_ARN = var.reservation_partners_secret_arn
  })
}
resource "aws_s3_bucket" "assets" { bucket = "${var.name}-${var.account}-web" }
resource "aws_s3_bucket_public_access_block" "assets" {
  bucket                  = aws_s3_bucket.assets.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
resource "aws_cloudfront_origin_access_control" "assets" {
  name                              = "${var.name}-assets"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}
resource "aws_cloudfront_origin_access_control" "server" {
  name                              = "${var.name}-server"
  origin_access_control_origin_type = "lambda"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}
resource "aws_iam_role" "server" {
  name               = "${var.name}-web"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" }, Action = "sts:AssumeRole" }] })
}
resource "aws_cloudwatch_log_group" "web" {
  name              = "/aws/lambda/${var.name}-web"
  retention_in_days = 14
}
resource "aws_iam_role_policy" "web" {
  role   = aws_iam_role.server.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${aws_cloudwatch_log_group.web.arn}:*" }] })
}
resource "aws_iam_role_policy" "reservation_partners" {
  count = var.reservation_partners_secret_arn == "" ? 0 : 1
  name  = "${var.name}-reservation-partners"
  role  = aws_iam_role.server.id
  # Derived from IAM Policy Autopilot's GetSecretValue analysis. The supported
  # secret uses aws/secretsmanager; no customer-managed KMS grant is required.
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["secretsmanager:GetSecretValue"]
      Resource = [var.reservation_partners_secret_arn]
    }]
  })
  lifecycle {
    precondition {
      condition     = startswith(var.reservation_partners_secret_arn, "arn:aws:secretsmanager:us-east-1:${var.account}:secret:")
      error_message = "The reservation-partner secret must belong to this KnownFood account."
    }
  }
}
resource "aws_iam_role_policy" "spec_feedback" {
  name = "${var.name}-spec-feedback"
  role = aws_iam_role.server.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "s3:PutObject"
      Resource = [for stack in ["stack1", "stack2", "stack3"] : "${aws_s3_bucket.assets.arn}/private/spec-feedback/${stack}/*"]
    }]
  })
}
resource "aws_lambda_function" "web" {
  function_name = "${var.name}-web"
  package_type  = "Image"
  image_uri     = var.server_image
  role          = aws_iam_role.server.arn
  timeout       = 30
  memory_size   = 1024
  environment {
    variables = local.web_environment
  }
  depends_on = [aws_iam_role_policy.web, aws_iam_role_policy.spec_feedback, aws_iam_role_policy.reservation_partners]
}
resource "aws_lambda_function_url" "web" {
  function_name      = aws_lambda_function.web.function_name
  authorization_type = "AWS_IAM"
  invoke_mode        = "RESPONSE_STREAM"
}
data "aws_cloudfront_cache_policy" "disabled" { name = "Managed-CachingDisabled" }
data "aws_cloudfront_cache_policy" "static" { name = "Managed-CachingOptimized" }
data "aws_cloudfront_origin_request_policy" "forward" { name = "Managed-AllViewerExceptHostHeader" }
data "aws_cloudfront_response_headers_policy" "headers" { name = "Managed-SecurityHeadersPolicy" }
# Next can serve HTML or a React Server Components response at the same path.
resource "aws_cloudfront_cache_policy" "public" {
  name        = "${var.name}-public-pages"
  min_ttl     = 0
  default_ttl = 0
  max_ttl     = 90000
  parameters_in_cache_key_and_forwarded_to_origin {
    enable_accept_encoding_gzip   = true
    enable_accept_encoding_brotli = true
    cookies_config { cookie_behavior = "none" }
    # Next validates this cache key against the RSC headers on client navigation.
    query_strings_config {
      query_string_behavior = "whitelist"
      query_strings { items = ["_rsc"] }
    }
    headers_config {
      header_behavior = "whitelist"
      headers { items = ["RSC", "Next-Router-State-Tree", "Next-Router-Prefetch", "Next-Router-Segment-Prefetch", "Next-Url"] }
    }
  }
}
resource "aws_cloudfront_distribution" "site" {
  enabled     = true
  aliases     = [var.domain]
  price_class = "PriceClass_100"
  origin {
    domain_name              = aws_s3_bucket.assets.bucket_regional_domain_name
    origin_id                = "assets"
    origin_access_control_id = aws_cloudfront_origin_access_control.assets.id
  }
  origin {
    domain_name              = trimsuffix(trimprefix(aws_lambda_function_url.web.function_url, "https://"), "/")
    origin_id                = "next"
    origin_access_control_id = aws_cloudfront_origin_access_control.server.id
    custom_origin_config {
      http_port              = 80
      https_port             = 443
      origin_protocol_policy = "https-only"
      origin_ssl_protocols   = ["TLSv1.2"]
    }
  }
  default_cache_behavior {
    target_origin_id           = "next"
    viewer_protocol_policy     = "redirect-to-https"
    allowed_methods            = ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"]
    cached_methods             = ["GET", "HEAD"]
    cache_policy_id            = data.aws_cloudfront_cache_policy.disabled.id
    origin_request_policy_id   = data.aws_cloudfront_origin_request_policy.forward.id
    response_headers_policy_id = data.aws_cloudfront_response_headers_policy.headers.id
    compress                   = true
  }
  ordered_cache_behavior {
    path_pattern               = "/_next/static/*"
    target_origin_id           = "assets"
    viewer_protocol_policy     = "redirect-to-https"
    allowed_methods            = ["GET", "HEAD"]
    cached_methods             = ["GET", "HEAD"]
    cache_policy_id            = data.aws_cloudfront_cache_policy.static.id
    response_headers_policy_id = data.aws_cloudfront_response_headers_policy.headers.id
    compress                   = true
  }
  dynamic "ordered_cache_behavior" {
    for_each = ["/api/*", "/developers*", "/contribute*", "/brands*", "/search", "/specs/stack2/comment"]
    content {
      path_pattern               = ordered_cache_behavior.value
      target_origin_id           = "next"
      viewer_protocol_policy     = "redirect-to-https"
      allowed_methods            = ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"]
      cached_methods             = ["GET", "HEAD"]
      cache_policy_id            = data.aws_cloudfront_cache_policy.disabled.id
      origin_request_policy_id   = data.aws_cloudfront_origin_request_policy.forward.id
      response_headers_policy_id = data.aws_cloudfront_response_headers_policy.headers.id
      compress                   = true
    }
  }
  dynamic "ordered_cache_behavior" {
    for_each = ["/product/*", "/01/*", "/food", "/specs", "/specs/*", "/diets", "/dags/*/compare", "/transparency", "/legal/data-rights", "/sitemap.xml", "/sitemaps/*", "/robots.txt"]
    content {
      path_pattern               = ordered_cache_behavior.value
      target_origin_id           = "next"
      viewer_protocol_policy     = "redirect-to-https"
      allowed_methods            = ["GET", "HEAD"]
      cached_methods             = ["GET", "HEAD"]
      cache_policy_id            = aws_cloudfront_cache_policy.public.id
      response_headers_policy_id = data.aws_cloudfront_response_headers_policy.headers.id
      compress                   = true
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
resource "aws_lambda_permission" "url" {
  action                 = "lambda:InvokeFunctionUrl"
  function_name          = aws_lambda_function.web.function_name
  principal              = "cloudfront.amazonaws.com"
  source_arn             = aws_cloudfront_distribution.site.arn
  function_url_auth_type = "AWS_IAM"
}
resource "aws_lambda_permission" "invoke" {
  action                   = "lambda:InvokeFunction"
  function_name            = aws_lambda_function.web.function_name
  principal                = "cloudfront.amazonaws.com"
  source_arn               = aws_cloudfront_distribution.site.arn
  invoked_via_function_url = true
}
resource "aws_s3_bucket_policy" "assets" {
  bucket = aws_s3_bucket.assets.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "cloudfront.amazonaws.com" }, Action = "s3:GetObject", Resource = "${aws_s3_bucket.assets.arn}/_next/static/*", Condition = { StringEquals = { "AWS:SourceArn" = aws_cloudfront_distribution.site.arn } } }] })
}
resource "aws_route53_record" "site" {
  zone_id = var.zone
  name    = var.domain
  type    = "A"
  alias {
    name                   = aws_cloudfront_distribution.site.domain_name
    zone_id                = aws_cloudfront_distribution.site.hosted_zone_id
    evaluate_target_health = false
  }
}

output "website_targets" {
  value = {
    apex = aws_cloudfront_distribution.site.domain_name
    www  = try(aws_cloudfront_distribution.redirect[0].domain_name, null)
  }
}
