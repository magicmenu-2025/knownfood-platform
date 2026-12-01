# KnownFood.org

Milestone 1 defines the PostgreSQL product graph and the Python contracts for a public Product Data Sheet and a metered API. The API, ingestion pipelines, public site and AWS infrastructure have reserved directories for later milestones.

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
ruff check .
mypy packages/core
pytest
```

PostgreSQL listens on loopback port 5432 and LocalStack on 4566. The default connection in `packages/core/db.py` matches the Compose development credentials. If changing the database port or credentials, update `DATABASE_URL` too. On installations that provide the standalone Compose binary, `docker-compose` accepts the same arguments. Use `docker compose down` to stop the services and retain the volume.

Integration tests create uniquely named databases on the local test server, run real PostgreSQL migrations, then remove those test databases. The test login needs permission to create databases and install `pg_trgm` and `vector`. For a separate test server set `TEST_DATABASE_ADMIN_URL` to its SQLAlchemy psycopg URL. Tests ignore the application’s `DATABASE_URL` when selecting the server. A downgrade to base removes the two application schemas and retains database-wide extensions.

## Contracts for Prompt 2

| Area | Entry point | Contract |
| --- | --- | --- |
| Persistence | `packages/core/models/` | UUID product identities, scoped string identifiers, versioned formulations, ordered ingredient DAGs, immutable evidence, modeled prices, recall links and review decisions |
| Licensing | `packages/core/alembic/versions/0001_knownfood_foundation.py` | Canonical tables reject ODbL licenses. Open Food Facts has its own schema, license constraint and no canonical links. |
| Public data | `packages/core/schemas/` | PDS, formulation, packaging, storage, nutrition, ingredient, allergen, estimate, batch resolve and review DTOs |
| MagicMenu | `FormulationSchema.ingredient_ids()` | Ordered UUID strings for ingredient references and matching nutrient names and units on each declared basis |
| Local database access | `packages/core/db.py` | One async engine per process, a session per transaction, commit on success and rollback on failure |
| Future API metering | `canonical_core.api_keys`, `canonical_core.api_usage_events` | Hashed keys, prefixes, FREE/DEV/ENTERPRISE limits and request-level usage records |

Milestone 2 should build against the licensing, allergen and MagicMenu interoperability rules in [AGENTS.md](AGENTS.md).
