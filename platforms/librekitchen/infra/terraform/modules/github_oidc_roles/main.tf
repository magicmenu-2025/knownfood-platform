resource "aws_iam_openid_connect_provider" "github" {
  count          = var.create_oidc_provider ? 1 : 0
  url            = "https://token.actions.githubusercontent.com"
  client_id_list = ["sts.amazonaws.com"]
}
locals {
  account      = "935087864170"
  region       = "us-east-1"
  prefix       = "librekitchen-${var.environment}"
  oidc         = var.create_oidc_provider ? aws_iam_openid_connect_provider.github[0].arn : "arn:aws:iam::935087864170:oidc-provider/token.actions.githubusercontent.com"
  subjects     = { for k, r in var.repos : k => r.immutable_sub_enabled ? "repo:${r.owner}@${r.owner_id}/${r.name}@${r.repo_id}" : "repo:${r.owner}/${r.name}" }
  state_bucket = "arn:aws:s3:::librekitchen-tfstate-935087864170-us-east-1"
  state_key    = "${var.environment}/terraform.tfstate"
  trust_subjects = {
    plan   = flatten([for k in var.plan_repos : [for env in ["staging", "prod"] : "${local.subjects[k]}:environment:${env}-plan"]])
    apply  = ["${local.subjects["platform"]}:environment:${var.environment}"]
    deploy = ["${local.subjects["platform"]}:environment:${var.environment}"]
    spec   = ["${local.subjects["schemas"]}:environment:${var.environment}"]
  }
  trust          = { for k, subjects in local.trust_subjects : k => jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Action = "sts:AssumeRoleWithWebIdentity", Principal = { Federated = local.oidc }, Condition = { StringEquals = { "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com", "token.actions.githubusercontent.com:sub" = subjects } } }] }) }
  function_names = [for s in ["api", "ws", "ingest", "migrate"] : "${local.prefix}-${s}"]
  functions      = [for n in local.function_names : "arn:aws:lambda:us-east-1:935087864170:function:${n}"]
  repositories   = [for k in ["api", "web"] : "arn:aws:ecr:us-east-1:935087864170:repository/librekitchen-${k}-${var.environment}"]
  runtime_roles  = [for n in concat([for n in local.function_names : "${n}-runtime"], ["${local.prefix}-ecs-execution", "${local.prefix}-rds-proxy", "${local.prefix}-iot-rule"]) : "arn:aws:iam::935087864170:role/${n}"]
  service        = "arn:aws:ecs:us-east-1:935087864170:service/${local.prefix}-web/web"
}
resource "aws_iam_role" "plan" {
  count              = var.manage_plan_role ? 1 : 0
  name               = "librekitchen-gha-tf-plan"
  assume_role_policy = local.trust.plan
}
resource "aws_iam_role" "apply" {
  name               = "librekitchen-gha-tf-apply-${var.environment}"
  assume_role_policy = local.trust.apply
}
resource "aws_iam_role" "spec" {
  name               = "librekitchen-gha-spec-sync-${var.environment}"
  assume_role_policy = local.trust.spec
}
resource "aws_iam_role" "deploy" {
  name               = "librekitchen-gha-app-deploy-${var.environment}"
  assume_role_policy = local.trust.deploy
}
resource "aws_iam_role_policy" "spec" {
  role = aws_iam_role.spec.id
  policy = jsonencode({ Version = "2012-10-17", Statement = concat([
    { Effect = "Allow", Action = "s3:ListBucket", Resource = var.spec_bucket_arn },
    { Effect = "Allow", Action = ["s3:GetObject", "s3:PutObject"], Resource = ["${var.spec_bucket_arn}/schemas/*", "${var.spec_bucket_arn}/manifest.json"] }
  ], var.spec_distribution_id == null ? [] : [{ Effect = "Allow", Action = "cloudfront:CreateInvalidation", Resource = "arn:aws:cloudfront::935087864170:distribution/${var.spec_distribution_id}" }]) })
}
resource "aws_iam_role_policy" "deploy" {
  role = aws_iam_role.deploy.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = "ecr:GetAuthorizationToken", Resource = "*" },
    { Effect = "Allow", Action = ["ecr:BatchCheckLayerAvailability", "ecr:GetDownloadUrlForLayer", "ecr:BatchGetImage", "ecr:InitiateLayerUpload", "ecr:UploadLayerPart", "ecr:CompleteLayerUpload", "ecr:PutImage", "ecr:DescribeImages"], Resource = local.repositories },
    { Effect = "Allow", Action = ["lambda:GetFunction", "lambda:GetFunctionConfiguration"], Resource = concat(local.functions, [for a in local.functions : "${a}:*"]) },
    { Effect = "Allow", Action = ["lambda:UpdateFunctionCode", "lambda:PublishVersion"], Resource = local.functions },
    { Effect = "Allow", Action = ["lambda:GetAlias", "lambda:UpdateAlias"], Resource = concat(local.functions, [for a in local.functions : "${a}:live"]) },
    { Effect = "Allow", Action = "lambda:InvokeFunction", Resource = ["arn:aws:lambda:us-east-1:935087864170:function:${local.prefix}-migrate:*"] },
    { Effect = "Allow", Action = ["ecs:DescribeServices", "ecs:UpdateService"], Resource = local.service },
    { Effect = "Allow", Action = ["ecs:RegisterTaskDefinition", "ecs:DescribeTaskDefinition"], Resource = "*" },
    { Effect = "Allow", Action = "iam:PassRole", Resource = "arn:aws:iam::935087864170:role/${local.prefix}-ecs-execution", Condition = { StringEquals = { "iam:PassedToService" = "ecs-tasks.amazonaws.com" } } }
  ] })
}
locals {
  # Control-plane reads only. Avoid the managed ReadOnlyAccess policy's broad customer-data access.
  discovery = [
  "acm:Describe*", "acm:GetCertificate", "acm:List*", "apigateway:GET", "application-autoscaling:Describe*", "application-autoscaling:ListTagsForResource", "budgets:Describe*", "budgets:ViewBudget", "budgets:ListTagsForResource", "ce:GetAnomalyMonitors", "ce:GetAnomalySubscriptions", "ce:ListTagsForResource", "cloudfront:Get*", "cloudfront:List*", "cloudfront:DescribeFunction", "dynamodb:Describe*", "dynamodb:ListTagsOfResource", "ec2:Describe*", "ec2:GetManagedPrefixListEntries", "ecr:Describe*", "ecr:GetLifecyclePolicy", "ecr:GetRepositoryPolicy", "ecr:ListTagsForResource", "ecs:Describe*", "ecs:List*", "elasticloadbalancing:Describe*", "iam:GetRole*", "iam:GetPolicy", "iam:GetPolicyVersion", "iam:GetOpenIDConnectProvider", "iam:List*", "iot:DescribeThingType", "iot:GetPolicy*", "iot:GetTopicRule", "iot:ListTagsForResource", "iot:ListTopicRules", "lambda:GetFunction*", "lambda:GetAlias", "lambda:GetPolicy", "lambda:List*", "lambda:GetEventSourceMapping", "logs:Describe*", "logs:ListTags*", "logs:GetLogDelivery", "logs:ListLogDeliveries", "logs:DescribeResourcePolicies", "rds:Describe*", "rds:ListTagsForResource", "route53:GetHostedZone", "route53:GetChange", "route53:List*", "secretsmanager:DescribeSecret", "secretsmanager:ListSecretVersionIds", "sns:List*", "sns:GetTopicAttributes", "sns:GetSubscriptionAttributes", "sqs:GetQueueAttributes", "sqs:GetQueueUrl", "sqs:ListQueueTags", "sts:GetCallerIdentity", "tag:GetResources"]
  bucket_reads = ["s3:GetBucket*", "s3:GetEncryptionConfiguration", "s3:GetLifecycleConfiguration", "s3:GetAccelerateConfiguration", "s3:GetReplicationConfiguration", "s3:GetObjectLockConfiguration", "s3:GetBucketPublicAccessBlock"]
}
# Staging owns the account-wide discovery policy and plan role. Prod reuses the policy.
resource "aws_iam_policy" "discovery" {
  count  = var.manage_plan_role ? 1 : 0
  name   = "librekitchen-tf-discovery"
  policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Action = local.discovery, Resource = "*" }, { Effect = "Allow", Action = "secretsmanager:GetResourcePolicy", Resource = [for env in ["staging", "prod"] : "arn:aws:secretsmanager:us-east-1:935087864170:secret:librekitchen-${env}/*"] }] })
}
locals {
  discovery_arn = var.manage_plan_role ? aws_iam_policy.discovery[0].arn : "arn:aws:iam::935087864170:policy/librekitchen-tf-discovery"
}
resource "aws_iam_role_policy_attachment" "discovery" {
  for_each   = var.manage_plan_role ? toset(["apply", "plan"]) : toset(["apply"])
  role       = each.key == "apply" ? aws_iam_role.apply.name : aws_iam_role.plan[0].name
  policy_arn = local.discovery_arn
}
resource "aws_iam_role_policy" "plan" {
  count = var.manage_plan_role ? 1 : 0
  role  = aws_iam_role.plan[0].id
  policy = jsonencode({ Version = "2012-10-17", Statement = concat([
    { Effect = "Allow", Action = local.bucket_reads, Resource = ["arn:aws:s3:::spec.*", local.state_bucket] },
    { Effect = "Allow", Action = "s3:ListBucket", Resource = local.state_bucket }
    ], flatten([for env in ["staging", "prod"] : [
      { Effect = "Allow", Action = "s3:GetObject", Resource = "${local.state_bucket}/${env}/terraform.tfstate", Condition = { StringEquals = { "token.actions.githubusercontent.com:sub" = [for k in var.plan_repos : "${local.subjects[k]}:environment:${env}-plan"] } } },
      { Effect = "Allow", Action = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"], Resource = "${local.state_bucket}/${env}/terraform.tfstate.tflock", Condition = { StringEquals = { "token.actions.githubusercontent.com:sub" = [for k in var.plan_repos : "${local.subjects[k]}:environment:${env}-plan"] } } },
      { Effect = "Allow", Action = "secretsmanager:GetSecretValue", Resource = "arn:aws:secretsmanager:us-east-1:935087864170:secret:librekitchen-${env}/*", Condition = { StringEquals = { "token.actions.githubusercontent.com:sub" = [for k in var.plan_repos : "${local.subjects[k]}:environment:${env}-plan"] } } }
  ]])) })
}
resource "aws_iam_role_policy" "apply" {
  role = aws_iam_role.apply.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = ["s3:ListBucket"], Resource = local.state_bucket },
    { Effect = "Allow", Action = ["s3:GetObject", "s3:PutObject"], Resource = ["${local.state_bucket}/${local.state_key}", "${local.state_bucket}/${local.state_key}.tflock"] },
    { Effect = "Allow", Action = "s3:DeleteObject", Resource = "${local.state_bucket}/${local.state_key}.tflock" },
    { Effect = "Allow", Action = concat(local.bucket_reads, ["s3:CreateBucket", "s3:DeleteBucket", "s3:ListBucket", "s3:PutBucket*", "s3:PutEncryptionConfiguration", "s3:DeleteBucketPolicy"]), Resource = var.spec_bucket_arn },
    { Effect = "Allow", Action = "iam:CreateRole", Resource = local.runtime_roles, Condition = { ArnEquals = { "iam:PermissionsBoundary" = "arn:aws:iam::935087864170:policy/${local.prefix}-runtime-boundary" } } },
    { Effect = "Allow", Action = ["iam:DeleteRole", "iam:UpdateAssumeRolePolicy", "iam:PutRolePolicy", "iam:DeleteRolePolicy", "iam:TagRole", "iam:UntagRole"], Resource = local.runtime_roles },
    { Effect = "Allow", Action = "iam:PassRole", Resource = local.runtime_roles, Condition = { StringEquals = { "iam:PassedToService" = ["lambda.amazonaws.com", "ecs-tasks.amazonaws.com", "rds.amazonaws.com", "iot.amazonaws.com"] } } },
    { Effect = "Allow", Action = "iam:CreateServiceLinkedRole", Resource = "arn:aws:iam::935087864170:role/aws-service-role/*", Condition = { StringEquals = { "iam:AWSServiceName" = ["ecs.amazonaws.com", "rds.amazonaws.com", "elasticloadbalancing.amazonaws.com", "ecs.application-autoscaling.amazonaws.com", "ops.apigateway.amazonaws.com"] } } },
    { Effect = "Allow", Action = ["ecr:CreateRepository", "ecr:DeleteRepository", "ecr:Put*", "ecr:SetRepositoryPolicy", "ecr:DeleteLifecyclePolicy", "ecr:TagResource", "ecr:UntagResource", "ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer"], Resource = local.repositories },
    { Effect = "Allow", Action = ["lambda:CreateFunction", "lambda:DeleteFunction", "lambda:UpdateFunctionConfiguration", "lambda:PublishVersion", "lambda:CreateAlias", "lambda:UpdateAlias", "lambda:DeleteAlias", "lambda:AddPermission", "lambda:RemovePermission", "lambda:PutFunctionConcurrency", "lambda:DeleteFunctionConcurrency", "lambda:TagResource", "lambda:UntagResource"], Resource = concat(local.functions, [for a in local.functions : "${a}:*"]) },
    { Effect = "Allow", Action = ["lambda:CreateEventSourceMapping", "lambda:UpdateEventSourceMapping", "lambda:DeleteEventSourceMapping"], Resource = "*", Condition = { ArnLike = { "lambda:FunctionArn" = "arn:aws:lambda:us-east-1:935087864170:function:${local.prefix}-ingest*" } } },
    { Effect = "Allow", Action = ["secretsmanager:CreateSecret", "secretsmanager:PutSecretValue", "secretsmanager:GetSecretValue", "secretsmanager:DeleteSecret", "secretsmanager:TagResource", "secretsmanager:UntagResource", "secretsmanager:UpdateSecretVersionStage"], Resource = "arn:aws:secretsmanager:us-east-1:935087864170:secret:${local.prefix}/*" },
    { Effect = "Allow", Action = ["sqs:CreateQueue", "sqs:DeleteQueue", "sqs:SetQueueAttributes", "sqs:TagQueue", "sqs:UntagQueue"], Resource = ["arn:aws:sqs:us-east-1:935087864170:${local.prefix}-*", "arn:aws:sqs:us-east-1:935087864170:librekitchen-dag-worker-${var.environment}*"] },
    { Effect = "Allow", Action = ["dynamodb:CreateTable", "dynamodb:DeleteTable", "dynamodb:UpdateTable", "dynamodb:UpdateTimeToLive", "dynamodb:TagResource", "dynamodb:UntagResource"], Resource = "arn:aws:dynamodb:us-east-1:935087864170:table/${local.prefix}-connections" },
    { Effect = "Allow", Action = ["logs:CreateLogGroup", "logs:DeleteLogGroup", "logs:PutRetentionPolicy", "logs:TagResource", "logs:UntagResource"], Resource = "arn:aws:logs:us-east-1:935087864170:log-group:*/${local.prefix}-*" },
    { Effect = "Allow", Action = ["logs:CreateLogDelivery", "logs:UpdateLogDelivery", "logs:DeleteLogDelivery", "logs:PutResourcePolicy"], Resource = "*", Condition = { StringEquals = { "aws:RequestedRegion" = local.region } } },
    { Effect = "Allow", Action = ["sns:CreateTopic", "sns:DeleteTopic", "sns:SetTopicAttributes", "sns:Subscribe", "sns:TagResource", "sns:UntagResource"], Resource = "arn:aws:sns:us-east-1:935087864170:${local.prefix}-finops" },
    { Effect = "Allow", Action = ["iot:CreateThingType", "iot:DeprecateThingType", "iot:DeleteThingType", "iot:CreatePolicy*", "iot:DeletePolicy*", "iot:SetDefaultPolicyVersion", "iot:CreateTopicRule", "iot:ReplaceTopicRule", "iot:DeleteTopicRule", "iot:TagResource", "iot:UntagResource"], Resource = ["arn:aws:iot:us-east-1:935087864170:thingtype/librekitchen-edge-gateway-${var.environment}", "arn:aws:iot:us-east-1:935087864170:policy/${local.prefix}-*", "arn:aws:iot:us-east-1:935087864170:rule/${replace(local.prefix, "-", "_")}_telemetry"] },
    { Effect = "Allow", Action = ["ec2:CreateVpc", "ec2:DeleteVpc", "ec2:ModifyVpcAttribute", "ec2:CreateSubnet", "ec2:DeleteSubnet", "ec2:CreateRoute*", "ec2:ReplaceRoute*", "ec2:DeleteRoute*", "ec2:AssociateRouteTable", "ec2:DisassociateRouteTable", "ec2:CreateInternetGateway", "ec2:AttachInternetGateway", "ec2:DetachInternetGateway", "ec2:DeleteInternetGateway", "ec2:CreateVpcEndpoint", "ec2:ModifyVpcEndpoint", "ec2:DeleteVpcEndpoints", "ec2:CreateNatGateway", "ec2:DeleteNatGateway", "ec2:AllocateAddress", "ec2:ReleaseAddress", "ec2:RunInstances", "ec2:TerminateInstances", "ec2:ModifyInstanceAttribute", "ec2:ModifyNetworkInterfaceAttribute", "ec2:CreateSecurityGroup", "ec2:DeleteSecurityGroup", "ec2:AuthorizeSecurityGroup*", "ec2:RevokeSecurityGroup*", "ec2:ModifySecurityGroupRules", "ec2:CreateTags", "ec2:DeleteTags", "elasticloadbalancing:Create*", "elasticloadbalancing:Delete*", "elasticloadbalancing:Modify*", "elasticloadbalancing:AddTags", "elasticloadbalancing:RemoveTags", "application-autoscaling:RegisterScalableTarget", "application-autoscaling:DeregisterScalableTarget", "application-autoscaling:PutScalingPolicy", "application-autoscaling:DeleteScalingPolicy", "application-autoscaling:TagResource", "apigateway:POST", "apigateway:PUT", "apigateway:PATCH", "apigateway:DELETE", "acm:RequestCertificate", "acm:DeleteCertificate", "acm:AddTagsToCertificate", "acm:RemoveTagsFromCertificate"], Resource = "*", Condition = { StringEquals = { "aws:RequestedRegion" = "us-east-1" } } },
    { Effect = "Allow", Action = ["cloudfront:CreateDistribution", "cloudfront:CreateDistributionWithTags", "cloudfront:UpdateDistribution", "cloudfront:DeleteDistribution", "cloudfront:CreateOriginAccessControl", "cloudfront:UpdateOriginAccessControl", "cloudfront:DeleteOriginAccessControl", "cloudfront:CreateResponseHeadersPolicy", "cloudfront:UpdateResponseHeadersPolicy", "cloudfront:DeleteResponseHeadersPolicy", "cloudfront:CreateFunction", "cloudfront:UpdateFunction", "cloudfront:DeleteFunction", "cloudfront:PublishFunction", "cloudfront:TagResource", "cloudfront:UntagResource", "route53:CreateHostedZone", "route53:ChangeTagsForResource", "route53:DeleteHostedZone", "budgets:ModifyBudget", "budgets:CreateBudget", "budgets:UpdateBudget", "budgets:DeleteBudget", "budgets:TagResource", "ce:CreateAnomaly*", "ce:UpdateAnomaly*", "ce:DeleteAnomaly*", "ce:TagResource", "ce:UntagResource"], Resource = "*" },
    { Effect = "Allow", Action = "route53:ChangeResourceRecordSets", Resource = "arn:aws:route53:::hostedzone/*", Condition = { "ForAllValues:StringLike" = { "route53:ChangeResourceRecordSetsNormalizedRecordNames" = [var.domain, "*.${var.domain}"] } } }
  ] })
}

# Separate the database and container permissions from the inline policy to fit IAM quotas.
resource "aws_iam_policy" "workloads" {
  name = "${local.prefix}-tf-workloads"
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = ["rds:CreateDBInstance", "rds:ModifyDBInstance", "rds:DeleteDBInstance", "rds:CreateDBSubnetGroup", "rds:ModifyDBSubnetGroup", "rds:DeleteDBSubnetGroup", "rds:CreateDBParameterGroup", "rds:ModifyDBParameterGroup", "rds:ResetDBParameterGroup", "rds:DeleteDBParameterGroup", "rds:CreateDBProxy", "rds:ModifyDBProxy", "rds:DeleteDBProxy", "rds:RegisterDBProxyTargets", "rds:DeregisterDBProxyTargets", "rds:AddTagsToResource", "rds:RemoveTagsFromResource"], Resource = ["arn:aws:rds:us-east-1:935087864170:*:${local.prefix}*", "arn:aws:rds:us-east-1:935087864170:db-proxy:*", "arn:aws:rds:us-east-1:935087864170:target-group:*", "arn:aws:rds:us-east-1:935087864170:og:default:postgres-16"] },
    { Effect = "Allow", Action = ["secretsmanager:CreateSecret", "secretsmanager:TagResource"], Resource = "arn:aws:secretsmanager:us-east-1:935087864170:secret:rds!db-*", Condition = { "ForAnyValue:StringEquals" = { "aws:CalledVia" = "rds.amazonaws.com" } } },
    { Effect = "Allow", Action = "kms:DescribeKey", Resource = "arn:aws:kms:us-east-1:935087864170:key/*" },
    { Effect = "Allow", Action = ["ecs:CreateCluster", "ecs:DeleteCluster", "ecs:PutClusterCapacityProviders", "ecs:DeregisterTaskDefinition", "ecs:CreateService", "ecs:DeleteService", "ecs:UpdateService", "ecs:TagResource", "ecs:UntagResource"], Resource = [local.service, "arn:aws:ecs:us-east-1:935087864170:cluster/${local.prefix}-web", "arn:aws:ecs:us-east-1:935087864170:task-definition/${local.prefix}-web:*"] },
    { Effect = "Allow", Action = "ecs:RegisterTaskDefinition", Resource = "*", Condition = { StringEquals = { "aws:RequestedRegion" = local.region } } }
  ] })
}
resource "aws_iam_role_policy_attachment" "workloads" {
  role       = aws_iam_role.apply.name
  policy_arn = aws_iam_policy.workloads.arn
}
