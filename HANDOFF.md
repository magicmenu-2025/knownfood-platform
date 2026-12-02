# KnownFood.org · Milestone 5 handoff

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
| Terraform `config` | Copy `infra/terraform/config.tfvars.example` into the selected environment as `terraform.tfvars`. Set both account IDs, domain, zone, certificate, three ECR image digests, worker repo ARN and two database secret ARNs. Optional settings are `feed_secret_arn`, `instance_class` and `schedules_enabled`. Terraform also accepts the object through `TF_VAR_config`. |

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

The Python integration suite needs the local database. Terraform validation downloads the providers and checks configuration without AWS credentials. To run the web module’s production and staging plan tests with a mocked AWS provider, use Terraform 1.7 or newer:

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
docker buildx build --platform linux/amd64 --provenance=false --push -t "$WEB_TAG" apps/web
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

Send a message such as `{"job":"cn"}` to the environment’s ingestion queue for an initial run. EventBridge Pipes starts a Standard Step Functions execution. The workflow waits for a Spot task and retries failed tasks. The SQS DLQ covers dispatch failures, and a separate CloudWatch alarm tracks failed state-machine executions. After validating configured feeds, enable the daily recall, weekly pricing and monthly FDC schedules with a reviewed plan. API Lambda errors also have an alarm. Attach operational notification actions for the chosen on-call destination.

9. **Run staging acceptance.** Open the public site, check a known product and an unresolved query, inspect a strict allergen exclusion, issue a Free key, exercise batch resolution, and inspect usage. Test an authorized RD credential with product-specific affirmative evidence. Confirm CloudFront response headers and that a key response is never shared between clients. Provision prod through its separate environment configuration, backend and credentials.

### Production www redirect and cutover

Production CloudFront accepts both `knownfood.org` and `www.knownfood.org`. A versioned Lambda@Edge viewer-request handler returns HTTP 308 from the www hostname to the HTTPS apex for both application routes and static assets. It copies the request path and raw query string, including parameter order, repeated keys and percent encoding. The 308 preserves the method and body when a client follows the redirect. Apex traffic passes through the handler to its usual origin. Allow for that invocation cost on production requests.

1. While GoDaddy is authoritative, publish the ACM validation CNAMEs there and in the new public Route 53 zone. Wait for the production certificate to be issued. Copy the domain’s mail and verification records into Route 53. Keep its generated NS and SOA records.
2. The prod stack creates the CloudFront aliases, a published edge function in us-east-1, and a Route 53 `www` CNAME pointing to the apex. If the same CNAME is already in the **target Route 53 zone**, import it from `infra/terraform/envs/prod` before planning. Replace `ZONEID` with the hosted zone ID. A CNAME only at GoDaddy requires no import.

   ```sh
   terraform import 'module.platform.module.web.aws_route53_record.www[0]' ZONEID_www.knownfood.org_CNAME
   ```

3. Apply the reviewed prod plan with an identity permitted to publish Lambda versions, associate Lambda@Edge with CloudFront and create the replication service-linked roles on first use. Wait for the distribution to reach `Deployed`. Set `PROD_CLOUDFRONT_HOST` to its assigned hostname. Test the production certificate and redirect before delegation by connecting directly to CloudFront with the www hostname.

   ```sh
   curl --path-as-is -sS -D - -o /dev/null \
     --connect-to "www.knownfood.org:443:${PROD_CLOUDFRONT_HOST}:443" \
     'https://www.knownfood.org/search?q=cream%20cheese&tag=a&flag&tag=b'
   ```

   Expect HTTP 308 and `Location: https://knownfood.org/search?q=cream%20cheese&tag=a&flag&tag=b`. Check the apex search page and a real product page separately for HTTP 200 with production data. For that preview the production web server needs public DNS for `api.knownfood.org`; point a temporary GoDaddy `api` CNAME to the API Gateway regional custom-domain target while GoDaddy is authoritative.
4. After acceptance, switch the GoDaddy nameserver setting to the four servers assigned to the Route 53 public zone. Coordinate any existing DNSSEC DS record with the delegation change. Repeat the same www check without `--connect-to` through public DNS, then follow the redirect to confirm the destination loads.

### Cost assumptions

The monthly target is approximately $155 for one lightly used MVP environment. The largest baseline costs are RDS compute and storage, RDS Proxy and two Secrets Manager endpoint interfaces. Staging uses single-AZ `db.t4g.medium`, 20 GiB of gp3 storage, no NAT Gateway, on-demand Lambda, and scheduled Spot compute. The worker attaches a public IP solely for outbound feed and registry access with zero inbound security-group rules. API and database traffic stays private. Production enables Multi-AZ, longer backup retention and deletion protection. A second running environment, Multi-AZ, bulk ingestion, traffic and log storage can exceed the target. Price the selected configurations and confirm credit eligibility before deployment. [AWS Pricing Calculator](https://calculator.aws/)

## MagicMenu integration

Keep the API key in MagicMenu’s server-side secret store. Send `X-API-Key` over HTTPS to KnownFood. `POST /v1/resolve/batch` accepts up to 100 ordered line items with GTIN, manufacturer number and brand, or a description and pack size. Results preserve order and carry match method, confidence, canonical product ID, current PDS, six-state allergen assessments, graph summary and modeled price bands. An empty match list is unresolved. Preserve missing nutrients and unknown allergen states through clinical decisions.

`POST /v1/reviews` requires an RD-authorized key and the expected current formulation, product and evidence IDs. Reviewer identity comes from the authenticated credential. A stale version returns HTTP 409. A successful review creates a successor and an audit trail. Free keys have 5,000 monthly calls and 60 RPM, Dev keys have 50,000 and 300 RPM, and Enterprise limits are configurable. Use the `Retry-After` response on HTTP 429. The developer portal lists the requested $49/month Dev tier. Paid provisioning and billing collection remain operator integrations.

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
