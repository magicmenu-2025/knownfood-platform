# KnownFood release readiness

Current production clients use the [Knowing Food API](https://api.knowing.food/docs) and the [physics workbench](https://knowing.food/physics). This historical record identifies the original services by their former hostnames. Both former API hostnames are compatibility aliases with a December 31, 2028 sunset.

This record covers the foundation/LibreKitchen integration in [PR #5](https://github.com/magicmenu-2025/knownfood-platform/pull/5). Observations below were made on **December 2, 2026, Mountain time**. They are a point-in-time release assessment, not a claim that the proposed site has been deployed.

## Current naming decision — December 3, 2026

The current public name and domain remain **KnownFood.org** and `https://knownfood.org`; staging remains `https://staging.knownfood.org`. The Knowing Food rename and `knowingfood.org` cutover are deferred. Keep the optional `web_domain`, `web_zone_id` and `web_certificate_arn` overrides unset for this release. New-domain DNS, certificate and legacy-host transition work is a later change, not a gate for releasing on the current domain.

The source integration has merged through [PR #5](https://github.com/magicmenu-2025/knownfood-platform/pull/5), merge commit `406815f5e04e94b263a34ee195cfdabf51b80eb1`. The observations below remain the December 2 historical assessment; re-read deployed resources and service responses before using them as a current blocker or deployment inventory.

## Historical release status — December 2, 2026

The source integration, imported-source audit and fixture workflows are reviewable in the PR. Production release remains gated on the correct AWS account context, the existing food API's sitemap implementation, staging acceptance and a verified domain transition. The current production websites have not been changed by this work.

| Area | Observed condition | Required next action |
| --- | --- | --- |
| AWS connection | AWS Core's caller is MagicMenu management account `042666117158`. Direct reads of KnownFood ECR/Lambda resources are denied. | Connect the existing KnownFood Identity Center context for account `908244053445`; do not broaden resource policies or deploy into the management account. |
| Existing KnownFood public services | Production and staging websites return HTTP 200; both food API health endpoints report `ok`. | Inspect actual images, environment, edge resources and private state from the KnownFood account. Public health does not identify a deployed image or prove every API contract. |
| Food sitemap API | `/v1/sitemap/manifest?shard_size=25000` returns 404 on both `api.knownfood.org` and `api-staging.knownfood.org`. Existing website `/sitemap.xml` endpoints also return 404. | Release/verify the already-present `services/api/routers/sitemap.py` implementation against the actual staging API image and schema before accepting the web release. |
| Supplier-offer preview | Neither live food nor LibreKitchen OpenAPI metadata exposes `/v1/offers/search`. | Leave the new `knownfood_offers_api_url` unset until a compatible service is verified; the UI explicitly reports that supplier offers are not connected. Do not manufacture offers from modeled price bands. |
| LibreKitchen public services | Web health, API health and schema publication return HTTP 200. Socket DNS resolves; authenticated streaming was not exercised. | Verify authorized operations and streaming separately through the deployed web edge. Its backend also expects concept/offer/traceability contracts absent from the observed food API metadata. |
| Reservation partners | The PR adds optional Secrets Manager loading and scoped runtime IAM access. No production partner value was read, created or rotated. | Supply a properly scoped partner map in a KnownFood-owned secret when enabling guest workflows, then verify handoff, card reload and rotation behavior. |
| `knowingfood.org` | Registered at GoDaddy; authoritative nameservers are `ns07.domaincontrol.com` and `ns08.domaincontrol.com`. Apex HTTP 200 serves a parking/lander page; `www` returned HTTP 503 in this inspection environment. | Verify registrar control, complete DNS records and an issued KnownFood-owned CloudFront certificate before moving the public website. |
| Domain override | Terraform's three web-only overrides replace the current web alias/record and `www` alias. They do not implement legacy-host redirects. | Prepare and review the concrete old-host continuity and state transition before applying the override. |

The separate LibreKitchen account is `935087864170`. Identity Center reported an existing `AdministratorAccess` assignment provisioned to both dedicated accounts. AWS Core's exposed execution interface did not provide an account switch; the alternative direct AWS connection required authentication. Reconnecting to the existing KnownFood context is the access prerequisite, rather than creating new cross-account grants.

### Evidence locations

- [KnownFood live API metadata](https://api.knownfood.org/openapi.json) and [staging sitemap manifest](https://api-staging.knownfood.org/v1/sitemap/manifest?shard_size=25000).
- [LibreKitchen live API metadata](https://api.librekitchen.org/openapi.json), [web health](https://librekitchen.org/api/health) and [published schemas](https://spec.librekitchen.org).
- [Registry domain record](https://rdap.publicinterestregistry.org/rdap/domain/knowingfood.org) and [public authoritative-NS lookup](https://dns.google/resolve?name=knowingfood.org&type=NS). These public records do not establish which signed-in registrar account controls the domain.
- Account and denial evidence came from read-only STS, Organizations, Identity Center, ECR and Lambda calls. No credentials or secret values are stored in this record.

## Resources to inspect after connecting KnownFood

These names are defined in the repository and historical handoff. Verify them against live resources before acting; they are not independently confirmed AWS deployment inventory.

| Resource | Source-defined target |
| --- | --- |
| Region | `us-east-1` |
| Staging web Lambda | `knownfood-staging-web` |
| Production web Lambda | `knownfood-prod-web` |
| Web image repository | `908244053445.dkr.ecr.us-east-1.amazonaws.com/knownfood-web` |
| Backend image repository | `908244053445.dkr.ecr.us-east-1.amazonaws.com/knownfood-backend` |
| Staging assets | `knownfood-staging-908244053445-web` |
| Production assets | `knownfood-prod-908244053445-web` |
| Environment definitions | `infra/terraform/envs/staging` and `infra/terraform/envs/prod` |

Inspect current image digests, Lambda environment/function URLs, CloudFront distribution IDs/aliases/origins, ACM issuance/SAN coverage and actual DNS/state inputs. Read existing secret metadata only as needed to verify its account, region and encryption key; no secret-value output is needed for infrastructure inventory. Preserve the deployed image digests and asset objects for rollback.

## Reservation IAM derivation

IAM Policy Autopilot **0.4.0** analyzed the actual TypeScript AWS SDK v3 call in `apps/web/src/lib/reservation-partners.ts`, with the web Terraform module, region `us-east-1` and the KnownFood account. From the repository root, the complete reproducible command is:

```sh
kf_repo_root="$(pwd)"
uvx iam-policy-autopilot@0.4.0 generate-policies \
  "$kf_repo_root/apps/web/src/lib/reservation-partners.ts" \
  --language typescript \
  --region us-east-1 \
  --account 908244053445 \
  --tf-dir "$kf_repo_root/infra/terraform/modules/web" \
  --service-hints secretsmanager \
  --pretty --explain '*'
```

The generated baseline identifies `secretsmanager:GetSecretValue` and the possible forwarded `kms:Decrypt` dependency. Terraform narrows secret access to the single configured full ARN and rejects a different account, region or wildcard. The supported secret uses the AWS managed `aws/secretsmanager` key, for which the [GetSecretValue permission contract](https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html) does not require a separate customer-key grant. The generated broad KMS candidate is therefore omitted. A customer-managed key requires a separately reviewed grant scoped to that specific key; it is not silently authorized by this module.

When no ARN is configured, Terraform adds neither the environment variable nor the policy. No policy was uploaded directly, and no secret value is included in Terraform inputs or state. The new mock-provider plan tests exercise the absent configuration, exact resource/action scope, account/region/wildcard rejection and independent offer-service configuration. Application tests exercise source precedence, map validation, cache expiry/rotation and fail-closed refreshes without contacting AWS.

## Release procedure

Use [the foundation rollout sequence](KNOWINGFOOD_FOUNDATION.md#canonical-domain-rollout) and [the active web runtime contract](../apps/web/README.md#runtime-configuration). First resolve the real staging sitemap API dependency, publish static assets from the exact immutable web image, and accept the existing staging hostname through its actual CloudFront path. For this release, retain the existing KnownFood.org production hostname, DNS and certificate after staging acceptance. The separate Knowing Food/new-domain transition remains deferred.

Do not run the historical Phase A handoff wholesale: it includes backend/worker, migration and ingestion changes beyond this web release. A source merge, a successful fixture test or a parked domain's HTTPS response does not complete the deployment gates above.
