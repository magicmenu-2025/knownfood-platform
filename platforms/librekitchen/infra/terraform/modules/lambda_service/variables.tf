variable "name" {
  type = string
}

variable "enabled" {
  type = bool
}

variable "image" {
  type = string
}

variable "handler" {
  type = string
}

variable "subnets" {
  type = list(string)
}

variable "security_group" {
  type = string
}

variable "environment" {
  type = map(string)
}

variable "permissions" {
  type = string
}

variable "log_days" {
  type = number
}

variable "timeout" {
  type    = number
  default = 29
}

variable "concurrency" {
  type    = number
  default = -1
}
