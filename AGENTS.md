# KnownFood operating contract

KnownFood owns a universal US retail and broadline foodservice product graph, public Product Data Sheets (PDS), and a metered HTTPS API. Senior-living clinical fields and non-food broadline items are first-class. The repository includes the core contracts, data ingestion and metered API through Milestone 4. Implement service behavior in its assigned milestone.

## Stack and ownership

- Use AWS `us-east-1` in a KnownFood account separate from MagicMenu. Define staging and prod through Terraform. MagicMenu consumes KnownFood strictly over HTTPS. Keep accounts, credentials, databases, ORM models, and deployments independent.
- Target Python 3.11, FastAPI, Pydantic v2 and Mangum on Lambda behind API Gateway. Run bulk ingestion jobs exceeding 15 minutes on ECS Fargate Spot. Raw evidence uses S3 and queued jobs use SQS.
- Use Amazon RDS PostgreSQL 16, SQLAlchemy 2.0, psycopg 3 and Alembic. Keep the application-level DAG in PostgreSQL. Use JSONB, pg_trgm, generated tsvector and pgvector. Neo4j and Neptune are outside the architecture.
- The web application uses TypeScript, React and Next.js App Router with ISR.

## Storage and product identity

- `canonical_core` owns brands, products, identifiers, formulations, ingredient nodes and edges, evidence, allergen assessments, modeled prices, recalls and their product links, review decisions, hashed API keys, and metering events. `odbl_isolated` owns Open Food Facts fallback records.
- Product UUIDs are stable. Slugs are unique. Identifier lookup uses the unique tuple (type, value, namespace). Preserve leading zeros. Types are `GTIN_14`, `GTIN_12_UPC`, `MFR_ITEM_NUM`, `USDA_FDC_ID`, and `USDA_CN_NUM`. Scope manufacturer item numbers to the manufacturer.
- Every product declares one item domain from `food`, `beverage`, `supplement`, `non_food_disposable`, `non_food_chemical`, and `non_food_equipment`. Retail and foodservice flags are independent.
- Formulations are immutable payload versions with a content hash and an effective interval. To replace one, lock the product, retire the current row, and insert the next version and its dependent facts in one transaction. The database admits one current version per product and one row per version number.
- Ingredient nodes have stable IDs. Composition edges belong to one formulation. A null parent represents its root, at depth zero. Insert parents before children. Preserve label order through zero-based sibling positions. Percent estimates span 0–100. Shared sub-ingredients can have multiple incoming edges. PostgreSQL serializes competing edge writes and rejects cycles. Retry serialization failures at the transaction boundary.

## Allergen evidence

- Assess milk, eggs, fish, crustacean_shellfish, tree_nuts, peanuts, wheat, soybeans and sesame, plus gluten, sulfites, mustard, celery, lupin and molluscs. Missing assessments remain unknown.
- The state vocabulary is `CONTAINS`, `MAY_CONTAIN_SHARED_EQUIPMENT`, `MAY_CONTAIN_SHARED_FACILITY`, `NOT_INTENTIONALLY_INCLUDED`, `VERIFIED_FREE_FROM`, and `UNKNOWN`.
- For C/NII/NK feeds, C means CONTAINS, NII means NOT_INTENTIONALLY_INCLUDED, and NK, blank, missing or unrecognized values mean UNKNOWN. NII, NK and missing data must never become VERIFIED_FREE_FROM. Preserve the original code. Other vocabularies require an explicit, evidence-backed interpretation. Shared facility and shared equipment are distinct states.
- Each stored assessment requires one immutable canonical evidence row, a confidence score and verification tier. VERIFIED_FREE_FROM requires affirmative verified evidence. A missing entry, absent ingredient, empty allergen list or high confidence supplies no free-from claim.

## Data rights

- Classify every ingested source and every evidence artifact at intake as exactly one of `PUBLIC_DOMAIN_US_GOV`, `PUBLIC_FACTUAL_CLEAN`, `BRAND_CONTRIBUTED_COMMERCIAL`, and `ODBL_SHARE_ALIKE_ISOLATED`. Hold unclassified sources outside ingestion. Keep source system, URL, raw S3 key, license, retrieval time, excerpt and checksum on canonical evidence. Evidence is append-only.
- ODbL material, including Open Food Facts records and associated payloads, stays exclusively in `odbl_isolated`. No merges, foreign keys, copied evidence, derived canonical fields, union views, or canonical search indexes may cross this boundary. Database checks reject ODbL formulations and evidence in `canonical_core` and enforce the ODbL tier on `off_products`.
- Give routine commercial API credentials access only to `canonical_core`. Any future ODbL response requires explicit caller opt-in and ODbL attribution headers identifying the source and license. Apply that rule on cache hits as well. Keep the separately attributed result distinguishable from the canonical PDS.
- Never ingest or expose private distributor catalogs, proprietary US Foods/Sysco dumps, or customer invoice prices, including through raw evidence, JSON fields, or price drivers. Accept universal identifiers and permitted public or brand-contributed facts. Prices are estimates with channel (retail or foodservice_broadline), UOM, region, range, normalized price, confidence, methodology, drivers and as-of date.

## JSONB and HTTPS contracts

- `packaging_hierarchy_jsonb` represents case → inner_pack → consumer_unit → serving. Preserve `pack_string_raw`, including forms such as `12/1 QT`, `4/5 LB`, `6/#10 CN`, `36/1.55 OZ`, and `40 LB`. Carry pricing_uom (CS, EA or LB), sales_uom, each_uom, is_catch_weight, gross_weight_lb, net_weight_lb, servings_per_inner_unit and servings_per_case. Normalize serving units to the agreed wire tokens g, ml and ea, including upstream G → g.
- `storage_profile_jsonb` carries zone (ambient, refrigerated or frozen), temp_min_f, temp_max_f, handling_flags, raw_label and confidence. Flags may include dairy, raw, hi_humidity, ice_cream and uht.
- `nutrition_jsonb` has per_serving, per_100g and anomaly_flags. Each basis carries calories, protein, total/saturated/trans fat, cholesterol, sodium, total carbohydrate, dietary fiber, total/added sugars, potassium, phosphorus, calcium, iron and vitamin D. Field suffixes encode units. Keep unknown values null, preserve measured zeros, and require a documented mass basis before converting volume or pieces to per-100-g values.
- Use the DTOs in `packages/core/schemas` to validate payloads before persistence and at HTTP boundaries. Batch resolution preserves order and repetitions. A null result product ID means unresolved. An absent formulation or nutrient is valid when evidence is incomplete.
- MagicMenu's State.contains references string ingredient IDs. Use FormulationSchema.ingredient_ids() for ordered roots or pass a parent ID for its children. Shared nutrient keys are calories, protein_g, carbs_g, fat_g, fiber_g and sodium_mg. Map per_serving to State.nutrition_per_serving and per_100g to Ingredient.nutrition_per_100g only on the corresponding basis. Keep the complete assessments and missing nutrient information available to clinical decisions. Cooking techniques, breakpoints, branching, initial/final states and recipe workflow versions belong to MagicMenu. [Reviewed consumer schema](https://github.com/magicmenu-2025/magic-menu/blob/96f22a6b9cfd8c9a600fdf7d30a52e106d816e0e/backend/app/schemas/workflow.py#L26-L128)

## Layout and verification

- `packages/core/models` defines persistence, `packages/core/schemas` defines Pydantic contracts, `packages/core/db.py` manages async sessions, and `packages/core/alembic` owns schema changes. Keep published migration revisions self-contained. Use a fresh revision for later changes.
- `services/api` and `services/pipelines` own the API and ingestion. `apps/web` and `infra/terraform` are reserved for the public PDS site and AWS environments. Local Compose supplies PostgreSQL 16 and LocalStack S3/SQS.
- Run `ruff check .`, `mypy packages/core` and `pytest` on Python 3.11. Run migration round trips and database checks on PostgreSQL 16 with both extensions installed. Use synthetic or permitted public test inputs. Keep keys hashed and credentials out of source control.

## Milestones 2–4 operations

- The connectors under `services/pipelines/connectors` archive source bytes by checksum before publishing. The Silver and Gold steps under `services/pipelines/enrichment` tie formulation snapshots to source evidence and use a source content hash to preserve review decisions across unchanged replay.
- `services/api/main.py` owns the FastAPI and Mangum entry points. Public search defaults to verified allergy exclusions. An authenticated RD review of affirmative evidence creates a successor formulation and an append-only audit decision. Treat legacy generic verification as insufficient for strict exclusions.
- Run `python -m services.pipelines.seed_local` to replay synthetic fixtures. Run `mypy packages/core services/api services/pipelines` to verify application code alongside the core contracts.
