mock_provider "aws" {}

variables {
  name         = "knownfood-prod"
  account      = "111111111111"
  domain       = "knownfood.org"
  api_domain   = "api.knownfood.org"
  zone         = "ZTEST"
  cert         = "arn:aws:acm:us-east-1:111111111111:certificate/example"
  server_image = "111111111111.dkr.ecr.us-east-1.amazonaws.com/web:release"
}

run "production_www" {
  command = plan
  variables { redirect_www = true }
  assert {
    condition = (
      aws_cloudfront_distribution.site.aliases == toset([var.domain, "www.${var.domain}"]) &&
      one(aws_route53_record.www).name == "www.${var.domain}" &&
      one(aws_lambda_function.www_redirect).publish &&
      one(one(aws_cloudfront_distribution.site.default_cache_behavior).lambda_function_association).event_type == "viewer-request" &&
      one(one(aws_cloudfront_distribution.site.ordered_cache_behavior).lambda_function_association).event_type == "viewer-request"
    )
    error_message = "The www host needs DNS, a CloudFront alias and a published viewer-request handler on both origins."
  }
}

run "staging" {
  command = plan
  variables {
    domain       = "staging.knownfood.org"
    redirect_www = false
  }
  assert {
    condition = (
      aws_cloudfront_distribution.site.aliases == toset([var.domain]) &&
      length(aws_route53_record.www) == 0 && length(aws_lambda_function.www_redirect) == 0 &&
      length(one(aws_cloudfront_distribution.site.default_cache_behavior).lambda_function_association) == 0 &&
      length(one(aws_cloudfront_distribution.site.ordered_cache_behavior).lambda_function_association) == 0
    )
    error_message = "Staging should serve only its configured site alias and have no www redirect."
  }
}
