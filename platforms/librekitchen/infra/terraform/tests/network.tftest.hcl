mock_provider "aws" {}
run "single_arm_nat" {
  command = plan
  module { source = "./modules/network" }
  variables { name = "librekitchen-staging" }
  assert {
    condition     = length(aws_subnet.public) == 2 && length(aws_subnet.private) == 2 && aws_subnet.private[1].availability_zone == "us-east-1b" && length(aws_vpc_endpoint.gateway) == 2
    error_message = "Expected both AZs and both free gateway endpoints."
  }
  assert {
    condition     = aws_instance.nat[0].instance_type == "t4g.nano" && !aws_instance.nat[0].source_dest_check && length(aws_eip.nat) == 0
    error_message = "Staging must use an ARM NAT instance."
  }
}
run "zonal_gateways" {
  command = plan
  module { source = "./modules/network" }
  variables {
    name     = "librekitchen-prod"
    nat_mode = "nat_gateway"
  }
  assert {
    condition     = length(aws_nat_gateway.this) == 2 && alltrue([for e in aws_eip.nat : e.domain == "vpc"])
    error_message = "Use one VPC EIP and NAT gateway per AZ."
  }
}
run "isolated_subnets" {
  command = plan
  module { source = "./modules/network" }
  variables {
    name     = "isolated"
    nat_mode = "none"
  }
  assert {
    condition     = length(aws_route.private) == 0 && length(aws_instance.nat) == 0
    error_message = "Isolated private subnets should have no internet route."
  }
}
