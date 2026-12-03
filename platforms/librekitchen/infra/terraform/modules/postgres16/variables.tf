variable "name" {
  type = string
}

variable "production" {
  type = bool
}

variable "vpc_id" {
  type = string
}

variable "subnets" {
  type = list(string)
}

variable "lambda_sg" {
  type = string
}

variable "ecs_sg" {
  type = string
}

variable "enable_rds_proxy" {
  type = bool
}

variable "instance_class" {
  type = string
}
