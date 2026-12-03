variable "environment" {
  type = string
}

variable "repos" {
  type = map(object({ owner = string, owner_id = string, name = string, repo_id = string, immutable_sub_enabled = bool }))
}

variable "create_oidc_provider" {
  type = bool
}

variable "manage_plan_role" {
  type = bool
}

variable "plan_repos" {
  type    = set(string)
  default = ["platform"]
}

variable "domain" {
  type = string
}

variable "spec_bucket_arn" {
  type = string
}

variable "spec_distribution_id" {
  type = string
}
