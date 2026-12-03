locals { azs = ["us-east-1a", "us-east-1b"] }
resource "aws_vpc" "this" {
  cidr_block           = var.cidr
  enable_dns_support   = true
  enable_dns_hostnames = true
  tags                 = { Name = var.name }
}
resource "aws_subnet" "public" {
  count             = 2
  vpc_id            = aws_vpc.this.id
  cidr_block        = cidrsubnet(var.cidr, 8, count.index)
  availability_zone = local.azs[count.index]
  tags              = { Name = "${var.name}-public-${count.index}" }
}
resource "aws_subnet" "private" {
  count             = 2
  vpc_id            = aws_vpc.this.id
  cidr_block        = cidrsubnet(var.cidr, 8, 16 + count.index)
  availability_zone = local.azs[count.index]
  tags              = { Name = "${var.name}-private-${count.index}" }
}
resource "aws_internet_gateway" "this" { vpc_id = aws_vpc.this.id }
resource "aws_route_table" "public" { vpc_id = aws_vpc.this.id }
resource "aws_route" "internet" {
  route_table_id         = aws_route_table.public.id
  destination_cidr_block = "0.0.0.0/0"
  gateway_id             = aws_internet_gateway.this.id
}
resource "aws_route_table_association" "public" {
  count          = 2
  subnet_id      = aws_subnet.public[count.index].id
  route_table_id = aws_route_table.public.id
}
resource "aws_route_table" "private" {
  count  = 2
  vpc_id = aws_vpc.this.id
}
resource "aws_route_table_association" "private" {
  count          = 2
  subnet_id      = aws_subnet.private[count.index].id
  route_table_id = aws_route_table.private[count.index].id
}
resource "aws_vpc_endpoint" "gateway" {
  for_each          = toset(["s3", "dynamodb"])
  service_name      = "com.amazonaws.us-east-1.${each.key}"
  vpc_endpoint_type = "Gateway"
  vpc_id            = aws_vpc.this.id
  route_table_ids   = concat(aws_route_table.private[*].id, [aws_route_table.public.id])
}
data "aws_ami" "fck_nat" {
  count       = var.nat_mode == "fck_nat" ? 1 : 0
  most_recent = true
  owners      = ["568608671756"]
  filter {
    name   = "name"
    values = ["fck-nat-al2023-*-arm64-ebs"]
  }
  filter {
    name   = "architecture"
    values = ["arm64"]
  }
}
resource "aws_security_group" "nat" {
  count       = var.nat_mode == "fck_nat" ? 1 : 0
  name_prefix = "${var.name}-nat-"
  vpc_id      = aws_vpc.this.id
}
resource "aws_vpc_security_group_ingress_rule" "nat" {
  count             = var.nat_mode == "fck_nat" ? 2 : 0
  security_group_id = aws_security_group.nat[0].id
  cidr_ipv4         = aws_subnet.private[count.index].cidr_block
  ip_protocol       = "-1"
}
resource "aws_vpc_security_group_egress_rule" "nat" {
  count             = var.nat_mode == "fck_nat" ? 1 : 0
  security_group_id = aws_security_group.nat[0].id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
}
resource "aws_instance" "nat" {
  count                       = var.nat_mode == "fck_nat" ? 1 : 0
  ami                         = data.aws_ami.fck_nat[0].id
  instance_type               = "t4g.nano"
  subnet_id                   = aws_subnet.public[0].id
  vpc_security_group_ids      = [aws_security_group.nat[0].id]
  associate_public_ip_address = true
  source_dest_check           = false
  metadata_options { http_tokens = "required" }
  root_block_device { encrypted = true }
  tags = { Name = "${var.name}-fck-nat" }
}
resource "aws_eip" "nat" {
  count  = var.nat_mode == "nat_gateway" ? 2 : 0
  domain = "vpc"
}
resource "aws_nat_gateway" "this" {
  count         = var.nat_mode == "nat_gateway" ? 2 : 0
  allocation_id = aws_eip.nat[count.index].id
  subnet_id     = aws_subnet.public[count.index].id
  depends_on    = [aws_internet_gateway.this]
}
resource "aws_route" "private" {
  count                  = var.nat_mode == "none" ? 0 : 2
  route_table_id         = aws_route_table.private[count.index].id
  destination_cidr_block = "0.0.0.0/0"
  network_interface_id   = var.nat_mode == "fck_nat" ? aws_instance.nat[0].primary_network_interface_id : null
  nat_gateway_id         = var.nat_mode == "nat_gateway" ? aws_nat_gateway.this[count.index].id : null
}
resource "aws_security_group" "workload" {
  for_each    = toset(["ecs", "lambda"])
  name_prefix = "${var.name}-${each.key}-"
  vpc_id      = aws_vpc.this.id
}
resource "aws_vpc_security_group_egress_rule" "https" {
  for_each          = aws_security_group.workload
  security_group_id = each.value.id
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  cidr_ipv4         = "0.0.0.0/0"
}
