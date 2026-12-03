variable "domain" {
  type    = string
  default = "librekitchen.org"
}

variable "enable_dns_validation_wait" {
  type    = bool
  default = true
}

variable "aliases" {
  type = map(object({ name = string, zone_id = string }))
}
