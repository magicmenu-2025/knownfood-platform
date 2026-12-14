# KnownFood.org · Milestone 5 handoff

For the current Knowing.Food commercial website, use the [December 7 commercial cutover handoff](docs/COMMERCIAL_CUTOVER.md). The milestone instructions below record earlier deployments.


## Gastrophysics pillar · December 14, 2026

The food service owns plate composition, terminal plating specifications, physical simulations and station audits. The gateway forwards calls with the existing API credential. Specifications are private to the issuing key. Meal plans and photographs are operational data. The edition archive contains the public facts and bibliography.

| Resource | Included in this edition |
| --- | --- |
| Stack 2 | KSP-0008 and KSP-0009, KHB-0004, KPS-3301–3325 (PO-01–25), KTM-5201–5206, KKQ-5101–5102. The approved 5200 range preserves published physics methods. |
| Canonical database | Alembic revision `0004` seeds 39 reference groups, 15 myths, 25 operations, 24 rules, pigment and vessel profiles, and five rubric fixtures. The eighth table stores owner-scoped plans. |
| Metered POST | `/v1/pairings/compose` (3), `/v1/pairings/audit` (2), `/v1/plating/specify` (3), `/v1/plating/audit` (5), `/v1/plating/simulate` (1). |
| Metered GET | `/v1/knowledge/myths`, `/v1/knowledge/myths/{myth_id}`, `/v1/knowledge/references`, `/v1/knowledge/references/{ref_id}` (1 each). |
| MCP | `compose_plate_pairing`, `audit_plate_pairing`, `specify_plating_dag`, `audit_plated_dish`, `simulate_plating_physics`, `lookup_debunked_myths`. |
| Site | `/plating`, `/pairing`, `/myths` and `/references`, linked from the specification reader, recipes and DAGs, clinical diets, physics, kitchens and developer explorer. |

For a staged rollout, deploy the edition archive first with `python -m services.pipelines.plating_edition` using the pipeline's configured bronze bucket. Apply Alembic through the existing migration job, then apply the updated application grants. Release the food service, gateway with its pinned OpenAPI contract, and web build in that order. On staging exercise a metered simulator call, cross-key plan lookup, a missing bedside observation and all reference links. Roll application versions back before downgrading the database. Downgrading discards plating plans and removes the edition tables. The immutable evidence is retained.

The audit accepts calibrated image bytes and a co-registered segmentation mask, or measurements from a calibrated station. For object storage, configure `PLATING_PHOTO_BUCKET` and grant the food service read access to its station-photo prefix. Keys follow `plating/{issuing-key-uuid}/{sha256}.png` or `.jpg`. The station supplies segmentation, contour alignment and halo observations. The optional asynchronous semantic hook can annotate a result. Release depends on the deterministic measurements and bedside tests.

Local verification passed 166 pytest cases on PostgreSQL 16, including a migration round trip. The 55 gastrophysics unit tests cover all 766 executable engine statements. Ruff passed across the repository. Strict mypy passed for core, the food API and pipelines, and for the MCP entry point and tools with imported modules checked separately. Checking the full transitive MCP import tree also reaches earlier authoring, gateway and Culinary Physics modules with 56 type errors. The Next.js typecheck and production build passed. Chromium exercised the live thermal calculator, compose–specify–audit flow, missing-observation hold, clinical example, myth filters and evidence links.

Rebuild the public Markdown, JSON, registry, DAG schema index and ZIP with `python tools/build_plating_specs.py`. Published editions are checksum-pinned. Use a new catalog file and migration for subsequent editions. The source contains nine pigment states and seven tabulated thermal benchmark combinations. Material/shape combinations outside those seven use extrapolated coefficients. The five before/after rubric vectors replay the monograph. Its fifth redesign earns a recorded 94, but its specified green puree against blue misses the dual LRV gate. Measuring the real serving and passing each bedside test is required for clinical release.

The Next.js application in `apps/web` serves public search, Product Data Sheets, recall alerts and a developer portal. It consumes the canonical HTTPS API. Product pages use a one-hour incremental regeneration interval and include Product JSON-LD. The homepage counts a current formulation with at least one RD-reviewed or brand-attested assessment once. The number describes formulation coverage, not verification of every allergen.

## Run locally

Use Python 3.11, Node 22 or newer, Docker Compose and Terraform 1.6 or newer. From the repository root, start the backend in one terminal.

```sh
cp -n .env.example .env
docker compose up -d --wait
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
set -a
. ./.env
set +a
alembic upgrade head
python -m services.pipelines.seed_local
python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8000
```

In a second terminal run the following. The standalone `docker-compose` executable also supports the Compose command above.

```sh
cd apps/web
npm install
npm run typecheck
npm run dev -- --hostname 127.0.0.1 --port 3000
```

On a Mac with restricted filesystem events, prefix the dev command with `WATCHPACK_POLLING=1000`. Open [the local site](http://127.0.0.1:3000) or [the API docs](http://127.0.0.1:8000/docs). The seed contains ten synthetic product records, a synthetic recall and modeled fixture prices. Searching for “creamer” and excluding sesame returns no strict match. Checking “Include NII” includes the creamer. Selecting an earlier formulation changes its label, nutrition, composition and evidence. Prices and active recalls are product-level information.

## Configuration

| Setting | Consumer and meaning |
|---|---|
| `DATABASE_URL` | Local application/Alembic psycopg 3 URL. Takes precedence over secret-based connection settings. |
| `DATABASE_SECRET_ARN`, `DATABASE_HOST` | AWS runtime reads the named secret containing `username` and `password`, connects with TLS on port 5432 to database `knownfood`. API uses the proxy endpoint. Worker uses the private RDS endpoint. |
| `ODBL_FALLBACK_DATABASE_URL` | Optional separate, read-only ODbL connection for explicit public/Free API fallback. Public PDS pages and the batch resolver use canonical data. |
| `CORS_ORIGINS` | Comma-separated origins for direct browser API access. The web console uses an allowlisted same-origin relay. |
| `POSTGRES_PASSWORD`, `POSTGRES_PORT`, `LOCALSTACK_PORT` | Local Compose password and port overrides. Match the local database URL to any overrides. |
| `TEST_DATABASE_ADMIN_URL` | Optional separate PostgreSQL 16 test server with permission to create disposable databases and extensions. |
| `BRONZE_DIR`, `S3_BUCKET_BRONZE` | Archive locally in `.bronze` by default, or use the specified S3 bucket. |
| `AWS_REGION`, `AWS_ENDPOINT_URL` | Region is `us-east-1`. Endpoint override is for local emulation. |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`, `AWS_PROFILE` | Standard AWS credential chain. Compose uses test credentials for LocalStack. Use a KnownFood deployment profile for Terraform and assigned IAM roles in AWS. |
| `FDC_API_KEY`, `AMS_API_KEY` | Credentials for selected FDC API IDs and protected AMS reports. Public download URLs can use the bulk connectors. |
| `FEED_CONFIG_S3_URI`, `FEED_SECRET_ARN` | Worker reads the Silver configuration object. Optional Secrets Manager JSON supplies the FDC/AMS keys. |
| `KNOWNFOOD_API_URL`, `SITE_URL` | Next server API origin and canonical public site origin. Local defaults are `http://127.0.0.1:8000` and `http://localhost:3000`. Use public HTTPS origins in AWS. |
| `PORT`, `HOSTNAME`, `AWS_LWA_PORT` | Web container listens on all interfaces on 8080 for Lambda Web Adapter. |
| Terraform `config` | Copy `infra/terraform/config.tfvars.example` into the selected environment as `terraform.tfvars`. Set both account IDs, domain, zone, certificate, three ECR image digests, worker repo ARN and two database secret ARNs. Worker sizing, ingestion schedules, alert destinations and the staging off-hours switch are described in the Phase A rollout. Terraform also accepts the object through `TF_VAR_config`. |

## Validate a checkout

```sh
. .venv/bin/activate
ruff check .
mypy packages/core services/api services/pipelines
pytest
node --test tests/unit/www_redirect.test.cjs
(cd apps/web && npm install && npm run typecheck && npm run build)
terraform fmt -check -recursive infra/terraform
for env in staging prod; do
  terraform -chdir="infra/terraform/envs/$env" init -backend=false
  terraform -chdir="infra/terraform/envs/$env" validate
done
```

The Python integration suite needs the local database. Terraform validation downloads the providers and checks configuration without AWS credentials. To run the web module’s production and staging plan tests with a mocked AWS provider, use Terraform 1.9 or newer:

```sh
terraform -chdir=infra/terraform/modules/web init -backend=false
terraform -chdir=infra/terraform/modules/web test
```

The generated web schema is `apps/web/lib/contracts.ts`. Regenerate it after a wire-contract change with `npx openapi-typescript http://127.0.0.1:8000/openapi.json -o lib/contracts.ts` from the web directory. Search summaries and version-list envelopes are typed in the web client because those API routes expose open JSON objects in OpenAPI.

## Deploy staging in the isolated AWS account

1. **Establish identity and billing.** Select the dedicated KnownFood profile. Verify the actual account with `aws sts get-caller-identity`. Compare against the independently confirmed MagicMenu account ID. All resources run in us-east-1, with CloudFront serving globally. Create a monthly AWS Budget for the credit target and name a recipient for billing and CloudWatch alerts. The provider rejects credentials outside the configured account.
2. **Bootstrap state.** For each environment create its own private, encrypted, versioned S3 state bucket and on-demand DynamoDB table. Use a string partition key named `LockID`. Grant the deployment identity access to that environment’s state and locks. Copy `backend.hcl.example` to `backend.hcl`, replacing the bucket, table and allowed account ID. These bootstrap resources exist independently of the application stack.
3. **Prepare DNS, credentials and images.** Use a Route53 public zone controlled by KnownFood. Obtain an issued us-east-1 ACM certificate covering the environment’s website and API names. Staging defaults for domain `staging.knownfood.org` are `staging.knownfood.org` and `api-staging.knownfood.org`. The production certificate must cover `knownfood.org`, `www.knownfood.org` and `api.knownfood.org`. Create separate Secrets Manager secrets for `knownfood_api` and `knownfood_ingest` with distinct generated passwords and JSON keys `username`, `password`. Use the Secrets Manager service key for these application secrets, as the runtime policies are scoped to GetSecretValue. RDS manages the separate master secret with the database KMS key.
4. **Build release artifacts.** Create KnownFood ECR repositories for the backend and web, authenticate Docker to the account’s registry, and push single-architecture Linux amd64 images. The API and worker can share the backend digest. The web image includes the standalone Next server and Lambda Web Adapter. Populate the Terraform configuration with immutable image digests.

```sh
# Set BACKEND_TAG and WEB_TAG to full KnownFood ECR tag references.
docker buildx build --platform linux/amd64 --provenance=false --push -t "$BACKEND_TAG" .
docker buildx build --platform linux/amd64 --provenance=false --push -t "$WEB_TAG" --build-context kitchen_demo=packages/kitchen-demo apps/web
```

5. **Initialize, review and deploy.** Fill in `terraform.tfvars` from the example. Keep schedules disabled for first deployment. These commands are the deployment sequence for an authorized operator.

```sh
cd infra/terraform/envs/staging
terraform init -reconfigure -backend-config=backend.hcl
terraform validate
terraform plan -out=staging.tfplan
terraform show staging.tfplan
terraform apply staging.tfplan
terraform output database_host
terraform output admin_secret_arn
```

6. **Initialize PostgreSQL.** On a trusted maintenance runner with private connectivity to the RDS endpoint and the jobs security group, install the backend artifact. Provide its own short-lived IAM access to the RDS master secret and its KMS key. Set `DATABASE_SECRET_ARN` to the master secret and `DATABASE_HOST` to the database endpoint. Run `alembic upgrade head` with `DATABASE_URL` unset. Using that administrator connection, create LOGIN roles `knownfood_api` and `knownfood_ingest`, set their passwords to the corresponding application-secret values, and execute `infra/postgres/application-grants.sql`. The maintenance runner owns migrations. Application roles have no grants on `odbl_isolated`. Verify RDS Proxy target health and API `/health`.
7. **Publish static assets from the exact web image.** CloudFront serves immutable `/_next/static/*` files from the private web bucket via OAC. The default behavior forwards dynamic requests to the IAM-protected Lambda URL with edge caching disabled. The server regenerates PDS pages hourly and keeps its incremental cache per warm Lambda instance in `/tmp`. A future OpenNext origin can reuse the static/dynamic route split.

```sh
# WEB_IMAGE is the digest used by Terraform. WEB_BUCKET is knownfood-staging-ACCOUNTID-web.
docker pull --platform linux/amd64 "$WEB_IMAGE"
cid=$(docker create --platform linux/amd64 "$WEB_IMAGE")
asset_dir=$(mktemp -d)
docker cp "$cid:/opt/site/.next/static/." "$asset_dir"
docker rm "$cid"
aws s3 sync "$asset_dir" "s3://$WEB_BUCKET/_next/static/" --cache-control 'public,max-age=31536000,immutable'
```

8. **Configure ingestion.** Upload the reviewed feed template to `config/feeds.json` in the environment’s `normalized-silver` bucket. It includes pinned USDA Foundation, SR Legacy and Branded JSON archives, the CN label and Food Buying Guide workbooks, openFDA enforcement pages, and rolling AMS and BLS series. Replace release URLs when USDA publishes a new bulk archive or CN workbook. [Production feed template](infra/config/feeds.prod.example.json)

Apply Alembic revision `0003` and rerun `infra/postgres/application-grants.sql` as the migration owner before rolling out the worker and API images. Apply the corresponding Terraform task policy and task definition. The worker uses bounded chunks for downloads, hashes the complete file, checks for an existing Bronze object, and uploads from disk. Allow temporary disk space for the largest compressed input. The supported FDC bulk format is JSON, either raw or a single JSON member in a ZIP.

| Queue message | Worker behavior |
| --- | --- |
| `{"job":"fdc"}` / `{"job":"cn"}` | Stream a source, resolve identifiers together and commit each batch with its source URL, checksum and row offset. |
| `{"job":"recalls"}` | Read the configured number of openFDA pages and publish recall evidence. |
| `{"job":"pricing"}` | Refresh government series and public awards, publish `indices/latest.json` in Silver, then reprice active products. |
| `{"job":"reprice_all"}` | Reprice from the existing Silver snapshot in batches of 2,500. |

`INGEST_BATCH_SIZE` defaults to 1,000 and accepts 1–2,500. Terraform exposes it as `config.ingest_batch_size`. To resume a Spot interruption, submit the same job. The worker reparses the archive, skips committed offsets and publishes the remaining records. A new archive checksum causes a fresh comparison with current formulation hashes. Batch logs include the cumulative processed count, batch inserts, versions, unchanged rows, checkpoint skips, anomalies, elapsed seconds and process peak RSS.

AMS resolves the latest comparable report in a 30-day window by default. The template selects 73% ground beef and converts the AMS hundredweight quotation to dollars per pound. The BLS average price is in dollars per pound. The food-at-home CPI and meat/poultry/fish PPI scale dated retail and wholesale dollar benchmarks using their reference-month index values. `FEED_SECRET_ARN` can supply `AMS_API_KEY` for protected MARS sections. A timeout or server error retains the last valid series. A cold start with no observations fails before publication. Products without a comparable category, unit and pack receive no new estimate.

For a public institutional award, add a `public_bids` entry with the official public URL, a single comparable commodity category, `license_tier` of `PUBLIC_DOMAIN_US_GOV`, and the documented `public_domain_basis`. Use CSV or XLSX columns `brand`, `mfr_num` or `gtin`, `description`, `pack_size`, `unit_price`, `pricing_uom`, `region`, and `bid_date`. Store identifiers as text to retain leading zeros. Calibration uses the most recent award date for each region and physical unit and applies to broadline estimates in that region.

**Sitemap API for Prompt A2.** `GET /v1/sitemap/manifest?shard_size=25000` returns `total_products`, `shard_size`, `total_shards`, and `last_modified` (null for an empty catalog). Use that same size with `GET /v1/sitemap/shards/{shard_index}`. Indices start at zero. Each page returns `shard_index`, `count`, and `items` containing `slug` and `updated_at` in ascending creation-time and product-UUID order. Both reads use active canonical products, require no credentials, and advertise a one-hour public cache. An empty or out-of-range shard returns 404. Sizes outside 1–50,000 return 422. Each request reads one database snapshot. A later catalog change can shift page boundaries between requests.

**Phase A1 verification, December 1, 2026.** Local Python 3.11 and PostgreSQL 16 passed Alembic upgrade, downgrade and schema comparison, Ruff, mypy (52 source files), and all 96 tests. The 5,000-record ZIP expanded beyond 100 MiB. Ten 500-record transactions produced 5,000 products and formulations at 30.9 MiB peak traced Python heap. Replay produced zero additional versions at 28.3 MiB. A separate interruption test resumed with a different batch size.

A disposable 500,000-active-product database served the final 25,000-item shard with two index-only scans and zero heap fetches. PostgreSQL measured 80.8 ms for the shard query and 50.7 ms for the manifest. The warm local HTTP request for the 1.65 MB shard took 155.3 ms including serialization and transfer. The numbered shard first locates its boundary by position in the covering index, then reads the page by key.

Live-source smoke tests archived all three template FDC releases and both USDA workbooks locally and parsed the first product from each. The pricing worker consumed the live AMS report and three BLS series, wrote the Silver snapshot in LocalStack, and produced retail and foodservice estimates in disposable PostgreSQL. A standalone repricing run wrote zero duplicates. LocalStack also verified the archived SHA-256 and multipart upload of a 10 MiB file.

Send a message such as `{"job":"cn"}` to the environment’s ingestion queue for an initial run. EventBridge Pipes starts a Standard Step Functions execution. The workflow waits for a Spot task and retries failed tasks. The SQS DLQ covers dispatch failures, and a separate CloudWatch alarm tracks failed state-machine executions. After validating configured feeds, enable the daily recall, weekly pricing and monthly FDC and CN schedules with a reviewed plan. API Lambda errors also have an alarm. Attach operational notification actions for the chosen on-call destination.

9. **Run staging acceptance.** Open the public site, check a known product and an unresolved query, inspect a strict allergen exclusion, issue a Free key, exercise batch resolution, and inspect usage. Test an authorized RD credential with product-specific affirmative evidence. Confirm CloudFront response headers and that a key response is never shared between clients. Provision prod through its separate environment configuration, backend and credentials.

### Production www redirect

The Phase A transfer procedure below upgrades the existing production distributions and Route 53 records in the current authoritative zone. GoDaddy remains the registrar. Preserve the established nameserver delegation and certificate validation records.

### Cost assumptions

The monthly target is approximately $155 for one lightly used MVP environment. The largest baseline costs are RDS compute and storage, RDS Proxy and two Secrets Manager endpoint interfaces. Staging uses single-AZ `db.t4g.medium`, 20 GiB of gp3 storage, no NAT Gateway, on-demand Lambda, and scheduled Spot compute. The worker attaches a public IP solely for outbound feed and registry access with zero inbound security-group rules. API and database traffic stays private. Production enables Multi-AZ, longer backup retention and deletion protection. A second running environment, Multi-AZ, bulk ingestion, traffic and log storage can exceed the target. Price the selected configurations and confirm credit eligibility before deployment. [AWS Pricing Calculator](https://calculator.aws/)

## MagicMenu integration

Keep the API key in MagicMenu’s server-side secret store. Send `X-API-Key` over HTTPS to KnownFood. `POST /v1/resolve/batch` accepts up to 100 ordered line items with GTIN, manufacturer number and brand, or a description and pack size. Results preserve order and carry match method, confidence, canonical product ID, current PDS, six-state allergen assessments, graph summary and modeled price bands. An empty match list is unresolved. Preserve missing nutrients and unknown allergen states through clinical decisions.

`POST /v1/reviews` requires an RD-authorized key and the expected current formulation, product and evidence IDs. Reviewer identity comes from the authenticated credential. A stale version returns HTTP 409. A successful review creates a successor and an audit trail. Free keys have 5,000 monthly calls and 60 RPM, Dev keys have 50,000 and 300 RPM, and Enterprise limits are configurable. Use the `Retry-After` response on HTTP 429. The developer portal lists Developer Sandbox, prepaid credit packs, Starter, Growth, Scale and Enterprise. An operator provisions paid keys and tracks prepaid credits.

The local setup uses synthetic fixture evidence. Keep staging and production ingestion limited to classified sources. [Repository operating contract](AGENTS.md) · [Backend API reference](README.md)

## Handoff verification · December 1, 2026

- Next.js 16.4.6 completed type generation, TypeScript checking and the production build. A request to the built standalone server returned a PDS cache miss, then HTTP 200 with a cache hit and `s-maxage=3600` on the next request.
- A local Chrome session exercised instant search, PDS JSON-LD, the nutrition basis toggle, formulation selection, strict/NII filtering, active recalls, key issuance, an authenticated batch lookup and mobile layout. The running local API returned 10 indexed products, zero current formulations with verified assessments, and one active synthetic allergen recall.
- Terraform formatting passed. Staging and prod each initialized with the backend disabled and validated with AWS provider 6.74.0. AWS provisioning and deployed acceptance remain operator steps.
- Eight local redirect tests passed, including encoded paths, repeated and bare query parameters, static assets, POST, and apex pass-through. Two Terraform plan tests passed with the AWS provider mocked. The public HTTPS check is documented under [Production www redirect and cutover](#production-www-redirect-and-cutover).
- Ruff passed, mypy checked 45 Python files, and all 83 pytest cases passed. Starlette emitted one deprecation warning about its test client’s HTTPX integration.

## Staging operations

The staging website and API run in the dedicated KnownFood AWS account `908244053445` in `us-east-1`. GoDaddy serves the two staging hostnames and their certificate-validation records. A $155 monthly budget has 80% and 100% actual-spend notifications. The staging alarm topic covers API errors and ingestion failures. [Staging website](https://staging.knownfood.org) · [Staging API health](https://api-staging.knownfood.org/health)

An active FDA event may have a pending official recall number. API consumers should display `fda_event_id` alongside the pending status when `recall_number` is null. Ingestion matches the event, product and lot when FDA assigns a number, retaining the KnownFood recall ID and product links.

## Phase A Production Rollout

Run these commands during the release window from an approved checkout containing A1 and A2. Local verification passed 96 Python tests, eight exact redirect tests, the production Next.js build, and nine mocked Terraform plans across web, database and ingestion modules. A standalone web server streamed a 25,000-product XML file of 6,114,000 bytes, and a separate check matched ten local product URLs and modification times to the API. The live migration, DNS transfer, cache-hit checks, catalog count and search-engine submissions are operator steps.

### 1. Verify identity and publish the images

Use Bash with AWS CLI v2, Docker Buildx, Terraform, jq and curl. The existing profile name refers to the dedicated KnownFood member account. Use the same shell for the workstation blocks.

```bash
set -euo pipefail
export AWS_PROFILE=knownfood-staging AWS_REGION=us-east-1 AWS_DEFAULT_REGION=us-east-1
aws sso login --profile "$AWS_PROFILE"
ACCOUNT=908244053445
test "$(aws sts get-caller-identity --query Account --output text)" = "$ACCOUNT"
ROOT=$(git rev-parse --show-toplevel)
cd "$ROOT"
test -z "$(git status --porcelain --untracked-files=normal)"
RELEASE=$(git rev-parse HEAD)
REGISTRY="$ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com"
WORK=$(mktemp -d)
aws ecr get-login-password | docker login --username AWS --password-stdin "$REGISTRY"
for repo in knownfood-backend knownfood-web; do
  context=.
  inputs=()
  if [[ $repo == knownfood-web ]]; then
    context=apps/web
    inputs=(--build-context kitchen_demo=packages/kitchen-demo)
  fi
  docker buildx build --platform linux/amd64 --provenance=false --sbom=false \
    --push -t "$REGISTRY/$repo:$RELEASE" "${inputs[@]}" "$context"
done
image() {
  local digest
  digest=$(aws ecr describe-images --repository-name "$1" --image-ids imageTag="$RELEASE" \
    --query 'imageDetails[0].imageDigest' --output text)
  [[ $digest =~ ^sha256:[0-9a-f]{64}$ ]] || return 1
  echo "$REGISTRY/$1@$digest"
}
BACKEND_IMAGE=$(image knownfood-backend)
WEB_IMAGE=$(image knownfood-web)
docker pull --platform linux/amd64 "$WEB_IMAGE"
cid=$(docker create --platform linux/amd64 "$WEB_IMAGE")
mkdir "$WORK/static"
docker cp "$cid:/opt/site/.next/static/." "$WORK/static/"
docker rm "$cid"
```

### 2. Prepare each environment and migrate its database

Start with `ENV=staging`. Complete staging acceptance in step 4 before repeating steps 2–4 with `ENV=prod`. Each environment needs its existing private `backend.hcl` and account-specific `terraform.tfvars`. The release override preserves the current database class and environment-specific secrets. Both environments use the existing confirmed KnownFood alarm topic. Check available RDS storage and set a budget appropriate to the full release before starting the bulk run.

```bash
ENV=staging   # set to prod on the second pass
DIR="$ROOT/infra/terraform/envs/$ENV"
tf() { terraform -chdir="$DIR" "$@"; }
tf init -reconfigure -backend-config=backend.hcl
ALERT_TOPIC="arn:aws:sns:$AWS_REGION:$ACCOUNT:knownfood-staging-alarms"
aws sns list-subscriptions-by-topic --topic-arn "$ALERT_TOPIC" --output json |
  jq -e 'any(.Subscriptions[]; .Protocol=="email" and (.SubscriptionArn|startswith("arn:")))'
printf 'jsonencode(var.config)\n' | tf console |
  jq -e --arg backend "$BACKEND_IMAGE" --arg web "$WEB_IMAGE" --arg topic "$ALERT_TOPIC" \
  'fromjson | {config: (. + {api_image:$backend,worker_image:$backend,web_image:$web,
    worker_cpu:1024,worker_memory:2048,worker_ephemeral_storage_gib:30,
    ingest_alert_topic_arn:$topic,schedules_enabled:false})}' > "$WORK/$ENV.json"
install -m 600 "$WORK/$ENV.json" "$DIR/phase-a.auto.tfvars.json"
aws s3 sync "$WORK/static/" "s3://knownfood-$ENV-$ACCOUNT-web/_next/static/" \
  --cache-control 'public,max-age=31536000,immutable'
aws rds describe-db-instances --db-instance-identifier "knownfood-$ENV" \
  --query 'DBInstances[0].[DBInstanceStatus,DBInstanceClass,AllocatedStorage,MaxAllocatedStorage]'
```

On the **private maintenance runner** for this environment, use the same release checkout and its Python 3.11 environment. Set `ENV` to the selected environment. Use its migration role with network access to the DB and permission to read and decrypt the RDS-managed master secret. The runtime API and ingestion roles retain their application grants.

```bash
set -euo pipefail
: "${ENV:?select staging or prod}"
[[ $ENV == staging || $ENV == prod ]]
export AWS_DEFAULT_REGION=us-east-1
test "$(aws sts get-caller-identity --query Account --output text)" = 908244053445
unset DATABASE_URL
aws rds wait db-instance-available --db-instance-identifier "knownfood-$ENV"
DATABASE_HOST=$(aws rds describe-db-instances --db-instance-identifier "knownfood-$ENV" \
  --query 'DBInstances[0].Endpoint.Address' --output text)
DATABASE_SECRET_ARN=$(aws rds describe-db-instances --db-instance-identifier "knownfood-$ENV" \
  --query 'DBInstances[0].MasterUserSecret.SecretArn' --output text)
export DATABASE_HOST DATABASE_SECRET_ARN
python -m pip install .
python -m alembic upgrade head
python - <<'PY'
from pathlib import Path
from sqlalchemy import create_engine
from packages.core.db import database_url
engine = create_engine(database_url(), isolation_level="AUTOCOMMIT")
with engine.connect() as db:
    db.exec_driver_sql(Path("infra/postgres/application-grants.sql").read_text())
    assert db.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one() == "0003"
    for role in ("knownfood_api", "knownfood_ingest"):
        assert not db.exec_driver_sql(
            "SELECT has_schema_privilege(%s,'odbl_isolated','USAGE')", (role,)
        ).scalar_one()
PY
```

### 3. Transfer the existing production www alias

Skip this section for staging. For the existing live production site, complete it **before** the full prod apply. CloudFront requires exclusive ownership of the exact alternate domain. Prepare an alias-free redirect distribution, move ownership with a single same-account CloudFront operation, then change record types in one transactional Route 53 batch. Cached answers for the old CNAME still reach CloudFront throughout the transition. [AWS alias transfer](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/alternate-domain-names-move-options.html)

```bash
test "$ENV" = prod
WWW=www.knownfood.org
ZONE=$(jq -er '.config.zone_id' "$DIR/phase-a.auto.tfvars.json")
tf plan -var=prepare_www_transfer=true \
  -target='module.platform.module.web.aws_cloudfront_distribution.redirect[0]' -out=prepare-www.tfplan
tf show prepare-www.tfplan   # target and its dependencies only; existing site and DNS stay live
tf apply prepare-www.tfplan
aws cloudfront list-distributions --output json > "$WORK/distributions.json"
SOURCE=$(jq -er '.DistributionList.Items[] | select((.Aliases.Items // []) | index("knownfood.org")) | .Id' "$WORK/distributions.json")
TARGET=$(jq -er '.DistributionList.Items[] | select(.Comment=="knownfood-prod www HTTPS redirect") | .Id' "$WORK/distributions.json")
test "$SOURCE" != "$TARGET"
aws cloudfront wait distribution-deployed --id "$TARGET"
TARGET_HOST=$(aws cloudfront get-distribution --id "$TARGET" --query Distribution.DomainName --output text)
jq -n --arg n "_$WWW" --arg v "\"$TARGET_HOST\"" \
  '{Changes:[{Action:"CREATE",ResourceRecordSet:{Name:$n,Type:"TXT",TTL:60,ResourceRecords:[{Value:$v}]}}]}' > "$WORK/proof.json"
change() {
  local id
  id=$(aws route53 change-resource-record-sets --hosted-zone-id "$ZONE" \
    --change-batch "file://$1" --query ChangeInfo.Id --output text)
  aws route53 wait resource-record-sets-changed --id "$id"
}
change "$WORK/proof.json"  # on retry, reuse an existing identical proof
aws cloudfront associate-alias --target-distribution-id "$TARGET" --alias "$WWW"
aws cloudfront wait distribution-deployed --id "$TARGET"
aws cloudfront wait distribution-deployed --id "$SOURCE"
aws cloudfront get-distribution-config --id "$TARGET" --output json |
  jq -e --arg w "$WWW" '(.DistributionConfig.Aliases.Items // []) | index($w) != null'
aws cloudfront get-distribution-config --id "$SOURCE" --output json |
  jq -e --arg w "$WWW" '(.DistributionConfig.Aliases.Items // []) | index($w) == null'
probe='/search?q=cream%20cheese&tag=a&flag&tag=b'
www_check() {
  local headers
  headers=$(curl --path-as-is -fsS -D - -o /dev/null "$@" "https://$WWW$probe" | tr -d '\r')
  grep -Eq '^HTTP/[^ ]+ 308' <<< "$headers"
  local location
  location=$(awk 'tolower($1)=="location:" {sub(/^[^:]*: */, "");print}' <<< "$headers")
  test "$location" = "https://knownfood.org$probe"
}
www_check --connect-to "$WWW:443:$TARGET_HOST:443"
aws route53 list-resource-record-sets --hosted-zone-id "$ZONE" --output json |
  jq -e --arg n "$WWW." '[.ResourceRecordSets[] | select(.Name==$n and .Type=="CNAME")]
    | if length==1 and (.[0].ResourceRecords[0].Value|rtrimstr("."))=="knownfood.org" then .[0]
      else error("Inspect current www record before transfer") end' > "$WORK/old-www.json"
jq -n --slurpfile old "$WORK/old-www.json" --arg n "$WWW" --arg v "$TARGET_HOST" \
  '{Changes:([{Action:"DELETE",ResourceRecordSet:$old[0]}] +
    (["A","AAAA"] | map({Action:"CREATE",ResourceRecordSet:{Name:$n,Type:.,AliasTarget:{
      DNSName:$v,HostedZoneId:"Z2FDTNDATAQYW2",EvaluateTargetHealth:false}}})))}' > "$WORK/www-dns.json"
change "$WORK/www-dns.json"
www_check
tf state rm 'module.platform.module.web.aws_route53_record.www[0]'
for type in A AAAA; do
  tf import "module.platform.module.web.aws_route53_record.www_alias[\"$type\"]" "${ZONE}_${WWW}_${type}"
done
```

If a step is interrupted, inspect both distributions’ aliases and the authoritative records before resuming. The DNS batch either completes as a unit or leaves the CNAME intact. During the transfer, the original distribution still has its working redirect. Before the full apply, an operator can return ownership with `aws cloudfront associate-alias --target-distribution-id "$SOURCE" --alias "$WWW"` after preparing the source as the transfer target, then reverse the DNS batch atomically if needed. Keep the previous images and static assets available for application rollback.

### 4. Apply the reviewed plan and verify the public paths

```bash
tf plan -out=phase-a.tfplan
tf show phase-a.tfplan
# Review account, image digests, DB replacement/deletion, and each CloudFront/DNS change.
tf apply phase-a.tfplan
if [[ $ENV == staging ]]; then SITE=https://staging.knownfood.org; API=https://api-staging.knownfood.org
else SITE=https://knownfood.org; API=https://api.knownfood.org; fi
curl -fsS "$API/health" | jq -e '.status=="ok"'
curl -fsS "$SITE/robots.txt" | grep -Fx "Sitemap: $SITE/sitemap.xml"
curl -fsS "$SITE/sitemap.xml" | xmllint --noout -
curl -fsS "$SITE/sitemaps/static.xml" | xmllint --noout -
curl -fsS "$SITE/sitemaps/products-0.xml" | xmllint --noout -
slug=$(curl -fsS "$API/v1/sitemap/shards/0?shard_size=1" | jq -er '.items[0].slug | @uri')
curl -fsS "$SITE/product/$slug" -o "$WORK/pds.html"
grep -Fq 'application/ld+json' "$WORK/pds.html"
curl -fsS -D "$WORK/pds.headers" -o /dev/null "$SITE/product/$slug"
grep -i 'x-cache: Hit from cloudfront' "$WORK/pds.headers"
grep -i 's-maxage=3600' "$WORK/pds.headers"
if grep -qi '^set-cookie:' "$WORK/pds.headers"; then exit 1; fi
curl -fsS -D - -o /dev/null "$SITE/api/catalog/search?limit=1" | grep -i 'private, no-store'
if [[ $ENV == prod ]]; then www_check; fi
```

Use the same client and CloudFront point of presence for the warm GET. Once staging passes, repeat steps 2–4 for prod. A normal full prod plan after the transfer should preserve both new DNS aliases and remove the viewer-request association from every primary behavior.

### 5. Load the production catalog, enable schedules, submit the sitemap

```bash
test "$ENV" = prod
SILVER="knownfood-prod-$ACCOUNT-normalized-silver"
aws s3 cp infra/config/feeds.prod.example.json "s3://$SILVER/config/feeds.json" --content-type application/json
MACHINE="arn:aws:states:$AWS_REGION:$ACCOUNT:stateMachine:knownfood-prod"
aws stepfunctions list-executions --state-machine-arn "$MACHINE" --status-filter RUNNING --output json |
  jq -e '.executions | length==0'
curl -fsS "$API/v1/stats" | jq .
for job in cn fdc recalls pricing; do
  run=$(aws stepfunctions start-execution --state-machine-arn "$MACHINE" \
    --input "$(jq -nc --arg job "$job" '[{job:$job}]')" --query executionArn --output text)
  echo "$job $run"
  while true; do
    status=$(aws stepfunctions describe-execution --execution-arn "$run" --query status --output text)
    case "$status" in SUCCEEDED) break;; RUNNING) sleep 60;; *) echo "$job $status" >&2; exit 1;; esac
  done
  aws stepfunctions describe-execution --execution-arn "$run" --query output --output text |
    jq -e '(.Containers // .containers) | length>0 and all(.[]; (.ExitCode // .exitCode)==0)'
  curl -fsS "$API/v1/stats" | jq .
done
curl -fsS "$API/v1/stats" | jq -e '.indexed_skus >= 400000'
aws s3api head-object --bucket "$SILVER" --key indices/latest.json --query LastModified
jq '.config.schedules_enabled=true' "$DIR/phase-a.auto.tfvars.json" > "$WORK/schedules.json"
install -m 600 "$WORK/schedules.json" "$DIR/phase-a.auto.tfvars.json"
tf plan -out=schedules.tfplan
tf show schedules.tfplan
tf apply schedules.tfplan
for job in recalls pricing fdc cn; do
  aws events describe-rule --name "knownfood-prod-$job" --query '[Name,State,ScheduleExpression]'
  aws events list-targets-by-rule --rule "knownfood-prod-$job" --query 'Targets[].[Arn,DeadLetterConfig.Arn]'
done
manifest=$(curl -fsS "$API/v1/sitemap/manifest")
jq -e '.total_products >= 400000 and .total_shards > 0' <<< "$manifest"
last=$(jq -r '.total_shards-1' <<< "$manifest")
curl -fsS "$SITE/sitemaps/products-$last.xml" | xmllint --noout -
```

The 400,000 threshold is a release acceptance check. Investigate release sizes, identity deduplication, disk capacity and batch logs in `/ecs/knownfood-prod` if the count falls short. Rerun the affected job with the same release to resume. Jobs submitted above use the same batch-shaped input as the SQS pipe. Scheduled jobs target the ingestion queue with an EventBridge delivery DLQ. The queue also redrives failed dispatches to that DLQ. Monitor the `knownfood-prod-ingestion-dlq` and `knownfood-prod-ingestion-failures` alarms and the existing production alarm notifications. Daily recalls run at 06:00 UTC, Monday pricing at 07:00 UTC, monthly FDC on day 1 at 08:00 UTC and CN on day 2 at 08:00 UTC.

Repeat the step 4 checks after the one-hour sitemap freshness window, or invalidate `/sitemap.xml` and `/sitemaps/*` on the primary distribution after the initial load. Verify the last shard also loads. In the verified `knownfood.org` property, submit `https://knownfood.org/sitemap.xml` under **Sitemaps** in each console and check its subsequent fetch status. [Google Search Console](https://search.google.com/search-console) · [Bing Webmaster Tools](https://www.bing.com/webmasters/)

### Cache and cost decisions

The apex distribution has zero edge-function invocations. Only the dedicated www distribution invokes the existing Lambda@Edge version. Its raw query string preserves interleaved duplicates, bare keys and percent encoding. The CloudFront Functions query object groups repeated keys and cannot reconstruct every original query byte. At published Lambda@Edge rates, each million apex requests removed saves $0.60 in request charges plus billed duration. Remaining redirect cost depends on measured www traffic. CloudFront delivery, origin Lambda and data transfer are separate charges. [AWS Lambda pricing](https://aws.amazon.com/lambda/pricing/)

Product pages cache for one hour with one day of stale-while-revalidate. Formulation selection lives in client state. CloudFront ignores query strings and cookies and separates Next.js HTML and router responses by their routing headers. Public metadata uses the same origin-controlled TTL. The relay, developer console, search and default behavior use CachingDisabled. Static assets retain their immutable one-year headers and private S3 origin.

Fargate Spot defaults to 1 vCPU, 2 GiB RAM and 30 GiB scratch per task. Tune `worker_cpu`, `worker_memory` and `worker_ephemeral_storage_gib` against CloudWatch RSS and bulk file sizes. Staging keeps an overridable `instance_class` default of `db.t4g.medium`. Set staging `config.enable_offhours_rds_stop=true` to start the DB at 07:00 and stop it at 18:00 Monday–Friday, Denver time. This schedules 55 of 168 weekly hours on, saving about 67% of scheduled DB compute hours before startup and shutdown time. Storage, backups and the proxy continue billing. Keep off-hours stopping disabled during long ingestion or overnight acceptance runs. The production root exposes no off-hours switch.
