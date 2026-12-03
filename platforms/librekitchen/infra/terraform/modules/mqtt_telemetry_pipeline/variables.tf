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
