variable "name" {
  type = string
}

variable "domain" {
  type = string
}

variable "environment" {
  type = string
}

variable "enabled" {
  type = bool
}

variable "enable_domains" {
  type = bool
}

variable "certificate_arn" {
  type = string
}

variable "image" {
  type = string
}

variable "vpc_id" {
  type = string
}

variable "public_subnets" {
  type = list(string)
}

variable "private_subnets" {
  type = list(string)
}

variable "ecs_sg" {
  type = string
}

variable "knownfood_url" {
  type = string
}
