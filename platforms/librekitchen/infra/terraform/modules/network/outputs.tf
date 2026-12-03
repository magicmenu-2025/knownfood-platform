output "vpc_id" {
  value = aws_vpc.this.id
}

output "public_subnets" {
  value = aws_subnet.public[*].id
}

output "private_subnets" {
  value = aws_subnet.private[*].id
}

output "lambda_sg" {
  value = aws_security_group.workload["lambda"].id
}

output "ecs_sg" {
  value = aws_security_group.workload["ecs"].id
}

output "nat_mode" {
  value = var.nat_mode
}
