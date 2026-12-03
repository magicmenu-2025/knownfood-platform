variable "name" {
  type = string
}

variable "cidr" {
  type    = string
  default = "10.42.0.0/16"
}

variable "nat_mode" {
  type    = string
  default = "fck_nat"
  validation {
    condition     = contains(["none", "fck_nat", "nat_gateway"], var.nat_mode)
    error_message = "Select none, fck_nat or nat_gateway."
  }
}
