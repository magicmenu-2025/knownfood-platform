variable "name" {
  type = string
}

variable "environment" {
  type = string
}

variable "domain" {
  type = string
}

variable "enable_domains" {
  type = bool
}

variable "enabled" {
  type = bool
}

variable "certificate_arn" {
  type = string
}

variable "subnets" {
  type = list(string)
}

variable "lambda_sg" {
  type = string
}

variable "app_secret" {
  type = string
}

variable "token_secret" {
  type = string
}

variable "db_host" {
  type = string
}

variable "image" {
  type = string
}

variable "master_secret" {
  type = string
}

variable "direct_db_host" {
  type = string
}

variable "knownfood_url" {
  type = string
}

variable "reserved_concurrency" {
  type = number
}

variable "connections_arn" {
  type = string
}

variable "connections_name" {
  type = string
}

variable "ws_execution_arn" {
  type = string
}

variable "callback_url" {
  type = string
}
