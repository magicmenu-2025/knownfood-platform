variable "name" {
  type = string
}

variable "email" {
  type = string
}

variable "budget" {
  type = number
}

variable "anomaly_threshold" {
  type = number
}

variable "existing_monitor_arn" {
  type    = string
  default = ""
}
