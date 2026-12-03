mock_provider "aws" {}
run "delegation_phase" {
  command = plan
  module { source = "./modules/dns_librekitchen" }
  variables {
    enable_dns_validation_wait = false
    aliases                    = {}
  }
  assert {
    condition     = one(aws_route53_record.dmarc.records) == "v=DMARC1; p=quarantine; adkim=r; aspf=r; rua=mailto:dmarc_rua@onsecureserver.net;" && aws_route53_record.dmarc.name == "_dmarc.librekitchen.org"
    error_message = "Preserve the registrar's DMARC value exactly."
  }
  assert {
    condition     = length(aws_acm_certificate_validation.this) == 0 && length(aws_route53_record.validation) == 5 && length(aws_route53_record.aliases) == 0
    error_message = "Delegation must return before waiting on ACM."
  }
}
run "launch_aliases" {
  command = plan
  module { source = "./modules/dns_librekitchen" }
  variables {
    aliases = { for k in ["apex", "www", "api", "spec", "ws"] : k => { name = "target.example.org", zone_id = "Z1234" } }
  }
  assert {
    condition     = length(aws_acm_certificate_validation.this) == 1 && length(aws_route53_record.aliases) == 5
    error_message = "All five services must publish aliases after validation."
  }
}
