# Knowing.Food commercial cutover

Current production clients use the [Knowing Food API](https://api.knowing.food/docs) and the [physics workbench](https://knowing.food/physics). This historical record identifies the original services by their former hostnames. Both former API hostnames are compatibility aliases with a December 31, 2028 sunset.

December 7, 2026 · `pivot/knowing-food-commercial` · based on `origin/main` at `8654a5017316f94acf23b22ddf635b0354fdb131`.

The commercial website, sandbox limits, GS1 resolver and pre-cutover routing are ready for review. This branch was built in a separate local checkout to protect existing edits. The owner will deploy the website. The unified gateway and hosted MCP have independent release schedules.

## Repository reconnaissance

Paths below are relative to the repository root. The existing Next.js route groups retain their internal names and share the same commercial navigation and footer.

| Surface | Implementation |
| --- | --- |
| Global layout, metadata and origin | `apps/web/src/app/layout.tsx`, `apps/web/src/lib/site.ts` |
| Global header and footer | `apps/web/src/components/shell.tsx`, mounted by `apps/web/src/app/(foundation)/layout.tsx` and `apps/web/src/app/(commons)/layout.tsx` |
| Robots, sitemap index and shards | `apps/web/src/app/robots.ts`, `apps/web/src/app/sitemap.xml/route.ts`, `apps/web/src/app/sitemaps/[name]/route.ts` |
| Home | `apps/web/src/app/(foundation)/page.tsx`, `apps/web/src/components/foundation-home.tsx` |
| Food, product sheets and GS1 | `apps/web/src/app/(foundation)/food/page.tsx`, `product/[slug]/page.tsx` and `01/[gtin]/route.ts` under that group. The GS1 route and canonical backend lookup are new. |
| Recipes, DAGs and diets | `apps/web/src/app/(commons)/recipes/page.tsx`, `dags/[slug]/page.tsx`, `dags/[slug]/compare/page.tsx`, `dags/[slug]/pull-requests/page.tsx` and `diets/page.tsx` under that group |
| Kitchens, developers, about, transparency, data rights, contribute and brands | Each has an existing `page.tsx` under `apps/web/src/app/(foundation)/` matching its public URL, including `legal/data-rights/page.tsx`. |
| Specifications | `apps/web/src/app/(foundation)/specs/` and its `stack2/`, `stack2/[slug]/`, `stack2/comment/` and `stack2/resources/` routes. Exports are in `apps/web/public/specifications/stack2/`. |
| Upstream clients and relays | `apps/web/src/lib/api.ts`, `catalog-server.ts`, `server.ts`, `apps/web/src/app/api/catalog/[...parts]/route.ts`, `apps/web/src/app/api/platform/v1/[...path]/route.ts` |
| Pricing, quotas, infrastructure | `apps/web/src/lib/food-plans.ts`, `services/api/auth/meter.py`, `services/api/main.py`, `infra/terraform/envs/{staging,prod}/main.tf`, `infra/terraform/modules/{platform,web}/` |
| Operating contract and earlier deployments | `AGENTS.md` and `HANDOFF.md` |

## Commerce and availability

The developer page offers a working sandbox key flow and direct commercial intake. MagicMenu, Inc. is the contracting party and seller. All five paid Talk to us buttons open plan-specific emails. MagicMenu issues paid invoices through its existing Stripe account. The website requires no Stripe key, checkout, or account-wide changes. Brand specs and label photos use structured email intake pending an upload service. The 400K+ SKU figure is a coverage target. Observed catalog counts come from the API. The manufacturer cost comparison is also presented as a target.

| Offer | Website terms | Billing implementation found |
| --- | --- | --- |
| Sandbox | $0, 500 credits/month, 50/day, 10 RPM, five items/batch | This branch enforces the limits for new and existing free keys, including weighted requests and UTC day/month boundaries. |
| Prepaid | $49/10K or $199/50K, 12 months | Matching denominations in the separate billing branch. Provisioning is absent from this base. |
| Starter | $49/month, 10K credits | Separate billing branch lists $29/month, or $24/month equivalent annually. |
| Growth | $199/month, 75K credits | Separate billing branch lists $149/month, or $119/month equivalent annually. |
| Scale | $499/month, 350K credits | Separate billing branch lists $499/month, or $399/month equivalent annually. |
| Enterprise / Founding / Bulk | $750–$2,750+/month or $15K–$75K/year. The 30-day founding offer is $750/month or $5,500/year prepaid. | Separate branch has a $1,250 default Enterprise rate. The founding offer needs a negotiated entitlement. |

There is no `services/api/billing/tiers.py` in this branch. The separate local `phase-c2/product-growth-web` revision `d5e18c5` contains that file, the commercial credit allowances, an older grant plan, and runtime `STRIPE_PRICE_ID_*` and `STRIPE_METER_PRICE_ID_*` lookups. Live Stripe product/price IDs and their currency, interval and amounts were unverified. Use the agreed customer price when MagicMenu issues a direct invoice. The separate billing code is outside the website flow. On the current base the legacy DEV entitlement still caps at 50,000 credits and 300 RPM, while Enterprise uses operator-configured limits. Paid plans require manual provisioning consistent with the agreement.

The public route map documents the unified gateway contract. The food backend on this branch supports canonical product reads, metered batch resolution, GS1 lookup, recalls and existing RD review. The GS1 lookup also needs the backend release. Specification REST aliases, cross-library key authorization and kitchen gateway aliases require gateway work. Recipe analysis and label-photo ingestion are marked for rollout. The 5-credit and 10-credit rates and the conditional zero-credit waiver describe those future endpoints. The working web specification registry and its 82 exports are available independently.

The MCP quickstart is marked for publication of `knowingfood-mcp` and deployment of the hosted server. The separate branch uses the older package name `knownfood-mcp`. Claude Desktop and Cursor use JSON. Codex uses its native TOML server configuration. Real-time telemetry is a reserved endpoint.

## Compare incident

The old compare page inherited a force-dynamic layout that could await an uncached 2.2-second upstream probe. The browser then fetched the DAG, pull requests and a catalog of potential comparison revisions. The catalog walked 100-row pages until exhaustion. Individual relayed requests could run for 20 seconds and client retries could extend the wait. The initial page and the subsequent browser reads are separate requests. No historical request ID or edge trace was available to identify which request the original client closed. A later GET to the legacy deployed compare page returned HTTP 200 in 3.520998 seconds.

The compare shell selects live or demo mode at request time, with 60-second public edge caching. The DAG relay has a 3.5-second upstream deadline. The initial comparison reads one catalog page, disables automatic retries, and supports explicit fork/version lookup for older revisions. Inline retry and a route error boundary keep the page usable during failures. Private operations and reservation pages retain dynamic rendering. A deliberately stalled test upstream yielded compare HTML in 0.02 seconds and a controlled relay error in 3.55 seconds.

## Rights, provenance and cache behavior

Share-alike demo DAGs retain their original license and are identified as isolated examples. The commercial recipe explorer only admits explicitly allowed licenses. The signed demo fixture moved byte-for-byte into `packages/kitchen-demo/`. Stack 3 historical compendia moved intact into `docs/archive/`. The small feedback index preserves historic section references. All 82 public Stack 2 JSON/Markdown pairs were checked against the downloadable ZIP and registry. Original source provenance hashes are preserved.

The CloudFront default disables caching. Public product, GS1, food, diet, specification, sitemap, robots and rights routes have explicit cache policies. The interactive Stack 2 comment form takes precedence over the public specification pattern. API relays, credentials, search, developer, contribution and brand pages are private/no-store. No PostgreSQL model, schema or migration changed.

## Production settings for the deployment owner

Set the public values both when building the Next.js image and on the web Lambda. Client bundles include build-time values. The Docker build accepts each public setting below as a build argument and requires the named local source context `--build-context kitchen_demo=packages/kitchen-demo` when invoked from the repository root.

| Variable | Value for production |
| --- | --- |
| `NEXT_PUBLIC_SITE_URL` | `https://knowing.food` |
| `NEXT_PUBLIC_API_URL` | `https://api.knowing.food` |
| `NEXT_PUBLIC_MCP_URL` | `https://mcp.knowing.food` |
| `NEXT_PUBLIC_CONTACT_EMAIL` | `hello@knowing.food` |
| `NEXT_PUBLIC_STREAM_URL` | `wss://stream.knowing.food` (reserved) |
| `SITE_URL` | `https://knowing.food` for compatibility with previous deployment configuration |
| `FOOD_API_UPSTREAM_URL` | Set privately to `https://api.knownfood.org` while the food gateway remains on its previous host. Remove the override after unified food routes pass authenticated reads and key issuance. |
| `KITCHEN_API_UPSTREAM_URL` | Set privately to `https://api.librekitchen.org` while the kitchen service uses its original paths. Remove the override after the unified recipe, diet and kitchen routes and key work. The presence of this override selects the legacy path layout. |
| `KITCHEN_WS_URL`, `KITCHEN_WS_TRANSPORT` | Preserve the existing live gateway, currently `wss://ws.librekitchen.org` and `apigateway`, until telemetry is available on the reserved hostname. |
| `NEXT_PUBLIC_MOCK_MODE` | `false` for live production upstreams |

## DNS and HTTPS approval packet

**Hold delegation.** The new public Route 53 zone in KnownFood account `908244053445` is `Z07244731P9ITHB74FYQG`. The GoDaddy export covered only `knowing.food`. Both of its live authoritative servers agreed on the DMARC policy, Domain Connect CNAME and old www CNAME. Neither returned an apex MX or TXT record. The export contains no other mail or ownership records. The parked apex and the old SOA/NS were excluded. A monitored `hello@knowing.food` mailbox still needs its mail provider's real routing and verification settings before the commercial mail links can receive leads.

### Route 53 delegation for owner review

| Assigned nameservers for knowing.food |
| --- |
| `ns-298.awsdns-37.com` |
| `ns-607.awsdns-11.net` |
| `ns-1415.awsdns-48.org` |
| `ns-1765.awsdns-28.co.uk` |

The current registrar delegation remains `ns75.domaincontrol.com` and `ns76.domaincontrol.com`. Two authoritative .food servers returned NOERROR with zero DS answers and signed denial records. The new zone reports `NOT_SIGNING`. Recheck the parent DS before the owner approves a nameserver change.

### Records for review

Owners below are relative to `knowing.food.`. The four assigned Route 53 servers were queried directly and returned the four staged records identically. Route 53 also serves its own SOA and NS.

| Owner | Type | TTL | Value or alias target | State |
| --- | --- | --- | --- | --- |
| `_dmarc` | TXT | 3600 | `v=DMARC1; p=quarantine; adkim=r; aspf=r; rua=mailto:dmarc_rua@onsecureserver.net;` | Staged |
| `_domainconnect` | CNAME | 3600 | `_domainconnect.gd.domaincontrol.com.` | Staged |
| `_409ad06285be12f24f7a39cfc018825a` | CNAME | 300 | `_881f32ffdf7a6251f5136ac10d27e7ed.wzccmgtwzk.acm-validations.aws.` | Staged for ACM |
| `_a6aa2b3a75f23f2ea158626859181867.www` | CNAME | 300 | `_de8156f0db26a1906f177bae015a33ef.wzccmgtwzk.acm-validations.aws.` | Staged for ACM |
| `@` | A alias | inherited | Web-only CloudFront site distribution | Prepared in Terraform, target allocated at deployment |
| `www` | A and AAAA aliases | inherited | IPv6-enabled CloudFront 308 redirect distribution | Prepared in Terraform, target allocated at deployment |

### Owner deployment and pre-delegation checks

1. Certificate issuance is complete. Both authoritative GoDaddy servers returned both CNAMEs with TTL 1800. At 2:25 p.m. Mountain on December 7, 2026, us-east-1 ACM issued certificate `51bb3fa7-0a70-4fe0-b513-5d090a3d5d39`. Both names report `SUCCESS` and the certificate has no attached resources. The corresponding Route 53 CNAMEs use TTL 300 for renewal. Keep the validation records in place.
2. Merge the isolated release with `[isolated-web]` in the squash commit title. Main CI then publishes only its exact web image and skips staging asset uploads. Use the separate web-only Terraform root at `infra/terraform/envs/knowing-food-web`, with its own S3 state key, the KnownFood backend bucket/locking settings and an immutable reviewed `web_image`. Keep existing prod settings and apply targets separate. This root references the staged zone and certificate and provisions only the new website stack. The old production distribution `E1212T2DNLAIDQ` serves `knowingfood.org` and has no matching alias or certificate for either new hostname. Preflight TLS against that origin failed for both names. The old API hosts remain the server-side upstreams.
3. The owner deploys the web-only stack and uploads the matching image's `.next/static/` contents into `s3://knowing-food-commercial-908244053445-web/_next/static/`. Read `website_targets` from the new state. Verify all A/AAAA answers directly against the four nameservers. The apex uses IPv4 and www supports both address families.
4. Before delegation, use `curl --connect-to knowing.food:443:APEX_TARGET:443 https://knowing.food/` and `curl --connect-to www.knowing.food:443:WWW_TARGET:443 -I 'https://www.knowing.food/food?q=oat'` with the actual CloudFront targets. Verify a trusted certificate on both requests, branded HTTP 200 HTML with working static assets, and HTTP 308 to `https://knowing.food/food?q=oat`. Recheck the existing website and privately routed APIs. Confirm inbound delivery for `hello@knowing.food`.
5. Present the populated alias targets, HTTPS results, mail results and parent DS check for explicit owner approval before changing GoDaddy delegation. Retain the old record set for rollback and keep `knowingfood.org` serving independently. No registrar action, website deployment, legacy API change or Terraform apply took place during preparation.

## Verification evidence

### Brand and domain hygiene

The requested grep was run over a fresh export of the staged files so dependencies, compiler caches and build outputs were excluded. Both matches are the approved commercial disclaimer or its browser assertion. Unintended matches total zero.

```text
apps/web/tests/commons.e2e.spec.ts:220:    "It is not a nonprofit",
apps/web/src/lib/site.ts:13:export const STATUS_LINE = `${SITE_NAME} is a commercial food-intelligence brand of ${OWNER_NAME} It is not a nonprofit. © 2026 MagicMenu, Inc.`;
```

### Pricing leak check

The smoke test checked rendered developer-page text for the former stand-alone free allowance and partnership-brief copy.

```text
Pricing leak matches: 0
```

### Type safety and production build

From `apps/web`, `npm run typecheck && npm run build` exited 0.

```text
> knownfood-web@0.1.0 typecheck
> next typegen && tsc --noEmit

Generating route types...
✓ Types generated successfully

> knownfood-web@0.1.0 build
> next build --webpack

▲ Next.js 16.4.6 (webpack)
✓ Running next.config.mjs took 13ms

  Creating an optimized production build ...
✓ Compiled successfully in 4.9s
  Running TypeScript ...
  Finished TypeScript in 3.6s ...
  Collecting page data using 9 workers ...
  Generating static pages using 9 workers (0/99) ...
  Generating static pages using 9 workers (24/99)
  Generating static pages using 9 workers (49/99)
  Generating static pages using 9 workers (74/99)
✓ Generating static pages using 9 workers (99/99) in 4.3s
  Finalizing page optimization ...
  Collecting build traces ...

Route (app)                             Revalidate  Expire
┌ ƒ /
├ ○ /_not-found
├ ƒ /01/[gtin]
├ ○ /about
├ ƒ /api/catalog/[...parts]
├ ƒ /api/demo/v1/revisions/[id]/verify
├ ƒ /api/health
├ ƒ /api/platform/v1/[...path]
├ ƒ /api/spec-feedback
├ ƒ /api/telemetry/[twinId]
├ ƒ /brands
├ ƒ /contribute
├ ƒ /dags/[slug]
├ ● /dags/[slug]/compare
├ ƒ /dags/[slug]/pull-requests
├ ƒ /developers
├ ○ /diets                                      1m      1y
├ ƒ /diets/[slug]
├ ○ /food                                       1m      1y
├ ○ /icon.svg
├ ƒ /kitchens
├ ○ /legal/data-rights                          1h      1y
├ ƒ /ops/twins/[twinId]
├ ● /product/[slug]
├ ○ /recipes                                    1m      1y
├ ƒ /reserve/[twinId]
├ ƒ /reserve/[twinId]/prep-card/[id]
├ ○ /robots.txt                                 1h      1y
├ ƒ /search
├ ƒ /sitemap.xml
├ ƒ /sitemaps/[name]
├ ○ /specs
├ ƒ /specs/[pending]
├ ○ /specs/stack2
├   /specs/stack2/[slug]
│ ├ ● /specs/stack2/ksp-0001
│ ├ ● /specs/stack2/ksp-0002
│ ├ ● /specs/stack2/ksp-0003
│ └ ● [+79 more paths]
├ ƒ /specs/stack2/comment
├ ○ /specs/stack2/resources
└ ○ /transparency                               1h      1y


○  (Static)   prerendered as static content
●  (SSG)      prerendered as static HTML (uses generateStaticParams)
ƒ  (Dynamic)  server-rendered on demand
```

### Local production route checks

A production Next.js build used a controlled upstream. The GS1 fixture verified the redirect to its own product sheet. The final check deliberately stalled the upstream.

```text
200 /  0.17s  private, no-cache, no-store, max-age=0, must-revalidate
200 /food  0.02s  s-maxage=60, stale-while-revalidate=31535940
200 /recipes  0.01s  s-maxage=60, stale-while-revalidate=31535940
200 /dags/citrus-thyme-reduction/compare  0.02s  s-maxage=60, stale-while-revalidate=31535940
200 /diets  0.01s  s-maxage=60, stale-while-revalidate=31535940
200 /kitchens  0.03s  private, no-cache, no-store, max-age=0, must-revalidate
200 /specs  0.02s  s-maxage=31536000
200 /specs/stack2/kfs-3101  0.07s  s-maxage=31536000
200 /developers  0.02s  private, no-store
Pricing leak matches: 0
200 /about  0.03s  s-maxage=31536000
200 /transparency  0.05s  s-maxage=3600, stale-while-revalidate=31532400
200 /legal/data-rights  0.06s  s-maxage=3600, stale-while-revalidate=31532400
200 /contribute  0.02s  private, no-store
200 /brands  0.02s  private, no-store
200 /search  0.05s  private, no-store
200 /product/fixture-pantry-oat-blend  0.12s  public, s-maxage=3600, stale-while-revalidate=86400
200 /robots.txt  0.01s  public, max-age=3600, s-maxage=3600, stale-while-revalidate=86400
200 /sitemap.xml  0.01s  public, max-age=3600, s-maxage=3600, stale-while-revalidate=86400
307 /01/00000000000017 -> /product/fixture-pantry-oat-blend
502 stalled DAG upstream returned controlled error in 3.55s; compare page remained available
```

### Regression suites

Python 3.11 and PostgreSQL 16 with pgvector and pg_trgm were used for the backend tests, including migration round trips. Browser tests used Chromium against the production build. Existing web assertions about the superseded public brand and pricing were updated to match the requested contract.

ruff check .

```text
All checks passed!
```

mypy packages/core services/api services/pipelines

```text
Success: no issues found in 53 source files
```

pytest

```text
================== 98 passed, 1 warning in 118.70s (0:01:58) ===================
```

Frontend unit suite

```text
 Test Files  7 passed (7)
      Tests  98 passed (98)
```

Playwright

```text
  53 passed (14.9s)
```

Redirect function tests

```text
ℹ tests 10
ℹ pass 10
ℹ fail 0
```

The Python suite emitted a Starlette TestClient deprecation warning. Web lint exited 0 with two anonymous-default-export warnings in the Next.js and PostCSS configuration. All 82 specification pairs, matching archive members and registry hashes passed verification. A separate Buildx build produced the standalone Lambda image. Its loopback health endpoint returned the following response.

```text
{"status":"ok","service":"knowingfood-web"}
HTTP 200
```

### Terraform

`terraform fmt -check -recursive infra/terraform` exited 0 with empty output. Both environment validations used installed providers and returned the following.

`terraform -chdir=infra/terraform/envs/staging validate -no-color`

```text
Success! The configuration is valid.
```

`terraform -chdir=infra/terraform/envs/prod validate -no-color`

```text
Success! The configuration is valid.
```

## Changed-file manifest

Paths are relative to the repository root. Renames show both paths.

```text
M  .env.example
M  .github/workflows/foundation-ci.yml
M  .github/workflows/knownfood-release.yml
M  HANDOFF.md
M  apps/web/Dockerfile
M  apps/web/README.md
M  apps/web/next.config.mjs
M  apps/web/public/brand/knowing-food-foundation-emblem.svg
M  apps/web/public/specifications/stack2/README.txt
M  apps/web/public/specifications/stack2/definitions.zip
M  apps/web/public/specifications/stack2/registry.json
M  apps/web/public/specifications/stack2/specs/KAS/KAS-0000.md
M  apps/web/public/specifications/stack2/specs/KAS/KAS-0010.md
M  apps/web/public/specifications/stack2/specs/KAS/KAS-0011.md
M  apps/web/public/specifications/stack2/specs/KAS/KAS-0012.md
M  apps/web/public/specifications/stack2/specs/KAS/KAS-0013.md
M  apps/web/public/specifications/stack2/specs/KAS/KAS-0014.md
M  apps/web/public/specifications/stack2/specs/KAS/KAS-0015.md
M  apps/web/public/specifications/stack2/specs/KFS/KFS-1101.md
M  apps/web/public/specifications/stack2/specs/KFS/KFS-1201.md
M  apps/web/public/specifications/stack2/specs/KFS/KFS-1301.md
M  apps/web/public/specifications/stack2/specs/KFS/KFS-2101.md
M  apps/web/public/specifications/stack2/specs/KFS/KFS-2201.md
M  apps/web/public/specifications/stack2/specs/KFS/KFS-3101.md
M  apps/web/public/specifications/stack2/specs/KFS/KFS-3201.md
M  apps/web/public/specifications/stack2/specs/KFS/KFS-4101.md
M  apps/web/public/specifications/stack2/specs/KFS/KFS-4201.md
M  apps/web/public/specifications/stack2/specs/KFS/KFS-5101.md
M  apps/web/public/specifications/stack2/specs/KKQ/KKQ-0001.md
M  apps/web/public/specifications/stack2/specs/KKQ/KKQ-4101.md
M  apps/web/public/specifications/stack2/specs/KKQ/KKQ-6204.md
M  apps/web/public/specifications/stack2/specs/KKQ/KKQ-7101.md
M  apps/web/public/specifications/stack2/specs/KKQ/KKQ-8101.md
M  apps/web/public/specifications/stack2/specs/KPS/KPS-1101.md
M  apps/web/public/specifications/stack2/specs/KPS/KPS-1201.md
M  apps/web/public/specifications/stack2/specs/KPS/KPS-2101.md
M  apps/web/public/specifications/stack2/specs/KPS/KPS-3101.md
M  apps/web/public/specifications/stack2/specs/KPS/KPS-4101.md
M  apps/web/public/specifications/stack2/specs/KPS/KPS-5101.md
M  apps/web/public/specifications/stack2/specs/KPS/KPS-5201.md
M  apps/web/public/specifications/stack2/specs/KPS/KPS-5202.md
M  apps/web/public/specifications/stack2/specs/KPS/KPS-5301.md
M  apps/web/public/specifications/stack2/specs/KPS/KPS-6204.md
M  apps/web/public/specifications/stack2/specs/KPS/KPS-6205.md
M  apps/web/public/specifications/stack2/specs/KPS/KPS-6301.md
M  apps/web/public/specifications/stack2/specs/KPS/KPS-7101.md
M  apps/web/public/specifications/stack2/specs/KPS/KPS-8101.md
M  apps/web/public/specifications/stack2/specs/KSP/KSP-0001.json
M  apps/web/public/specifications/stack2/specs/KSP/KSP-0001.md
M  apps/web/public/specifications/stack2/specs/KSP/KSP-0003.md
M  apps/web/public/specifications/stack2/specs/KSP/KSP-0006.json
M  apps/web/public/specifications/stack2/specs/KSP/KSP-0006.md
M  apps/web/scripts/knownfood-test-api.mjs
A  apps/web/src/app/(commons)/dags/[slug]/compare/error.tsx
M  apps/web/src/app/(commons)/dags/[slug]/compare/page.tsx
M  apps/web/src/app/(commons)/diets/page.tsx
M  apps/web/src/app/(commons)/layout.tsx
M  apps/web/src/app/(commons)/ops/twins/[twinId]/page.tsx
M  apps/web/src/app/(commons)/recipes/page.tsx
M  apps/web/src/app/(commons)/reserve/[twinId]/page.tsx
M  apps/web/src/app/(commons)/reserve/[twinId]/prep-card/[id]/page.tsx
A  apps/web/src/app/(foundation)/01/[gtin]/route.ts
M  apps/web/src/app/(foundation)/about/page.tsx
M  apps/web/src/app/(foundation)/brands/page.tsx
M  apps/web/src/app/(foundation)/contribute/page.tsx
M  apps/web/src/app/(foundation)/developers/page.tsx
M  apps/web/src/app/(foundation)/food/page.tsx
M  apps/web/src/app/(foundation)/kitchens/page.tsx
M  apps/web/src/app/(foundation)/legal/data-rights/page.tsx
M  apps/web/src/app/(foundation)/page.tsx
M  apps/web/src/app/(foundation)/product/[slug]/page.tsx
M  apps/web/src/app/(foundation)/search/page.tsx
M  apps/web/src/app/(foundation)/specs/layout.tsx
M  apps/web/src/app/(foundation)/transparency/page.tsx
M  apps/web/src/app/api/catalog/[...parts]/route.ts
M  apps/web/src/app/api/demo/v1/revisions/[id]/verify/route.ts
M  apps/web/src/app/api/platform/v1/[...path]/route.ts
M  apps/web/src/app/api/telemetry/[twinId]/route.ts
M  apps/web/src/app/icon.svg
M  apps/web/src/app/knowing.css
M  apps/web/src/app/knownfood.css
M  apps/web/src/app/robots.ts
M  apps/web/src/app/sitemap.xml/route.ts
M  apps/web/src/app/sitemaps/[name]/route.ts
M  apps/web/src/components/Console.tsx
M  apps/web/src/components/SearchBox.tsx
M  apps/web/src/components/api-explorer.tsx
M  apps/web/src/components/article.tsx
M  apps/web/src/components/brand-icons.tsx
M  apps/web/src/components/catalog.tsx
M  apps/web/src/components/contribution-form.tsx
M  apps/web/src/components/diets.tsx
A  apps/web/src/components/food-feed.tsx
M  apps/web/src/components/foundation-home.tsx
M  apps/web/src/components/reviews.tsx
M  apps/web/src/components/shell.tsx
M  apps/web/src/lib/api.ts
A  apps/web/src/lib/catalog-server.ts
M  apps/web/src/lib/demo.ts
M  apps/web/src/lib/food-plans.ts
M  apps/web/src/lib/public-pages.tsx
M  apps/web/src/lib/server.ts
M  apps/web/src/lib/site.ts
M  apps/web/src/lib/sitemap.ts
M  apps/web/src/lib/stack2-index.json
A  apps/web/src/lib/stack3-feedback-index.json
M  apps/web/src/lib/stack3.ts
M  apps/web/src/types/openfood/traceability.ts
M  apps/web/tests/commons.e2e.spec.ts
M  apps/web/tests/domain.unit.test.ts
M  apps/web/tests/knownfood.e2e.spec.ts
M  apps/web/tests/rebrand.e2e.spec.ts
M  apps/web/tests/rebrand.unit.test.ts
M  apps/web/tests/reservation-partners.unit.test.ts
M  apps/web/tests/spec-feedback.unit.test.ts
M  apps/web/tests/specs.e2e.spec.ts
M  apps/web/tests/telemetry.unit.test.ts
M  apps/web/tests/transport.unit.test.ts
M  apps/web/tsconfig.json
M  apps/web/vitest.config.mts
A  docs/COMMERCIAL_CUTOVER.md
R100  apps/web/public/specifications/stack3/review-23f51229/compendium.json  docs/archive/stack3/review-23f51229/compendium.json
R100  apps/web/public/specifications/stack3/review-23f51229/compendium.md  docs/archive/stack3/review-23f51229/compendium.md
A  infra/terraform/envs/knowing-food-web/.terraform.lock.hcl
A  infra/terraform/envs/knowing-food-web/main.tf
M  infra/terraform/envs/prod/main.tf
M  infra/terraform/envs/staging/main.tf
M  infra/terraform/modules/platform/main.tf
M  infra/terraform/modules/web/main.tf
M  infra/terraform/modules/web/tests/runtime_configuration.tftest.hcl
M  infra/terraform/modules/web/www_redirect.js
M  infra/terraform/modules/web/www_redirect.tf
R100  apps/web/src/lib/seed.json  packages/kitchen-demo/seed.json
A  packages/kitchen-demo/traceability.ts
M  services/api/auth/meter.py
M  services/api/main.py
M  services/api/routers/resolve.py
M  tests/integration/test_api.py
M  tests/unit/www_redirect.test.cjs
```
