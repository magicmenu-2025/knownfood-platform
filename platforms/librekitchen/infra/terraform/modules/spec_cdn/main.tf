resource "aws_s3_bucket" "spec" { bucket = "spec.${var.domain}" }
resource "aws_s3_bucket_public_access_block" "spec" {
  bucket                  = aws_s3_bucket.spec.id
  block_public_acls       = true
  ignore_public_acls      = true
  block_public_policy     = true
  restrict_public_buckets = true
}
resource "aws_s3_bucket_versioning" "spec" {
  bucket = aws_s3_bucket.spec.id
  versioning_configuration { status = "Enabled" }
}
resource "aws_s3_bucket_server_side_encryption_configuration" "spec" {
  bucket = aws_s3_bucket.spec.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
  }
}
resource "aws_s3_bucket_cors_configuration" "spec" {
  bucket = aws_s3_bucket.spec.id
  cors_rule {
    allowed_methods = ["GET", "HEAD"]
    allowed_origins = ["*"]
    allowed_headers = ["*"]
    max_age_seconds = 86400
  }
}
resource "aws_cloudfront_origin_access_control" "spec" {
  name                              = "${var.name}-spec"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}
resource "aws_cloudfront_response_headers_policy" "spec" {
  name = "${var.name}-spec"
  cors_config {
    access_control_allow_credentials = false
    origin_override                  = true
    access_control_allow_origins { items = ["*"] }
    access_control_allow_methods { items = ["GET", "HEAD", "OPTIONS"] }
    access_control_allow_headers { items = ["*"] }
  }
  security_headers_config {
    content_type_options { override = true }
    strict_transport_security {
      access_control_max_age_sec = 31536000
      include_subdomains         = true
      override                   = true
    }
  }
}
resource "aws_cloudfront_distribution" "spec" {
  count               = var.enable_domains ? 1 : 0
  enabled             = true
  aliases             = ["spec.${var.domain}"]
  default_root_object = "manifest.json"
  price_class         = "PriceClass_100"
  origin {
    domain_name              = aws_s3_bucket.spec.bucket_regional_domain_name
    origin_id                = "schemas"
    origin_access_control_id = aws_cloudfront_origin_access_control.spec.id
  }
  default_cache_behavior {
    target_origin_id       = "schemas"
    viewer_protocol_policy = "redirect-to-https"
    allowed_methods        = ["GET", "HEAD", "OPTIONS"]
    cached_methods         = ["GET", "HEAD"]
    compress               = true
    min_ttl                = 0
    default_ttl            = 60
    max_ttl                = 31536000
    forwarded_values {
      query_string = false
      headers      = ["Origin", "Access-Control-Request-Method", "Access-Control-Request-Headers"]
      cookies { forward = "none" }
    }
    response_headers_policy_id = aws_cloudfront_response_headers_policy.spec.id
  }
  restrictions {
    geo_restriction { restriction_type = "none" }
  }
  viewer_certificate {
    acm_certificate_arn      = var.certificate_arn
    ssl_support_method       = "sni-only"
    minimum_protocol_version = "TLSv1.2_2021"
  }
}
resource "aws_s3_bucket_policy" "oac" {
  count  = var.enable_domains ? 1 : 0
  bucket = aws_s3_bucket.spec.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "cloudfront.amazonaws.com" }, Action = "s3:GetObject", Resource = "${aws_s3_bucket.spec.arn}/*", Condition = { StringEquals = { "AWS:SourceArn" = aws_cloudfront_distribution.spec[0].arn } } }] })
}
