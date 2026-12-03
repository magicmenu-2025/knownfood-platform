mock_provider "aws" {}
run "immutable_repository_boundaries" {
  command = plan
  module { source = "./modules/github_oidc_roles" }
  variables {
    environment          = "staging"
    domain               = "librekitchen.org"
    create_oidc_provider = false
    manage_plan_role     = true
    spec_bucket_arn      = "arn:aws:s3:::spec.librekitchen.org"
    spec_distribution_id = "E123456"
    repos = {
      platform = { owner = "dusty-dequine", owner_id = "216822097", name = "librekitchen-platform", repo_id = "1480055492", immutable_sub_enabled = true },
      schemas  = { owner = "dusty-dequine", owner_id = "216822097", name = "openfood-schemas", repo_id = "1480057131", immutable_sub_enabled = true },
    knownfood = { owner = "magicmenu-2025", owner_id = "228758178", name = "knownfood-platform", repo_id = "1479895351", immutable_sub_enabled = true } }
  }
  assert {
    condition     = one(jsondecode(aws_iam_role.apply.assume_role_policy).Statement[0].Condition.StringEquals["token.actions.githubusercontent.com:sub"]) == "repo:dusty-dequine@216822097/librekitchen-platform@1480055492:environment:staging" && one(jsondecode(aws_iam_role.spec.assume_role_policy).Statement[0].Condition.StringEquals["token.actions.githubusercontent.com:sub"]) == "repo:dusty-dequine@216822097/openfood-schemas@1480057131:environment:staging" && output.subjects.knownfood == "repo:magicmenu-2025@228758178/knownfood-platform@1479895351"
    error_message = "Apply and spec publishers must have different immutable repository subjects."
  }
  assert {
    condition     = !strcontains(aws_iam_role_policy.spec.policy, "DeleteObject") && strcontains(aws_iam_role_policy.spec.policy, "s3:PutObject") && !strcontains(aws_iam_role_policy.spec.policy, "s3:*")
    error_message = "The schema publisher may upload but never delete."
  }
  assert {
    condition     = length(aws_iam_role_policy.apply.policy) <= 10240
    error_message = "Apply permissions exceed the aggregate inline role policy limit."
  }
}
