# Independent state for the owner's web-only release. Existing .org services retain
# their domains, certificates, state addresses and API Gateway configuration.
terraform {
  required_version = ">= 1.6, < 2.0"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 6.0" }
  }
  backend "s3" {
    region  = "us-east-1"
    key     = "knownfood/knowing-food-web/terraform.tfstate"
    encrypt = true
  }
}

provider "aws" {
  region              = "us-east-1"
  allowed_account_ids = ["908244053445"]
}

variable "web_image" {
  type        = string
  description = "Reviewed Knowing.Food Lambda web image in KnownFood ECR, pinned by digest."
  validation {
    condition     = can(regex("^908244053445\\.dkr\\.ecr\\.us-east-1\\.amazonaws\\.com/.+@sha256:[0-9a-f]{64}$", var.web_image))
    error_message = "Supply an immutable web image from the KnownFood account in us-east-1."
  }
}

data "aws_route53_zone" "site" {
  zone_id = "Z07244731P9ITHB74FYQG"
}

module "web" {
  source                = "../../modules/web"
  name                  = "knowing-food-commercial"
  account               = "908244053445"
  domain                = trimsuffix(data.aws_route53_zone.site.name, ".")
  zone                  = data.aws_route53_zone.site.zone_id
  cert                  = "arn:aws:acm:us-east-1:908244053445:certificate/51bb3fa7-0a70-4fe0-b513-5d090a3d5d39"
  server_image          = var.web_image
  redirect_www          = true
  api_domain            = "api.knowing.food"
  food_api_upstream_url = "https://api.knownfood.org"
  librekitchen_api_url  = "https://api.librekitchen.org"
}

output "website_targets" {
  value = module.web.website_targets
}
