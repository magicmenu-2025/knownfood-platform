mock_provider "aws" {
  override_during = plan
  mock_resource "aws_cloudfront_distribution" {
    defaults = {
      arn            = "arn:aws:cloudfront::111111111111:distribution/E0001"
      domain_name    = "dexample.cloudfront.net"
      hosted_zone_id = "Z2FDTNDATAQYW2"
    }
  }
  mock_resource "aws_iam_role" {
    defaults = { arn = "arn:aws:iam::111111111111:role/knownfood-staging-web" }
  }
  mock_resource "aws_cloudwatch_log_group" {
    defaults = { arn = "arn:aws:logs:us-east-1:111111111111:log-group:/aws/lambda/knownfood-staging-web" }
  }
  mock_resource "aws_lambda_function_url" {
    defaults = { function_url = "https://example.lambda-url.us-east-1.on.aws/" }
  }
}

variables {
  name         = "knownfood-staging"
  account      = "111111111111"
  domain       = "staging.knownfood.org"
  api_domain   = "api-staging.knownfood.org"
  zone         = "ZTEST"
  cert         = "arn:aws:acm:us-east-1:111111111111:certificate/example"
  server_image = "111111111111.dkr.ecr.us-east-1.amazonaws.com/web:release"
  redirect_www = false
}

run "optional_services_unconfigured" {
  command = plan
  assert {
    condition = (
      length(aws_iam_role_policy.reservation_partners) == 0 &&
      !contains(keys(one(aws_lambda_function.web.environment).variables), "RESERVATION_PARTNERS_SECRET_ARN") &&
      !contains(keys(one(aws_lambda_function.web.environment).variables), "RESERVATION_PARTNERS_JSON") &&
      !contains(keys(one(aws_lambda_function.web.environment).variables), "KNOWNFOOD_OFFERS_API_URL")
    )
    error_message = "An unconfigured deployment must grant no partner-secret access and must not invent an offer endpoint."
  }
}

run "partner_secret_is_scoped" {
  command = plan
  variables {
    reservation_partners_secret_arn = "arn:aws:secretsmanager:us-east-1:111111111111:secret:staging/knownfood-reservations-a1B2c3"
  }
  assert {
    condition = (
      one(aws_lambda_function.web.environment).variables.RESERVATION_PARTNERS_SECRET_ARN == var.reservation_partners_secret_arn &&
      !contains(keys(one(aws_lambda_function.web.environment).variables), "RESERVATION_PARTNERS_JSON") &&
      length(jsondecode(one(aws_iam_role_policy.reservation_partners).policy).Statement) == 1 &&
      one(jsondecode(one(aws_iam_role_policy.reservation_partners).policy).Statement).Effect == "Allow" &&
      toset(one(jsondecode(one(aws_iam_role_policy.reservation_partners).policy).Statement).Action) == toset(["secretsmanager:GetSecretValue"]) &&
      toset(one(jsondecode(one(aws_iam_role_policy.reservation_partners).policy).Statement).Resource) == toset([var.reservation_partners_secret_arn])
    )
    error_message = "The Lambda must receive only the configured ARN and read only that secret, without broad secret or KMS permissions."
  }
}

run "reject_partner_secret_from_other_account" {
  command = plan
  variables {
    reservation_partners_secret_arn = "arn:aws:secretsmanager:us-east-1:222222222222:secret:staging/knownfood-reservations-a1B2c3"
  }
  expect_failures = [aws_iam_role_policy.reservation_partners]
}

run "reject_partner_secret_from_other_region" {
  command = plan
  variables {
    reservation_partners_secret_arn = "arn:aws:secretsmanager:us-west-2:111111111111:secret:staging/knownfood-reservations-a1B2c3"
  }
  expect_failures = [var.reservation_partners_secret_arn]
}

run "reject_wildcard_partner_secret" {
  command = plan
  variables {
    reservation_partners_secret_arn = "arn:aws:secretsmanager:us-east-1:111111111111:secret:*"
  }
  expect_failures = [var.reservation_partners_secret_arn]
}

run "offer_origin_is_independent" {
  command = plan
  variables {
    knownfood_offers_api_url = "https://offers.example.org/v1"
  }
  assert {
    condition = (
      one(aws_lambda_function.web.environment).variables.KNOWNFOOD_OFFERS_API_URL == var.knownfood_offers_api_url &&
      one(aws_lambda_function.web.environment).variables.KNOWNFOOD_API_URL == "https://${var.api_domain}" &&
      one(aws_lambda_function.web.environment).variables.LIBREKITCHEN_API_URL == "https://api.librekitchen.org" &&
      length(aws_iam_role_policy.reservation_partners) == 0
    )
    error_message = "Configuring supplier offers must leave product and recipe origins and partner permissions independent."
  }
}

run "reject_offer_origin_with_credentials" {
  command = plan
  variables {
    knownfood_offers_api_url = "https://user:password@offers.example.org"
  }
  expect_failures = [var.knownfood_offers_api_url]
}
