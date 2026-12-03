variable "environment" {
  validation {
    condition     = var.environment == "staging"
    error_message = "Environment must match this state root."
  }
  type    = string
  default = "staging"
}

variable "domain_name" {
  type    = string
  default = "librekitchen.org"
}

variable "nat_mode" {
  type    = string
  default = "fck_nat"
}

variable "vpc_cidr" {
  type    = string
  default = "10.42.0.0/16"
}

variable "db_instance_class" {
  type    = string
  default = "db.t4g.micro"
}

variable "enable_rds_proxy" {
  type    = bool
  default = false
}

variable "enable_dns_validation_wait" {
  type    = bool
  default = true
}

variable "enable_compute" {
  type    = bool
  default = true
}

variable "enable_ecs_web" {
  type    = bool
  default = true
}

variable "alert_email" {
  type    = string
  default = "dusty+librekitchen@magicmenu.ai"
}

variable "api_image" {
  type    = string
  default = ":bootstrap"
}

variable "web_image" {
  type    = string
  default = ":bootstrap"
}

variable "knownfood_api_url" {
  type    = string
  default = "https://api.knownfood.org"
}

variable "reserved_concurrent_executions" {
  type    = number
  default = 5
}

variable "create_oidc_provider" {
  type    = bool
  default = true
}

variable "manage_plan_role" {
  type    = bool
  default = true
}

variable "existing_anomaly_monitor_arn" {
  type    = string
  default = ""
}

variable "repos" {
  type    = map(object({ owner = string, owner_id = string, name = string, repo_id = string, immutable_sub_enabled = bool }))
  default = { "platform" : { "owner" : "dusty-dequine", "owner_id" : "216822097", "name" : "librekitchen-platform", "repo_id" : "1480055492", "immutable_sub_enabled" : true }, "schemas" : { "owner" : "dusty-dequine", "owner_id" : "216822097", "name" : "openfood-schemas", "repo_id" : "1480057131", "immutable_sub_enabled" : true } }
}
