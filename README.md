# Knowing Food

The production gateway serves food, recipe and kitchen operations under `https://api.knowing.food/v1`. Explore [the API contract](https://api.knowing.food/docs), [the physics workbench](https://knowing.food/physics) and [the Stack 2 monograph](https://knowing.food/specs/monograph). MCP clients connect to `https://api.knowing.food/mcp`. Verified synthesis responses include a schema-validated `dag_v1_1` export with propagated state and a verification trace.

Knowing Food is wholly owned by MagicMenu, Inc. It is a commercial business. The [public site](https://knowingfood.org) offers a food data API for software teams. The active application in [apps/web](apps/web/README.md) connects product data sheets and search with LibreKitchen’s recipe catalog and authorized kitchen workspaces.

The full LibreKitchen source is preserved unchanged under [`platforms/librekitchen`](platforms/librekitchen/). Its backend, credentials, migrations and deployment remain separate. See the [foundation architecture and rollout notes](docs/KNOWINGFOOD_FOUNDATION.md) and the [source import and rights record](docs/LIBREKITCHEN_IMPORT.md). Verify all 220 imported files with `python tools/check_librekitchen_import.py`.

The original KnownFood documentation follows and remains the reference for its API, ingestion and database. Updated frontend paths and commands are in the [web application README](apps/web/README.md).

---

# KnownFood.org

KnownFood provides deterministic foodservice parsing, public-source ingestion and a metered product API backed by PostgreSQL. The Next.js product index, data sheets, developer portal and isolated AWS environments are documented in [HANDOFF.md](HANDOFF.md).

## Local development

Use Python 3.11 and Docker Compose. These commands start a project-specific PostgreSQL 16 database and LocalStack S3/SQS, install the core package, and verify the foundation.

```sh
cp .env.example .env
docker compose up -d --wait
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
set -a
. ./.env
set +a
alembic upgrade head
python -m services.pipelines.seed_local
ruff check .
mypy packages/core
pytest
```

PostgreSQL listens on loopback port 5432 and LocalStack on 4566. The default connection in `packages/core/db.py` matches the Compose development credentials. If changing the database port or credentials, update `DATABASE_URL` too. On installations that provide the standalone Compose binary, `docker-compose` accepts the same arguments. Use `docker compose down` to stop the services and retain the volume.

Integration tests create uniquely named databases on the local test server, run real PostgreSQL migrations, then remove those test databases. The test login needs permission to create databases and install `pg_trgm` and `vector`. For a separate test server set `TEST_DATABASE_ADMIN_URL` to its SQLAlchemy psycopg URL. Tests ignore the application’s `DATABASE_URL` when selecting the server. A downgrade to base removes the two application schemas and retains database-wide extensions.

## Core contracts

| Area | Entry point | Contract |
| --- | --- | --- |
| Persistence | `packages/core/models/` | UUID product identities, scoped string identifiers, versioned formulations, ordered ingredient DAGs, immutable evidence, modeled prices, recall links and review decisions |
| Licensing | `packages/core/alembic/versions/0001_knownfood_foundation.py` | Canonical tables reject ODbL licenses. Open Food Facts has its own schema, license constraint and no canonical links. |
| Public data | `packages/core/schemas/` | PDS, formulation, packaging, storage, nutrition, ingredient, allergen, estimate, batch resolve and review DTOs |
| MagicMenu | `FormulationSchema.ingredient_ids()` | Ordered UUID strings for ingredient references and matching nutrient names and units on each declared basis |
| Local database access | `packages/core/db.py` | One async engine per process, a session per transaction, commit on success and rollback on failure |
| Future API metering | `canonical_core.api_keys`, `canonical_core.api_usage_events` | Hashed keys, prefixes, FREE/DEV/ENTERPRISE limits and request-level usage records |

The licensing, allergen and MagicMenu interoperability rules live in [AGENTS.md](AGENTS.md).

## Run the API locally

After migrating and seeding, run:

```sh
python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` for the OpenAPI interface. The Lambda entry point is `services.api.main.handler`.

| Route | Behavior and access |
| --- | --- |
| `GET /health` | Database readiness |
| `GET /v1/search` | Public ranked search with channel, domain, category and allergen filters. Repeat `exclude_allergens` to require every listed allergen to pass. `allow_nii=true` opts into “not intentionally included” and is reflected in the response. |
| `GET /v1/products/{id_or_slug}` | Public canonical Product Data Sheet |
| `GET /v1/products/{id}/graph` | Public ingredient graph with USDA links when present and allergen evidence references |
| `GET /v1/products/{id}/versions` | Public formulation history |
| `POST /v1/resolve/batch` | API key required. Send `{"items":[{"gtin":"012345678905"}]}` or manufacturer/brand/description/pack fields. Returns up to three matches per fuzzy line and accepts at most 100 lines. Legacy `identifiers` requests also work. |
| `GET /v1/recalls` | Active undeclared-allergen recalls. Filter by allergen or canonical product UUID. Links are created from reported UPCs. |
| `POST /v1/reviews` | RD reviewer key required. Applies a review to the expected current formulation UUID and creates a successor plus an audit record. |
| `GET /v1/products/{id}/reviews` | RD reviewer key required. Returns review decisions with prior and resulting version references. |
| `POST /v1/keys` | Issues a Free API key. The plaintext is returned once. |
| `GET /v1/keys/usage` | API key required. Reports usage for the UTC calendar month. |

Free allows 5,000 calls per month and 60 calls per sliding minute. Dev allows 50,000 and 300. Enterprise uses its configured limits. Send keys with `X-API-Key`. Admitted authenticated calls reserve a usage event before route execution, including calls that return an error. Issuance and usage inspection are unmetered. The metering log provides a Stripe event identifier and payload for a future billing integration.

Provision reviewer credentials through the trusted API key administration path with a reviewer identity in `rd_reviewer_id` and the `rd:review` scope. A current reviewer can request a narrower scoped key for the same identity at `POST /v1/keys` using their bearer credential. For an affirmative free-from decision, the trusted evidence intake must first register an immutable artifact whose excerpt includes `product_id`, `attested_allergen`, `attested_state` and the affirmative `statement`. The review request supplies that evidence ID, `affirmative_evidence: true`, notes and the current formulation ID. Nutrition reviews supply `clear_nutrition_flags` and a supporting evidence ID.

## Ingestion and configuration

- `DATABASE_URL` selects the canonical PostgreSQL connection. In managed environments use a canonical-only application role. `TEST_DATABASE_ADMIN_URL` selects the separate integration-test server if set.
- Set `S3_BUCKET_BRONZE` to an existing bucket for raw source archives. When unset, `BRONZE_DIR` defaults to `.bronze`. `AWS_REGION` defaults to `us-east-1`, and `AWS_ENDPOINT_URL` supports LocalStack for development.
- `FDC_API_KEY` authorizes live FoodData Central requests for selected IDs. The connector also reads FDC bulk JSON and ZIP files.
- The CN connector reads official CN Label Verification and Food Buying Guide yield workbooks by HTTPS URL or file. It also accepts normalized institutional JSON fixture exports. A purchase-unit yield is recorded separately from the case yield. [USDA CN reports](https://www.fns.usda.gov/cn/labeling/authorized-labels-manufacturers) · [USDA Food Buying Guide exports](https://foodbuyingguide.fns.usda.gov/Appendix/DownLoadFBG)
- The openFDA connector reads enforcement pages or JSON files. Pricing connectors accept baseline tables from JSON and refresh a selected BLS average-price series or AMS report. Set `AMS_API_KEY` for protected AMS reports and select the matching report field and units. Seed prices are synthetic model inputs and are tagged in the price drivers.
- `CORS_ORIGINS` is a comma-separated list and defaults to `http://localhost:3000`. `ODBL_FALLBACK_DATABASE_URL` enables a separate read-only connection for explicit public or Free search fallback. Fallback stays off by default. Clients opt in with `include_odbl_fallback=true`. Attributed results arrive in a dedicated response field. The canonical PDS and batch resolver query only canonical tables.
