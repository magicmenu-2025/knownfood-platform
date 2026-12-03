# LibreKitchen Recipe Commons

A FastAPI service for versioned recipe graphs, public discovery, and contributed revisions. PostgreSQL 16 stores recipe graphs and rollups as JSONB. The application imports the OpenFood contracts from the vendored `openfood_schemas` package at commit `298f11fa7d2f649f49d7e424a0389291eefa87bd`. Its generated Python models and packaged JSON Schema resources match that commit. [Pinned OpenFood contracts](https://github.com/dusty-dequine/openfood-schemas/tree/298f11fa7d2f649f49d7e424a0389291eefa87bd)

## Run locally

```sh
make install
make up
curl -fsS http://127.0.0.1:8000/healthz
make check
```

Compose starts the API on port 8000, PostgreSQL 16 on port 55436, and Mosquitto 2 on port 1883. The API applies Alembic migrations at startup. For a host-based API, start the database and broker with `docker compose up -d postgres mosquitto`, run `make migrate`, then run `.venv/bin/uvicorn app.main:app`. Lambda uses `app.lambda_handler.handler` with the same application. The test suite creates and drops a database with a generated name using `TEST_DATABASE_URL` or `DATABASE_URL`. The test database role needs `CREATEDB`.

Provision a write key for API requests or seed the three recipes.

```sh
.venv/bin/python -m scripts.issue_api_key "Recipe maintainer"
make seed
```

Set `LIBREKITCHEN_SEED_API_KEY` to use an existing key for seed ownership. The script issues a maintainer key and prints it once if the variable is absent. For isolated development, run `.venv/bin/python -m scripts.seed_m2 --demo-concepts` to use fictional catalog records.

## KnownFood integration

Set `KNOWNFOOD_API_URL` and `KNOWNFOOD_CONCEPT_PATH` to a registry serving OpenFood `IngredientConcept` documents. The default path is `/v1/concepts/{concept_uri}`. The path also supports a `{slug}` placeholder. The sibling Milestone 1 KnownFood implementation has no concept lookup route. Against that service, its 404 responses produce Tier 0 drafts until a concept registry is available. An upstream transport error or invalid contract payload returns 503.

Offer search is public. Offer and traceability event creation and lot lookup use `X-API-Key` from `KNOWNFOOD_API_KEY`. Tests inject `MockKnownFoodClient` for concept resolution and exercise the four HTTP routes with a mock transport.

## API behavior

- `POST /v1/dags` takes `slug`, `title`, optional `description` and `license`, `semver` (default `1.0.0`), `base_servings`, and `graph` with `nodes` and `edges`. `POST /v1/dags/{id}/revisions` takes `semver`, `base_servings`, and `graph`. The DAG owner can append newer SemVer revisions.
- `GET /v1/dags` supports text search, minimum trust tier, allergen filters, limit, and offset. Use repeated `free_from_allergens` params or a comma-separated list. Every requested allergen must explicitly roll up to `FREE_FROM`. `GET /v1/dags/{slug_or_id}` can fetch a historical `semver`, scale to `servings`, and include nested `expanded_graph` objects with `expand_subrecipes=true`.
- Fork a recipe with `POST /v1/dags/{id}/forks` and a new slug. Edit the fork, then submit `source_revision_id`, `title`, and `rationale` to `POST /v1/dags/{id}/pull-requests`. The target owner merges through `POST /v1/pull-requests/{pr_id}/merge`. A three-way merge retains non-conflicting changes and records a node and edge diff. If the target advances after review opens, the target owner can close the stale PR through `POST /v1/pull-requests/{pr_id}/reject` so the contributor can open a fresh proposal. `GET /v1/dags/{id}/pull-requests` lists proposals and review outcomes.
- `POST /v1/revisions/{rev_id}/ratings` accepts a rating from 1 to 5 and optional notes. Each API key can update its own rating. Ratings are aggregated per revision.
- Writes require `X-API-Key`. Public reads have a monthly IP-based quota of 10,000 by default. The default monthly quotas for `FREE_COMMONS` and `COMMERCIAL_METERED` are 100,000 and 1,000,000. Admitted calls, including requests that later fail validation, consume quota and return `X-RateLimit-Remaining`.

## Graph and trust rules

The linter orders `PRECEDES` and `WINDOW` edges together, resolves pinned subrecipes by URI, version, and content hash to five levels, and checks process yield and mass balance. Set `carries_mass: false` on scheduling-only edges. A material stream with multiple outgoing material edges is divided evenly. Ingredient mass comes from grams, KnownFood density for milliliters, or an optional `mass_g_per_each` for countable items. Allergen rollups include offered alternatives and use the worst declared state. Base nutrition uses the default ingredient path and includes nutrients reported by all contributors. For scaled views, the nutrition snapshot and hash describe the published base revision. `required_certifications` records a sourcing requirement for a substitute or ingredient.

Scaling applies `(target_servings / base_servings) ** scaling_exponent` to quantities and output mass, with an exponent of 1 by default. Thermal targets, durations, and `exit_criteria` are preserved. Subrecipe scaling applies the referenced recipe's own exponents to its assigned servings.

- **Tier 0** is a draft with unresolved ingredient concepts.
- **Tier 1** requires zero lint errors and resolution of every concept.
- **Tier 2** records a trusted telemetry proof through `TrustService(session).promote_to_telemetry_proven(revision_id, run_graph_id, assertion_hash)`. Milestone 4 supplies the validated assertion.
- **Tier 3** requires an attestation from a registered Ed25519 signer on a Tier 1 or Tier 2 revision. Provision the signer through `scripts.issue_api_key` with `--signer-role` and `--public-key`.

Sign the UTF-8 bytes of `content_hash_sha256 + ":" + canonical_json(scope_jsonb)` and submit `scope_jsonb` and `signature_b64` to `POST /v1/revisions/{rev_id}/attest` using the registered API key. Canonical JSON sorts keys, uses compact separators, emits Unicode directly, and represents integral floats as integers. Use `app.services.trust_service.signature_payload` to generate the signing bytes. `GET /v1/revisions/{rev_id}/verify` recomputes the content hash, verifies active attestations against registered signer keys, and reports both recorded and effective tiers.

## Diet protocols, personas and the recipe compiler

Run `make migrate` and `make seed-diets` to install the five versioned protocols. For an end-to-end local demo, seed the Milestone 2 recipes and start the API with the fictional ingredient registry. Supply a stable, random `SCOPED_TOKEN_SECRET` of at least 32 bytes to every API worker. The following generates a key for the current shell.

```sh
export SCOPED_TOKEN_SECRET="$(openssl rand -hex 32)"
.venv/bin/python -m scripts.seed_m2 --demo-concepts
.venv/bin/uvicorn scripts.demo_m3:demo_app --factory
```

Both `GET /v1/diets` and `GET /v1/diets/{slug}` are public and metered. A diet record includes its versioned URI, full rules, and a validated `diet_v1` projection. The pinned contract requires nonempty daily and per-meal envelopes. The projection uses the existing nonnegative calorie domain when that interval has no expressible target. Named additive classes, per-meal plant counts and omega-3 targets live in the full rules. The seed publisher signs the exact LibreKitchen editions. FIMC, Feeding America and the research authors are cited sources. [FIMC MTM nutrition standards](https://fimcoalition.org/wp-content/uploads/2025/09/Food-is-Medicine-Coalition-Medically-Tailored-Meal-Nutrition-Standards.pdf) · [Feeding America MTG standards](https://www.feedingamerica.org/about-us/press-room/feeding-america-academy-nutrition-dietetics-release-MTGs)

`POST /v1/diets` accepts the extended protocol or a vendored diet/v1 document. Clinical creation and activation verify at least one Ed25519 attestation against the seed publisher key or an active registered signer. Use `urn:uuid:{signer-api-key-id}` for the signer URI and append `#ed25519` for the key ID. Sign `signing_bytes(diet_digest(normalized_protocol), attestation)` from `app.services.diet_service`. Normalization uses the extended `DietInput` JSON dump with defaults and without null fields. The digest covers every field except the detached attestations.

### Evaluate a meal

Each request below uses an `X-API-Key`. Create a persona with `POST /v1/personas` and this body.

```json
{
  "linked_diet_uris": [
    "lk:diet:fimc-diabetic-friendly@1.0.0",
    "lk:diet:fimc-heart-healthy@1.0.0"
  ],
  "safety_boundaries": {
    "allergies": [{"allergen": "tree_nuts", "cross_contact_zero": true}],
    "reheat_equipment": ["MICROWAVE"]
  }
}
```

1. Post `{}` to `/v1/personas/{id}/tokens/compile`. The default audience is the authenticated recipe compiler and the default TTL is 900 seconds. Set `audience` to a recipient API-key UUID to restrict use to that principal.
2. Post the returned `token`, `dag_revision` set to `lk:dag:herb-roasted-chicken-farro-bowl@1.0.0`, and optional `servings` to `/v1/compile/evaluate`. A revision UUID also works. The private database snapshot holds all rules and conflict provenance. The signed payload contains the scoped persona/v1 projection. Persona changes revoke outstanding tokens.
3. Inspect `nutrient_check_table` for per-serving amounts and `sourcing_requirements` for batch quantities including pinned subrecipes. In the demo, the pepita swap clears the severe tree-nut exclusion. The compiler returns review reasons for missing clinical evidence and for daily or weekly targets that need additional meal history.

Owners can retrieve or patch their persona, or post an R4 `NutritionOrder` to `/v1/personas/{id}/import-fhir`. The adapter imports mapped diet, nutrient, texture and preference codes and stores only the order reference. The 2 g/day sodium profile retains the daily ceiling alongside a 700 mg per-meal ceiling. IDDSI food and drink levels are separate dimensions. Particle-size changes refer to adult preparation. `POST /v1/diets/check-conflicts` accepts the same constraints as persona creation and returns both source URIs for incompatible protocol bounds. [FHIR R4 diabetic order](https://hl7.org/fhir/R4/nutritionorder-example-diabeticdiet.html) · [IDDSI framework](https://www.iddsi.org/standards/framework)

For a live registry, `KNOWNFOOD_PROFILE_PATH` can supply a supplemental ingredient profile using the same URI or slug placeholders as the concept path. A profile identifies its `concept_uri` and may report `additives` (codes and classes), `upf_score`, `cultural_laws`, `form`, `omega3_mg_per_100g` and `glycemic_load_per_100g`. Missing evidence for a requested rule triggers review. An absent allergen declaration counts as `UNKNOWN` and blocks an ingredient when `cross_contact_zero` is true.

## Cloud kitchen operations

Apply the migration and run `make seed-ops` with the API worker's `SCOPED_TOKEN_SECRET`. The seed installs the recipe and diet dependencies, South Denver Shared Cloud Kitchen #1 and a running three-order example in one transaction. Set `LIBREKITCHEN_SEED_API_KEY` to own it with an existing key. A first run without that variable prints the new kitchen key once. Use `.venv/bin/uvicorn scripts.seed_m4_ops:demo_app --factory` to exercise the sample against fictional KnownFood offers and receipts. The normal API uses the configured KnownFood service.

All operations routes are private and scoped to the kitchen owner's `X-API-Key`. The interactive OpenAPI documentation at `/docs` describes the request fields. After creating a twin with `POST /v1/twins`, submit a run to `POST /v1/runs/compile` using a body of this form.

```json
{
  "twin_id": "<twin UUID>",
  "orders": [{
    "order_id": "B",
    "dag_revision_id": "<revision UUID>",
    "token": "<unexpired scoped token>",
    "servings": 1,
    "lead_time_budget_minutes": 90
  }]
}
```

The run retains the adapted steps and order quantities. Equivalent upstream operations share a batch when their inputs, proportions, zone and process criteria agree. Each physical slot has a mass and a station assignment. The merger keeps hash-pinned subrecipes, material edges and timing windows. Certified zones admit only dishes compatible with their certified allergens. The run exposes one `ops_v1` projection per source order because the pinned RunGraph contract identifies a single recipe revision.

Inventory updates replace the twin's available lot balances. Successful compilation reserves compatible quantities under a database lock. Offer allocations are sourcing plans with separate sellers and carriers. KnownFood search is public. The resolver checks SI units, packs, geography, availability, lead time, allergen declarations and certifications. For constrained SKUs the offer must provide evidence for applicable extra rules through certifications such as `free-from-hfcs` and `nova-1`. Unfilled quantities remain visible in `unresolved_gaps` and prevent completion.

For a reservation, add `reservation_ref`, `party_size`, `due_at` and `pricing_model` inside the order's `reservation` object. A single order can also enter through `POST /v1/reservations/persona-handoff` with a top-level `twin_id`. `GET /v1/reservations/{id}/prep-card` gives the chef the adapted steps, swaps, texture checks, assigned zone, incoming SKU and lot QR data. `POST /v1/sourcing/consolidate-prep-window` accepts `twin_ids` and an optional local `service_date`. Before 13:30 it previews eligible stops. From 13:30 through 14:00 it finalizes the route for that corridor, carrier and dispatch time. The sample courier tariff uses the highest quoted stop delivery fee as the trip fee and divides cents across distinct kitchen stops. Reservation pricing is separate from that allocation.

### Telemetry, receiving and clinical export

The edge bridge consumes decoded device observations on the Compose Mosquitto broker. Start it with the kitchen's `EDGE_API_KEY` and a persistent SQLite path.

```sh
.venv/bin/python -m services.edge_bridge.bridge --spool /tmp/librekitchen-edge.sqlite
.venv/bin/python -m services.edge_bridge.simulator TWIN_UUID RUN_UUID NODE_ID STATION_ID
```

The simulator publishes a chamber stream and an independent wireless food-probe stream. For OPC UA 30200 the adapter accepts measured internal/external core and chamber variables. For NAFEM NDP it accepts gateway-decoded cabinet readings with Celsius or Fahrenheit units. For Matter 1.3 it converts the Temperature Measurement cluster's measured hundredths of a degree Celsius. The bridge uses a persistent MQTT session, QoS 1 and a SQLite WAL queue. It retries transport and server failures in FIFO order and retains permanently rejected samples with their HTTP status. The default broker is for loopback development. Device gateways and the API-key-bearing bridge form the telemetry trust boundary. [OPC UA combi-steamer variables](https://reference.opcfoundation.org/specs/OPC-30200/8.2) · [NAFEM NDP](https://www.nafem.org/wp-content/uploads/2021/05/NDP-Standard-v3-2013-2.pdf) · [Matter 1.3 device library](https://csa-iot.org/wp-content/uploads/2024/05/matter-1-3-device-library-specification.pdf)

`POST /v1/telemetry/ingest` checks the twin, run, node, station, timestamps and event identity. The authenticated WebSocket at `/v1/telemetry/stream/{twin_id}` streams committed observations across API workers. PostgreSQL partitions the samples by UTC month. Migration 0003 provisions four months, and `SELECT ensure_telemetry_month(DATE '2027-06-01')` can pre-create more. Ingestion also calls the helper.

A cook proof needs measurements from one food-core sensor at or above the node threshold for the full hold, with at most five seconds between samples. The default hold for a minimum internal temperature is 15 seconds. Reheat evidence must follow the upstream cook. Buffered readings from a reheat station are reconsidered when the upstream proof arrives. Chilled receiving uses a 5 °C ceiling and honors tighter SKU limits. Post the receipt to `/v1/runs/{id}/receive` with the planned allocation, measured temperature, quantity, stable event UUID, observation time, lot code, lot source and previous source. It writes the KnownFood receiving event using `KNOWNFOOD_API_KEY`. Replaying the same receipt preserves its original proof. `GET /v1/runs/{id}/compliance` returns the evidence used to compute each SHA-256 digest. Thermal telemetry alone cannot close a run with unresolved sourcing or unsupported critical exit criteria.

`GET /v1/runs/{id}/fhir-intake?order_id=B` returns an R4 Observation for the completed order, including its total prepared nutrients and applicable proof hashes. Consumption by a patient requires independent evidence. HL7 introduced the native NutritionIntake resource in R5. [R4 Observation](https://hl7.org/fhir/R4/observation.html) · [R5 NutritionIntake](https://hl7.org/fhir/R5/nutritionintake.html)

Run `MQTT_TEST_PORT=1883 make check` with Compose Mosquitto listening to include the live MQTT-to-HTTP-to-WebSocket test. GitHub Actions runs it alongside the PostgreSQL 16 migration and end-to-end tests.
