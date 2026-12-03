# KnownFood.org release procedure

[Foundation CI](../.github/workflows/foundation-ci.yml) tests the web and backend, checks the immutable LibreKitchen import, and validates Terraform. [Publish KnownFood release](../.github/workflows/knownfood-release.yml) runs after successful push CI on main. It checks out the tested main commit, builds both `linux/amd64` Lambda images, checks web container health, and publishes to the existing immutable ECR repositories with the full commit SHA. It stages assets from the published web digest and writes the exact asset list to `releases/<sha>/static-files.txt` in the staging web bucket. Re-running a failed publish attempt reuses the ECR tag only when the committed source label and platform match.

## Publishing identity

The GitHub OIDC provider in account `908244053445` uses `https://token.actions.githubusercontent.com` with audience `sts.amazonaws.com`. The `knownfood-github-release-publish` role must check both exact claims in its trust policy:

| Claim | Required value |
| --- | --- |
| `token.actions.githubusercontent.com:aud` | `sts.amazonaws.com` |
| `token.actions.githubusercontent.com:sub` | `repo:magicmenu-2025@228758178/knownfood-platform@1479895351:ref:refs/heads/main` |

Use the immutable GitHub subject shown above. Its organization and repository IDs bind publishing access to this repository instance.

Allow `ecr:GetAuthorizationToken` on `*` (the API has no resource scope). On the two KnownFood ECR repository ARNs allow `ecr:DescribeImages`, `ecr:BatchCheckLayerAvailability`, `ecr:GetDownloadUrlForLayer`, `ecr:BatchGetImage`, `ecr:InitiateLayerUpload`, `ecr:UploadLayerPart`, `ecr:CompleteLayerUpload` and `ecr:PutImage`. On the staging web bucket allow `s3:ListBucket` with prefix `_next/static/*`, and `s3:PutObject` on its `_next/static/*` and `releases/*/static-files.txt` object ARNs. The publisher does not have Lambda, Terraform state, DB, secret or production S3 write access. Protect changes to main and the publishing workflow through the normal PR review path.

## Staging and controlled production promotion

1. Verify the KnownFood caller account and the AWS region `us-east-1`. Confirm both ECR digest URIs, their source SHA and ECR scan results. Record both environments’ Lambda digest URIs and revisions, web runtime settings and CloudFront configuration before making release changes.
2. Review [the foundation rollout](KNOWINGFOOD_FOUNDATION.md#canonical-domain-rollout) and [the existing AWS handoff](../HANDOFF.md). Verify the backend schema requirements against the currently deployed version. Apply new migrations only when required, through the private maintenance process. Use the exact staging ECR image digest and its staging asset set to deploy through the staging Terraform environment. Wait for Lambda health and CloudFront propagation, then test staged public and authorized workflows, including the sitemap, static assets, API contracts, and edge authentication.
3. Once staging is accepted, copy objects named in that release’s static asset manifest from the staging bucket to the production bucket under `_next/static/`, preserving their content type and immutable cache metadata. Alternatively use the exact web digest and asset extraction procedure in the handoff. Retain prior assets.
4. Promote the same validated image digests through the production Terraform environment with production settings. Apply only the reviewed environment changes. Keep `https://knownfood.org`, its certificates, the existing aliases and account boundaries. Verify readiness and the production API sitemap, then invalidate `/product/*`, `/sitemap.xml`, `/sitemaps/*` and `/robots.txt`. Wait for invalidation and inspect live traffic and smoke results. Record the environment release, workflow run, digests, rollout/rollback inputs and any deferred private workflows.

Disable any separate production deployment while a release is in progress. Use the Terraform lock for infrastructure changes and avoid overlapping staged promotions. If direct recovery requires an AWS API code or configuration update, reconcile the matching locked Terraform plan with the actual environment before the next apply. Keep environment variables and backend configuration files private.

## Rollback

Restore the recorded prior digest inputs and any changed runtime/function URL/cache settings through the same environment plan. In an emergency, restore each prior digest directly with `aws lambda update-function-code --function-name <name> --image-uri <prior-digest-uri>`, using its current revision ID as a precondition. Wait for each update, restore prior configuration as needed, invalidate the changed web cache paths, and recheck the public routes. Previous immutable asset keys remain available. For a data migration, follow its reviewed compatibility and recovery procedure before considering reversal.
