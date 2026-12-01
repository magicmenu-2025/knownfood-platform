variable "name" { type = string }
variable "cidr" { type = string }
data "aws_availability_zones" "available" { state = "available" }
resource "aws_vpc" "main" {
  cidr_block           = var.cidr
  enable_dns_hostnames = true
  enable_dns_support   = true
  tags                 = { Name = var.name }
}
resource "aws_subnet" "public" {
  count             = 2
  vpc_id            = aws_vpc.main.id
  availability_zone = data.aws_availability_zones.available.names[count.index]
  cidr_block        = cidrsubnet(var.cidr, 4, count.index)
}
resource "aws_subnet" "private" {
  count             = 2
  vpc_id            = aws_vpc.main.id
  availability_zone = data.aws_availability_zones.available.names[count.index]
  cidr_block        = cidrsubnet(var.cidr, 4, 2 + count.index)
}
resource "aws_internet_gateway" "main" { vpc_id = aws_vpc.main.id }
resource "aws_route_table" "public" {
  vpc_id = aws_vpc.main.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.main.id
  }
}
resource "aws_route_table_association" "public" {
  count          = 2
  subnet_id      = aws_subnet.public[count.index].id
  route_table_id = aws_route_table.public.id
}
resource "aws_route_table" "private" { vpc_id = aws_vpc.main.id }
resource "aws_route_table_association" "private" {
  count          = 2
  subnet_id      = aws_subnet.private[count.index].id
  route_table_id = aws_route_table.private.id
}
resource "aws_security_group" "service" {
  for_each    = toset(["api", "proxy", "db", "jobs", "endpoints"])
  name_prefix = "${var.name}-${each.key}-"
  vpc_id      = aws_vpc.main.id
}
locals {
  flows = { api_proxy = ["api", "proxy", "5432"], jobs_db = ["jobs", "db", "5432"], proxy_db = ["proxy", "db", "5432"], api_secrets = ["api", "endpoints", "443"] }
}
resource "aws_vpc_security_group_egress_rule" "internal" {
  for_each                     = local.flows
  security_group_id            = aws_security_group.service[each.value[0]].id
  referenced_security_group_id = aws_security_group.service[each.value[1]].id
  from_port                    = tonumber(each.value[2])
  to_port                      = tonumber(each.value[2])
  ip_protocol                  = "tcp"
}
resource "aws_vpc_security_group_ingress_rule" "internal" {
  for_each                     = local.flows
  security_group_id            = aws_security_group.service[each.value[1]].id
  referenced_security_group_id = aws_security_group.service[each.value[0]].id
  from_port                    = tonumber(each.value[2])
  to_port                      = tonumber(each.value[2])
  ip_protocol                  = "tcp"
}
resource "aws_vpc_security_group_egress_rule" "jobs_https" {
  security_group_id = aws_security_group.service["jobs"].id
  cidr_ipv4         = "0.0.0.0/0"
  from_port         = 443
  to_port           = 443
  ip_protocol       = "tcp"
}
resource "aws_vpc_security_group_ingress_rule" "jobs_secrets" {
  security_group_id            = aws_security_group.service["endpoints"].id
  referenced_security_group_id = aws_security_group.service["jobs"].id
  from_port                    = 443
  to_port                      = 443
  ip_protocol                  = "tcp"
}
resource "aws_vpc_endpoint" "s3" {
  vpc_id          = aws_vpc.main.id
  service_name    = "com.amazonaws.us-east-1.s3"
  route_table_ids = [aws_route_table.public.id, aws_route_table.private.id]
}
resource "aws_vpc_endpoint" "secrets" {
  vpc_id              = aws_vpc.main.id
  service_name        = "com.amazonaws.us-east-1.secretsmanager"
  vpc_endpoint_type   = "Interface"
  private_dns_enabled = true
  subnet_ids          = aws_subnet.private[*].id
  security_group_ids  = [aws_security_group.service["endpoints"].id]
}
output "private" { value = aws_subnet.private[*].id }
output "public" { value = aws_subnet.public[*].id }
output "sg" { value = { for k, v in aws_security_group.service : k => v.id } }
