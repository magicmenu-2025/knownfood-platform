# Knowing Food web application

Knowing Food is wholly owned by MagicMenu, Inc. It is a commercial business. The public site at `https://knowingfood.org` offers a food data API alongside product data sheets, recipes and kitchen workspaces. Production supplies its website and food API origins at runtime.

Repository access is restored, and this application is integrated into `magicmenu-2025/knownfood-platform` for the foundation pull request. The complete original LibreKitchen snapshot remains unchanged at [`../../platforms/librekitchen`](../../platforms/librekitchen/). That snapshot is a separate source archive, not this application's build directory.

## Develop and verify

Use Node.js 22 or later and the committed npm lockfile. From `apps/web`:

```sh
npm ci
SITE_URL=http://localhost:3000 KNOWNFOOD_API_URL=https://api.knownfood.org npm run dev
```

For a local KnownFood backend, use `KNOWNFOOD_API_URL=http://127.0.0.1:8000`. The backend's setup and migrations are documented in the [root README](../../README.md). The web app does not connect directly to either service's database.

For an isolated LibreKitchen demonstration, add `NEXT_PUBLIC_MOCK_MODE=true` to the web process. This selects recipe and kitchen fixtures only; KnownFood product pages still use `KNOWNFOOD_API_URL`.

```sh
npm run typecheck
npm run lint
npm run test:unit
npm run build
npx playwright install chromium
npm run test:e2e
```

The browser suite launches the production standalone build at `http://127.0.0.1:3415` with the LibreKitchen demonstration enabled. Set `PLAYWRIGHT_CHROMIUM_EXECUTABLE` to use an existing compatible Chromium binary. Run the build before the browser suite. Unit tests cover the retained recipe/domain and authenticated transport behavior; live service and edge-deployment checks remain distinct from fixture tests.

The Playwright configuration starts `scripts/knownfood-test-api.mjs` at `http://127.0.0.1:4020` and supplies the web test server with `KNOWNFOOD_API_URL=http://127.0.0.1:4020` and `SITE_URL=http://127.0.0.1:3415`. No separate fixture startup is needed for `npm run test:e2e`. The fixture binds only to loopback, uses synthetic products and a clearly fake key, and makes no upstream requests. Every KnownFood browser case checks the fixture marker through the actual web relay before proceeding; the key and batch tests cannot silently run against the public API. Homepage desktop and 360-pixel screenshots are attached as test artifacts.

## Routes

The source uses `src/app/(foundation)` and `src/app/(commons)` route groups to keep the two presentation systems scoped. Parentheses are source organization only and do not appear in public URLs.

| Public route | Purpose |
| --- | --- |
| `/` | Foundation home and the three connected knowledge areas. |
| `/food` | Food knowledge and product discovery entry point. |
| `/search` | Existing KnownFood search, including `q`, `channel=retail\|foodservice`, exclusions and paging. `view=recalls` selects recall results. |
| `/product/[slug]` | Existing product data sheet, nutrition, ingredients, source evidence and formulation history. |
| `/recipes` | LibreKitchen recipe catalog, previously mounted at the LibreKitchen site's root. |
| `/dags/[slug]` | Recipe graph and recipe workspace. |
| `/dags/[slug]/compare` | Recipe comparison. |
| `/dags/[slug]/pull-requests` | Recipe contribution and review workspace. |
| `/diets`, `/diets/[slug]` | Published diet protocols and their details. |
| `/kitchens` | Kitchen knowledge overview and links to the workspaces. |
| `/ops/twins/[twinId]` | Authorized kitchen operations; an existing run can be selected with `run_id`. |
| `/reserve/[twinId]` | Scoped guest handoff for a configured kitchen partner. |
| `/reserve/[twinId]/prep-card/[id]` | Authorized reservation prep card. |
| `/about`, `/transparency` | Purpose, source rights, evidence scope and organizational status. |
| `/developers` | Current API documentation, a public read-only explorer, and the retained KnownFood Community key issuance and authenticated batch console. |
| `/contribute` | Local JSON contribution-brief download; does not submit or upload information. |
| `/robots.txt`, `/sitemap.xml`, `/sitemaps/[name]` | Existing crawl controls and sitemap infrastructure with the configured site origin. |

The existing KnownFood relay remains at `/api/catalog/[...parts]`; its allowlist includes the established public reads and key/batch API operations. The LibreKitchen relay is `/api/platform/v1/[...path]`. Demo verification is `/api/demo/v1/revisions/[id]/verify`; the telemetry relay is `/api/telemetry/[twinId]`; `/api/health` is the web health endpoint. Backend permissions still apply to every private operation. Opening the website does not create keys or submit changes.

## Preserved KnownFood behavior

Product pages retain server-rendered data sheets, Product JSON-LD, stable `/product/[slug]` URLs and one-hour incremental static regeneration (`revalidate = 3600`). Their product and formulation-history requests retain the same one-hour revalidation interval. The existing Lambda image keeps each warm instance's incremental cache under `/tmp`; a source-level ISR setting is not a claim about a particular production cache hit. Search and authenticated relay requests remain separate from the product-page cache.

The `/developers` page retains the original Community key issuance controls and food API console, including public search, product lookup and authenticated `POST /v1/resolve/batch`. A user explicitly generates a key, can copy or hide it, and supplies that key for batch requests. The backend accepts up to 100 lines, preserves order and repeated inputs, and returns up to three matches for each fuzzy line. Leading-zero identifiers remain strings. The established legacy `identifiers` API payload also remains supported by the backend.

| Plan | Price | Allowance | Terms | Access |
| --- | --- | --- | --- | --- |
| Developer Sandbox | $0 | 5,000 calls per month · 60 per minute | For evaluation and non-commercial use. Cache responses for up to 24 hours. | Self-serve |
| Prepaid credit packs | $49 for 10,000 credits · $199 for 50,000 credits | Valid for 12 months · no monthly commitment | Commercial agreement | Contact |
| Starter | $49 / month | 10,000 credits per month | Commercial agreement | Contact |
| Growth | $199 / month | 75,000 credits per month | Commercial agreement | Contact |
| Scale | $499 / month | 350,000 credits per month | Commercial agreement · SLA | Contact |
| Enterprise | Custom | 1.5 million credits per month and up | Custom SKU crosswalk onboarding · dedicated SLA | Contact |

Paid plans are set up by our team. Self-serve checkout is unavailable. Product price bands also retain their established meaning as modeled estimates with methodology and confidence, rather than live supplier quotations.

## Runtime configuration

| Variable | Scope and behavior |
| --- | --- |
| `SITE_URL` | Established server runtime canonical website origin and the trusted origin for LibreKitchen browser mutations. Set it explicitly in production. Metadata falls back through `NEXT_PUBLIC_SITE_URL` to `https://knownfood.org`, but that fallback does not authorize production mutations. Use an absolute HTTP(S) origin, with HTTPS in production. |
| `KNOWNFOOD_API_URL` | Established server runtime origin for KnownFood product, search, recall and sitemap requests. The product client defaults to `http://127.0.0.1:8000` when unset; production uses `https://api.knownfood.org`. Supply an origin without `/v1`. |
| `NEXT_PUBLIC_SITE_URL` | Secondary metadata-origin fallback; `SITE_URL` takes precedence. It does not replace the trusted `SITE_URL` required by production mutation checks. |
| `LIBREKITCHEN_API_URL` | Preferred server runtime LibreKitchen API origin, optionally ending in `/v1`. Falls back to `NEXT_PUBLIC_LIBREKITCHEN_API_URL`, then `https://api.librekitchen.org`. |
| `NEXT_PUBLIC_LIBREKITCHEN_API_URL` | Compatibility fallback used only when `LIBREKITCHEN_API_URL` is unset. Contains no credential. |
| `LIBREKITCHEN_WS_URL` | Preferred server runtime WebSocket origin. Falls back to `NEXT_PUBLIC_LIBREKITCHEN_WS_URL`, then the resolved LibreKitchen API origin with `ws` or `wss`. Use the actual deployed socket hostname when a distinct gateway is exposed. |
| `NEXT_PUBLIC_LIBREKITCHEN_WS_URL` | Compatibility fallback used only when `LIBREKITCHEN_WS_URL` is unset. |
| `LIBREKITCHEN_WS_TRANSPORT` | Set `apigateway` for the API Gateway socket query format; otherwise the native `/v1/telemetry/stream/[twinId]` path is used. |
| `KNOWNFOOD_OFFERS_API_URL` | Optional server-only base URL of a verified supplier-offer service, optionally ending in `/v1`. Without it, live offer preview returns a structured unavailable response. It does not fall back to the product API or a public build variable, and workspace API keys are never forwarded to it. |
| `NEXT_PUBLIC_MOCK_MODE` | `true` selects LibreKitchen fixtures; `false` selects live mode. If unset, catalog transport failure, malformed catalog, 404 or server failure can select the labeled demonstration. This setting does not provide food-index fixtures. |
| `RESERVATION_PARTNERS_SECRET_ARN` | Preferred server-only full Secrets Manager ARN. The web runtime reads `AWSCURRENT` using its IAM role and caches validated partner configuration for 60 seconds. A configured secret takes precedence over local JSON and fails closed if unavailable or invalid. |
| `RESERVATION_PARTNERS_JSON` | Explicit local-development compatibility configuration, used only when no secret ARN is configured. JSON map keyed by twin UUID, with `apiKey`, allowed revision UUIDs in `menu`, and optional `name`. Never put keys in `NEXT_PUBLIC_*` variables or commit real partner values. |

Configure each API origin for its own service. The presence of a shared navbar does not merge credentials. A KnownFood key is not a LibreKitchen operator key, and neither should be replaced with a MagicMenu service credential.

The active Terraform deployment explicitly supplies the separate LibreKitchen endpoints and selects live-only mode. These optional `config` fields are available independently in staging and production:

| Terraform field | Deployed default |
| --- | --- |
| `librekitchen_api_url` | `https://api.librekitchen.org` |
| `librekitchen_ws_url` | `wss://ws.librekitchen.org` |
| `librekitchen_ws_transport` | `apigateway` |
| `librekitchen_mock_mode` | `false` |
| `knownfood_offers_api_url` | Empty; live supplier-offer preview is unavailable until a compatible service is connected. |
| `reservation_partners_secret_arn` | Empty; no secret-read permission is granted. |

These defaults match the preserved LibreKitchen deployment. Its API Gateway WebSocket service uses the separate `ws` hostname; the API hostname with native WebSocket transport is not equivalent. Override the endpoints explicitly for a separate staging backend, or set `librekitchen_mock_mode = true` for an isolated fixture workspace. The website-domain override does not change these service settings. For authenticated staging acceptance, use an isolated service environment or an explicitly authorized test workspace; the default service endpoints are live. Product price estimates are not supplier offers, and configuring the web offer origin does not change the LibreKitchen backend’s own upstream dependencies.

### Reservation-partner configuration

For deployed guest reservations, place the partner map in a **KnownFood-owned `us-east-1` Secrets Manager secret** encrypted with the AWS managed `aws/secretsmanager` key. Set that full ARN, including its generated suffix, in `config.reservation_partners_secret_arn` for the chosen environment. Terraform supplies the ARN to the Lambda and grants only `secretsmanager:GetSecretValue` on that exact resource. The secret value never enters Terraform variables, state, the Lambda environment, or the browser bundle. A custom KMS key would require an explicitly reviewed, key-specific grant; this module does not grant broad KMS access. See the [AWS permission contract](https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html).

The secret must contain a JSON object keyed by kitchen twin UUID. Each entry has a nonempty `apiKey`, an array of permitted recipe revision UUIDs in `menu`, and an optional display `name`. Use a separate, appropriately scoped partner credential for the intended workspace. An empty map disables all guest partners.

The server validates the entire map, shares concurrent refreshes, and caches a successful read for at most 60 seconds per warm process. AWS reads have a five-second deadline. On expiry, a failed refresh does not serve stale credentials or fall back to `RESERVATION_PARTNERS_JSON`. The reservation page and API show sanitized unavailable responses; secret values and SDK error details are not logged or returned. Changing `AWSCURRENT` takes effect after each process’s cache expires. Rotating a partner key invalidates prep-card cookies signed with the previous key after that refresh, so plan active-reservation continuity before rotation. Removing a partner also takes effect within that cache window.

## Authentication, demonstrations and evidence

The LibreKitchen **Live commons** key stays in browser memory. Changing it clears the workspace query cache. Operational reads and writes still require the backend's authorization. Guest handoff uses the configured partner only for its allowed menu; the resulting short-lived HttpOnly cookie is scoped to that reservation's prep-card API path and is secure in production. Keep private responses out of shared caches.

The LibreKitchen mutation proxy compares the request's complete `Origin` against the trusted server `SITE_URL` origin, including scheme and port. It does not derive trust from `Host` or forwarded headers; CloudFront can replace the origin-facing Host. Missing or invalid production `SITE_URL` fails closed. Local development has a loopback-only fallback when `SITE_URL` is absent. Configure the actual website origin before testing browser writes after a domain change.

The telemetry route opens the backend socket with the required `X-API-Key` handshake and streams readings to the authorized browser. Each relay response closes after 25 seconds, leaving time to flush before the web Lambda's 30-second timeout; the browser reconnects after clean end-of-stream. Production rollout must verify this bounded response and reconnect cycle through the actual Lambda/CloudFront path, including buffering and private-cache behavior. A local test is not verification of that infrastructure.

The demonstration records include sample recipe revisions, diets, reservations, operations and sensor observations. Demo edits remain tab-local. Demonstration signatures use the provided demonstration key and do not imply an independent clinical review or production kitchen trial. Live compilation and authorization failures must be surfaced as failures rather than described as successful verification.

Missing product nutrients remain unknown, not zero. Missing allergen evidence is not an affirmative free-from claim. Keep distinctions among a structural graph check, provenance, attestation, measured run and clinical assessment; preserve source versions and review scope.

## Build and deployment

From the repository root, the existing KnownFood container build context remains `apps/web`:

```sh
docker build --platform linux/amd64 -t knowingfood-web apps/web
```

This Dockerfile builds the standalone Next.js server with npm, retains the Lambda Web Adapter and listens on port 8080. The existing deployment copies the server to writable `/tmp` for Next's incremental cache. Continue publishing `/_next/static` assets from the exact image used by the deployment, as described in [HANDOFF.md](../../HANDOFF.md). The imported LibreKitchen Dockerfile is a separate preserved deployment artifact.

Set production configuration through the existing KnownFood runtime, with `SITE_URL=https://knownfood.org` in production and `SITE_URL=https://staging.knownfood.org` in staging. Keep the optional `web_domain`, `web_zone_id` and `web_certificate_arn` overrides unset for this release. Verify metadata, sitemaps, private cookies and streaming at the existing hostnames after staging acceptance. The Knowing Food rename and new-domain TLS/DNS/redirect transition are deferred. See [the foundation deployment notes](../../docs/KNOWINGFOOD_FOUNDATION.md#canonical-domain-rollout) and [the release-readiness record](../../docs/RELEASE_READINESS.md).

## Source and organizational status

The repository preserves the complete LibreKitchen source and its source identifiers; active UI copies are adapted in this directory. The import does not grant a blanket software or data license, assign schemas to MagicMenu, or make private operational data public. Knowing Food is wholly owned by MagicMenu, Inc. It is a commercial business.

Editorial assets retain the source rights documented in the imported frontend. `public/tomatoes.jpg` is retained from the existing KnownFood deployment. Third-party fonts, icons and packages keep their own terms. See [LIBREKITCHEN_IMPORT.md](../../docs/LIBREKITCHEN_IMPORT.md) for the exact commits, manifests and reproducible immutable-source audit.
