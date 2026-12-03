# Deploy LibreKitchen to AWS

All commands below run from the platform repository root unless a different directory is shown. Use an AWS IAM Identity Center session for the **LibreKitchen member account `935087864170`**, organization `o-se355nigj8`, in `us-east-1`. The providers and remote backends enforce the account ID. The checkout and offline checks need no cloud credentials. The first apply starts billable resources.

## 1. Create the state bucket and runtime permissions boundaries

Use Terraform 1.10 or later and the checked-in provider lock files. CI pins the tested CLI version. Keep the bootstrap state in an encrypted operator-controlled location and retain it for future changes.

```sh
export AWS_REGION=us-east-1
aws sts get-caller-identity --query Account --output text
terraform -chdir=infra/terraform/bootstrap init
terraform -chdir=infra/terraform/bootstrap plan -out=bootstrap.plan
terraform -chdir=infra/terraform/bootstrap apply bootstrap.plan
```

The staging and production roots share the encrypted, versioned S3 bucket with separate state objects and native S3 lock files. State contains the generated database credential and signing secret. Restrict access to state and saved plans as you would to the application secrets. GitHub plan jobs can read their environment's state. Protect the corresponding GitHub environments and require review before executing changes to Terraform or its providers from contributors.

## 2. Delegate the domain and prepare the member account

Start in staging for the credit-optimized flagship. The example disables certificate waiting and compute so the initial apply can run before delegation or image publication.

```sh
stack=infra/terraform/environments/staging
cp "$stack/terraform.tfvars.example" "$stack/terraform.tfvars"
terraform -chdir="$stack" init
terraform -chdir="$stack" plan -target=module.platform.module.dns.aws_route53_record.validation \
  -target=module.platform.module.dns.aws_route53_record.dmarc -out=dns.plan
terraform -chdir="$stack" apply dns.plan
terraform -chdir="$stack" output name_servers
```

These targets create the zone, the ACM certificate request and its validation records, and the existing GoDaddy DMARC TXT record. Copy all four nameservers into GoDaddy's nameserver settings. Review any existing mail or verification records that must move with the zone. Check delegation with `dig +trace librekitchen.org NS` and check `dig _dmarc.librekitchen.org TXT`. The authoritative zone omits the parking and Domain Connect records.

If Cost Explorer already has a SERVICE monitor in this account, set `existing_anomaly_monitor_arn` to its ARN. Confirm Cost Explorer is enabled and confirm the SNS email subscription when it arrives. The budgets cover member-account spend. Staging alerts at 50% and 80% actual and 100% forecast against $100 monthly, with $15 anomaly alerts. Production uses $500 and $50. Budget notifications do not cap charges. [AWS Cost Anomaly Detection](https://docs.aws.amazon.com/cost-management/latest/userguide/getting-started-ad.html)

```sh
terraform -chdir="$stack" plan -out=foundation.plan
terraform -chdir="$stack" apply foundation.plan
```

The full foundation includes ECR, RDS, networking, secrets, queues and OIDC roles. Staging uses one ARM NAT instance, a single-AZ 20 GiB PostgreSQL 16 database, and three days of backups. The NAT instance is a single point of failure. Compute, EBS, public IPv4, load balancers, logs and data transfer contribute separately to cost. `nat_mode = "none"` isolates the private subnets. Workloads need working paths to ECR, Secrets Manager, CloudWatch and upstream APIs before launch. S3 and DynamoDB use gateway endpoints.

## 3. Publish the first ARM64 images and launch

Build immutable images from the release commit using an operator session that can push to the two ECR repositories. Publish the single-platform Lambda image with attestations disabled. Subsequent releases use GitHub OIDC.

```sh
api_repo=$(terraform -chdir="$stack" output -raw api_repository)
web_repo=$(terraform -chdir="$stack" output -raw web_repository)
registry=${api_repo%%/*}
release=$(git rev-parse HEAD)
aws ecr get-login-password | docker login --username AWS --password-stdin "$registry"
docker buildx build --platform linux/arm64 --provenance=false --sbom=false \
  -f docker/Dockerfile.fastapi-lambda-arm64 -t "$api_repo:$release" --push .
docker buildx build --platform linux/arm64 --provenance=false --sbom=false \
  -t "$web_repo:$release" --push apps/commons-web
for repo in "${api_repo#*/}" "${web_repo#*/}"; do
  aws ecr describe-images --repository-name "$repo" --image-ids imageTag="$release" \
    --query 'imageDetails[0].imageDigest' --output text
done
```

Set `api_image` and `web_image` to the corresponding `"@sha256:…"` values in the environment tfvars. Set `enable_compute = true`, `enable_ecs_web = true` and `enable_dns_validation_wait = true`. Apply the resulting plan with the bootstrap operator, including the final schema publisher permission for the new distribution. ACM must see public validation CNAMEs before CloudFront and API Gateway can attach the certificate.

```sh
terraform -chdir="$stack" plan -out=launch.plan
terraform -chdir="$stack" apply launch.plan
aws lambda invoke --function-name librekitchen-staging-migrate:live --payload '{}' /tmp/lk-migration.json
cat /tmp/lk-migration.json
curl -fsS https://api.librekitchen.org/healthz
curl -fsS https://librekitchen.org/api/health
curl -Is 'https://www.librekitchen.org/diets' | head -5
```

Check the invoke result for `{"migrated":true}` and the redirect for HTTP 301 to the apex path. The private migration function provisions `lk_app` and upgrades the schema. It alone reads the RDS-managed master and application secrets together. API, ingestion and connection handlers use the application database identity with certificate-verified TLS. `DATABASE_SECRET_ARN` references JSON with `username`, `password`, `dbname`, `host` and `port`. `DB_HOST` selects the private endpoint or production proxy. `SCOPED_TOKEN_SECRET_ARN` references a base64-encoded 48-byte signing secret. Local Compose continues to use uvicorn, `DATABASE_URL` and `SCOPED_TOKEN_SECRET`. Coordinate signing-key changes with token reissuance and Lambda version replacement.

The web service runs in private subnets behind HTTPS CloudFront and an ALB. Placement weights are four Spot to one on-demand. With one desired task, a Spot interruption can interrupt service. CloudFront forwards the viewer host and disables response caching for the dynamic web app. ECS supplies the public API, WebSocket and KnownFood origins at runtime with mock mode off. Docker build-time arguments are public only. Populate the live commons and issue operator API keys through the platform's normal onboarding. Optional guest handoff requires the server-only partner configuration described in the [web README](../../apps/commons-web/README.md).

## 4. Connect telemetry

Register the edge gateway with the Terraform `edge_thing_type` output, using its kitchen twin UUID as both Thing name and MQTT client ID. Attach an active device certificate to that Thing and attach the `edge_policy` output to the certificate. Use the account's IoT data endpoint with TLS client authentication. Publish probe or equipment readings to `librekitchen/<twin-uuid>/telemetry` with the active run and node identifiers. The topic rule binds the twin to the MQTT topic. The worker validates run ownership, writes the existing HACCP records, and broadcasts committed readings. Inspect the telemetry DLQ for repeatedly rejected samples before redrive.

The Next.js relay uses `LIBREKITCHEN_WS_TRANSPORT=apigateway` to open `wss://ws.librekitchen.org/?twin_id=<uuid>`. The operator key travels in the WebSocket handshake's `X-API-Key` header. Native FastAPI continues serving its original twin-specific path. Check a real stream using an operator who owns that twin. Confirm a sample appears in the console and its run's compliance endpoint.

## 5. Enable GitHub deployments

Create environments `staging`, `staging-plan`, `prod` and `prod-plan` as needed. Restrict releases and applies to protected main, and configure reviewers for privileged environments. The role trust matches the repository's numeric owner/repo IDs, environment and STS audience. Check each repository's immutable subject setting when transferring or replacing repositories. The optional KnownFood repository has its own owner and repo ID. Including it in the map does not grant platform deployment rights.

| Repository and environment | GitHub Actions variables |
| --- | --- |
| Platform, `<env>-plan` | `AWS_ROLE_TF_PLAN` from `oidc_plan_role`; `TERRAFORM_TFVARS_JSON` containing the nonsecret live configuration |
| Platform, `<env>` | `AWS_ROLE_TF_APPLY`, `AWS_ROLE_APP_DEPLOY` from role outputs, and the same `TERRAFORM_TFVARS_JSON` |
| Schema repo, `<env>` | `AWS_ROLE_SPEC_SYNC`, `SPEC_BUCKET`, `SPEC_DISTRIBUTION_ID` from stack outputs |
| Repository-level opt-in | `AWS_DEPLOY_ENVIRONMENT=staging` or `prod` enables app/schema releases on main pushes. Manual releases take an explicit environment. Set `LIBREKITCHEN_DOMAIN` if using another domain. |

Copy [the schema workflow](schemas-ci-cd.yml) into the schemas repository's workflows directory. It verifies generated contracts and publishes immutable, commit-addressed schema files plus a revalidated manifest. Only the manifest path is invalidated. Bootstrap ownership covers OIDC trust, publisher policy changes and runtime permissions boundaries. Application deploy jobs publish digest-pinned ARM64 images, run migrations before shifting Lambda aliases, and roll the ECS service to a new task definition. Failed smoke checks restore the previous live revision. Keep database migrations backward compatible with that revision. Backend and frontend tests run independently of deployment configuration.

## Production and offline verification

The production root selects Multi-AZ PostgreSQL, RDS Proxy, 14-day backups, deletion protection and a NAT gateway in each AZ. Each zone and globally named spec bucket must have one owner. To run both environments concurrently, give the second root a delegated subdomain such as `prod.librekitchen.org` and configure the GitHub domain variable accordingly. Use the staging `anomaly_monitor_arn` for the shared account monitor and reuse the account-wide OIDC provider and plan role. When promoting the apex, transfer ownership of shared resources and coordinate CloudFront alternate domain names before cutover.

```sh
terraform fmt -check -recursive infra/terraform
for root in infra/terraform/bootstrap infra/terraform/environments/{staging,prod} infra/terraform; do
  terraform -chdir="$root" init -backend=false -lockfile=readonly
  terraform -chdir="$root" validate
done
terraform -chdir=infra/terraform test
```

The root tests use mocked providers. An AWS plan, apply, registrar delegation and public endpoint smoke tests belong to the provisioned launch environment.
