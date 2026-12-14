mock_provider "aws" {
  override_during = plan
  mock_resource "aws_cloudfront_distribution" {
    defaults = { arn = "arn:aws:cloudfront::111111111111:distribution/E0001", domain_name = "dredirect.cloudfront.net", hosted_zone_id = "Z2FDTNDATAQYW2" }
  }
  mock_resource "aws_lambda_function" {
    defaults = { qualified_arn = "arn:aws:lambda:us-east-1:111111111111:function:redirect:1" }
  }
  mock_resource "aws_cloudfront_cache_policy" {
    defaults = { id = "013041db-852a-4111-9f34-123456789abc" }
  }
}
override_resource {
  target          = aws_cloudfront_distribution.site
  override_during = plan
  values          = { arn = "arn:aws:cloudfront::111111111111:distribution/E0002", domain_name = "dapex.cloudfront.net" }
}
override_data {
  target          = data.aws_cloudfront_cache_policy.disabled
  values          = { id = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad" }
  override_during = plan
}
variables {
  name         = "knownfood-prod"
  account      = "111111111111"
  domain       = "knownfood.org"
  api_domain   = "api.knownfood.org"
  zone         = "ZTEST"
  cert         = "arn:aws:acm:us-east-1:111111111111:certificate/example"
  server_image = "111111111111.dkr.ecr.us-east-1.amazonaws.com/web:release"
}

run "production" {
  command = plan
  variables { redirect_www = true }
  assert {
    condition = (
      aws_cloudfront_distribution.site.aliases == toset([var.domain]) &&
      one(aws_cloudfront_distribution.redirect).aliases == toset(["www.${var.domain}"]) &&
      toset(keys(aws_route53_record.www_alias)) == toset(["A", "AAAA"]) &&
      alltrue([for record in aws_route53_record.www_alias : one(record.alias).name == one(aws_cloudfront_distribution.redirect).domain_name]) &&
      one(one(one(aws_cloudfront_distribution.redirect).default_cache_behavior).lambda_function_association).event_type == "viewer-request" &&
      one(aws_lambda_function.www_redirect).publish
    )
    error_message = "Only the www distribution should invoke the versioned redirect and receive its DNS aliases."
  }
  assert {
    condition = alltrue([for b in concat(tolist(aws_cloudfront_distribution.site.default_cache_behavior), tolist(aws_cloudfront_distribution.site.ordered_cache_behavior)) :
    length(b.lambda_function_association) == 0 && length(b.function_association) == 0])
    error_message = "Apex traffic must have no edge functions."
  }
  assert {
    condition = alltrue([for path in ["/product/*", "/sitemap.xml", "/sitemaps/*", "/robots.txt"] :
      one([for b in aws_cloudfront_distribution.site.ordered_cache_behavior : b.cache_policy_id if b.path_pattern == path]) == aws_cloudfront_cache_policy.public.id]) && (
      aws_cloudfront_cache_policy.public.max_ttl >= 90000 && aws_cloudfront_cache_policy.public.min_ttl == 0 &&
      one(one(aws_cloudfront_cache_policy.public.parameters_in_cache_key_and_forwarded_to_origin).cookies_config).cookie_behavior == "none" &&
      one(one(aws_cloudfront_cache_policy.public.parameters_in_cache_key_and_forwarded_to_origin).query_strings_config).query_string_behavior == "whitelist" &&
      toset(one(one(one(aws_cloudfront_cache_policy.public.parameters_in_cache_key_and_forwarded_to_origin).query_strings_config).query_strings).items) == toset(["_rsc"])
    )
    error_message = "Public page caching must forward the Next.js RSC parameter and omit viewer credentials."
  }
  assert {
    condition = alltrue([for path in ["/api/*", "/developers", "/developers/*"] :
    one([for b in aws_cloudfront_distribution.site.ordered_cache_behavior : b.cache_policy_id if b.path_pattern == path]) == data.aws_cloudfront_cache_policy.disabled.id]) && one(aws_cloudfront_distribution.site.default_cache_behavior).cache_policy_id == data.aws_cloudfront_cache_policy.disabled.id
    error_message = "The relay, console, search and unmatched routes must use CachingDisabled."
  }
}
run "staging" {
  command = plan
  variables {
    domain       = "staging.knownfood.org"
    redirect_www = false
  }
  assert {
    condition     = aws_cloudfront_distribution.site.aliases == toset([var.domain]) && length(aws_cloudfront_distribution.redirect) == 0 && length(aws_route53_record.www_alias) == 0 && length(aws_lambda_function.www_redirect) == 0
    error_message = "Staging has no www distribution, records or function."
  }
}
run "prepare_www_transfer" {
  command = plan
  variables {
    redirect_www         = true
    prepare_www_transfer = true
  }
  assert {
    condition     = length(one(aws_cloudfront_distribution.redirect).aliases) == 0
    error_message = "Prepare the target before attempting to move the live www alias."
  }
}
