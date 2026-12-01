terraform {
  required_providers {
    archive = { source = "hashicorp/archive", version = "~> 2.7" }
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
    content  = jsonencode(var.domain)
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

resource "aws_route53_record" "www" {
  count   = var.redirect_www ? 1 : 0
  zone_id = var.zone
  name    = "www.${var.domain}"
  type    = "CNAME"
  ttl     = 3600
  records = [aws_route53_record.site.fqdn]
}
