# KnownFood foundation integration

KnownFood is the proposed public-interest umbrella for three connected areas of knowledge: food and products, recipes, and kitchen practice. The current public name is **KnownFood.org**, with canonical website `https://knownfood.org`. The Knowing Food rename and `knowingfood.org` domain transition are deferred. This change builds that public experience into the existing KnownFood repository and brings in the full LibreKitchen source while preserving each service's operational boundary.

## Current scope and status

GitHub access to `magicmenu-2025/knownfood-platform` is restored. The integration starts from its verified main commit `96b4417107be8f8597c50cbdf41622c1ff8ea532` and imports LibreKitchen commit `55d8fe249e50c3653e953f1ebd2d223f025ed371`. The foundation integration merged through [PR #5](https://github.com/magicmenu-2025/knownfood-platform/pull/5) at `406815f5e04e94b263a34ee195cfdabf51b80eb1`. A source merge does not establish that a particular environment has deployed that revision. The current release retains KnownFood.org and its existing DNS.

The active Next.js application remains `apps/web`. KnownFood's product data sheets, search, recalls, API contracts, sitemap system and runtime settings remain part of that application. The recipe catalog and LibreKitchen workspaces are added alongside the foundation pages. The complete, unchanged LibreKitchen source is preserved separately at `platforms/librekitchen`; see [the import audit and provenance record](LIBREKITCHEN_IMPORT.md).

The original KnownFood product routes retain server rendering, Product JSON-LD and one-hour ISR for product and version data. The developer page retains user-initiated Community key issuance, copy/hide controls and authenticated batch resolution. Its existing pricing display remains Public Web $0, Community Free API $0 with 5,000 calls per month, Developer $49 per month with 50,000 calls, and custom Enterprise access. Batch processing preserves input order, duplicates and leading-zero identifiers. Product price bands continue to be modeled estimates. These retained features do not activate a new payment flow.

The integration changes the website, its documentation and opt-in configuration for a future web-domain rollout. It does not apply database migrations, move production records, provision production API credentials, enable a payment processor, establish tax exemption or deploy either backend. The established, user-initiated KnownFood key issuance and batch console remain available under `/developers`; no live key is issued by preparing or testing this change. The existing root [AGENTS.md](../AGENTS.md) remains the KnownFood operating contract. Existing service runbooks remain in place; use [the active frontend README](../apps/web/README.md) for the new web layout and commands.

## Three areas, one public mission

| Area | Public purpose | Current web experience | Boundary |
| --- | --- | --- | --- |
| Food knowledge | Help people compare product identities, ingredients, nutrition, sourcing context and available evidence across channels. | `/food`, `/search`, `/product/[slug]`, recall search and the existing food API. | Public facts and contributed evidence follow intake rules. Private catalogs and customer prices do not become public merely because they can be obtained. |
| Recipe knowledge | Make permitted recipes and their sources, quantities, dependencies and revisions easier to inspect and exchange. | `/recipes`, graph pages, comparison, proposals, diet protocols and verification views. | Each record retains its source rights and version. A graph representation is not permission to reproduce protected source material. |
| Kitchen knowledge | Support useful, contextual knowledge about methods, observations and kitchen practice. | `/kitchens` links to the preserved operations and reservation workspaces. | Private operational records, employee information and personal dietary information are not automatically public contributions. |

The website presents an intended nonprofit model. It does not claim IRS recognition or promise tax-deductible contributions. Governance, conflict-of-interest procedures, source agreements and any business service agreements must be finalized and published through the appropriate organizational process. The public benefit is intended to extend beyond any single vendor or application.

Public exploration and paid organizational services can be described as the intended access model without implying that every dataset permits commercial redistribution. Metering and API access rights are distinct from a record's underlying license. No checkout, donation form or recurring billing activation is introduced by this change. The contribution form creates a local JSON brief; it does not upload the brief, accept a contribution agreement or grant a license.

## Sources, rights and intellectual property

Follow the existing KnownFood intake classifications: `PUBLIC_DOMAIN_US_GOV`, `PUBLIC_FACTUAL_CLEAN`, `BRAND_CONTRIBUTED_COMMERCIAL` and `ODBL_SHARE_ALIKE_ISOLATED`. Unclassified material stays outside ingestion. ODbL content remains isolated; this integration does not merge it into the canonical product graph or broaden commercial API access to it. Retain source identity, rights, retrieval context, immutable evidence and the scope of any review.

For recipes, a source review should distinguish the recipe's factual or functional content from its original prose, images and other contributed material, and record the applicable permission for each. The site links to the [U.S. Copyright Office's Circular 33](https://www.copyright.gov/circs/circ33.pdf), [USDA FoodData Central's API and data guidance](https://fdc.nal.usda.gov/api-guide/) and source-specific license terms. These references do not establish the rights of every item on a government, supplier or recipe website. DAG conversion, normalization and aggregation do not replace that review.

MagicMenu's execution implementation, compiler behavior, optimization and application-specific definitions require their own ownership and licensing agreements. The public foundation can steward contributed knowledge and published interoperability contracts under documented terms. This website neither assigns existing LibreKitchen schemas to MagicMenu nor declares all execution data to be foundation property. The preserved source includes its existing recipe and operational implementations; their ownership is not rewritten by the new navigation or branding.

Private kitchen telemetry may eventually support authorized research contributions, but publication requires a defined extraction and review process, permission and privacy/confidentiality controls. Running the shared website is not consent to publish a kitchen's operational events or a person's dietary needs. A structurally valid graph, a signed record, a measured run and a clinical review have different scopes and must remain distinguishable.

## Retained runtime and service boundaries

| Component | Active location or endpoint | Deployment responsibility |
| --- | --- | --- |
| Foundation and unified web application | `apps/web` | Existing KnownFood web deployment and its dedicated AWS account. |
| Canonical food API, ingestion and database | Root `services/`, `packages/`, `infra/`; `api.knownfood.org` | KnownFood account, credentials, state and migrations. |
| Recipe, diet and operational API | `api.librekitchen.org` | Existing, separately managed LibreKitchen service and account. |
| LibreKitchen source archive | `platforms/librekitchen` | Immutable import; deployment templates remain nested and inactive in KnownFood CI. |
| Published LibreKitchen schemas | `spec.librekitchen.org` | Existing schema publication deployment. |
| MagicMenu execution application | Outside this repository's runtime | Separate application, account, databases and credentials; consumes permitted HTTPS contracts. |

`SITE_URL` remains the server runtime canonical-site setting and supplies the trusted origin for LibreKitchen browser mutations. `KNOWNFOOD_API_URL` remains the server runtime origin for KnownFood product, search, recall and sitemap requests. Supplier-offer preview uses the separate, optional `KNOWNFOOD_OFFERS_API_URL`; absent configuration produces an explicit unavailable state and does not reinterpret modeled product prices as supplier offers. `LIBREKITCHEN_API_URL` and `LIBREKITCHEN_WS_URL` are the preferred server runtime origins for their respective services; their `NEXT_PUBLIC_*` variants are compatibility fallbacks. The new branding must not silently replace existing production settings. Partner credentials remain independently configured; see [the environment table](../apps/web/README.md#runtime-configuration).

Terraform's optional `web_domain`, `web_zone_id` and `web_certificate_arn` settings provide a future web-only override. Supply all three together; their unset defaults preserve the existing `domain`, `zone_id` and `certificate_arn` configuration. A complete override changes the website's domain, Route 53 zone and certificate, together with the API's permitted browser origin. It does not rename the API hostname, change its certificate or DNS zone, move an account, or migrate backend state. Leave these three overrides unset for the current KnownFood.org release. The example values for `knowingfood.org` and staging are deferred opt-in configuration, not a current release step. The override replaces the main website alias/record and its `www` alias; it does not create legacy-domain redirects. Establish the old-host continuity plan before applying it.

The active web Lambda also receives explicit LibreKitchen settings through optional Terraform fields: `librekitchen_api_url = "https://api.librekitchen.org"`, `librekitchen_ws_url = "wss://ws.librekitchen.org"`, `librekitchen_ws_transport = "apigateway"`, and `librekitchen_mock_mode = false`. These defaults match the preserved service deployment and select live-only operation. In particular, the API Gateway WebSocket service requires its separate `ws` hostname and transport. Each KnownFood environment can select different service endpoints or explicitly enable fixture mode; none of these values follow the website-domain override. The optional `knownfood_offers_api_url` defaults to empty until a compatible offer service is verified. The optional `reservation_partners_secret_arn` also defaults to empty; when supplied, Terraform passes only that ARN and grants `GetSecretValue` on that exact, same-account `us-east-1` secret. Use the AWS managed `aws/secretsmanager` encryption key. See the [reservation configuration and rotation contract](../apps/web/README.md#reservation-partner-configuration).

Public browsing does not require an operator key. Existing private operations continue to require authorized keys or scoped guest handoff tokens. The browser operator key is held in memory, separate from KnownFood credentials. Server-configured reservation partners use scoped card cookies; no service credential should be placed in a `NEXT_PUBLIC_*` variable or written into a client bundle. Preserve backend authorization even when multiple services share one public navigation.

LibreKitchen mutation checks compare the full request `Origin`, including scheme and port, to the trusted `SITE_URL` origin. They do not trust the incoming `Host` or forwarded headers. Production requires an explicit valid `SITE_URL`; metadata fallbacks do not satisfy this authorization check. Telemetry relay responses close after 25 seconds so they can flush within the web Lambda's 30-second timeout, then the browser reconnects. Both behaviors must be exercised through the final edge configuration.

## Canonical domain rollout

The current release uses **KnownFood.org**, `https://knownfood.org` in production and `https://staging.knownfood.org` in staging. Keep the existing website domain, zone and certificate configuration; do not set the three web-only domain overrides for this release. The sequence below is a runbook, not a record of completed deployments. [The release-readiness record](RELEASE_READINESS.md) distinguishes observed live conditions from source verification.

1. **Confirm the deployment account and current release state.** Use the dedicated KnownFood AWS account and its existing isolated staging/production state. Inventory the deployed web/API image digests, CloudFront aliases/origins, certificate coverage, DNS records and private Terraform inputs. Retain independent LibreKitchen and MagicMenu accounts, credentials and databases.
2. **Verify backend capabilities before updating the website.** Confirm `/v1/sitemap/manifest?shard_size=25000` and a real product shard on the staging food API. The December 2 readiness check found 404s on both live food APIs even though the current source already registers the sitemap router. Inspect the API image/schema version and release that existing implementation through its own appropriate process; do not substitute an incomplete static sitemap or run unrelated historical migrations. A missing supplier-offer service is surfaced as unavailable. LibreKitchen's backend concept, offer and traceability dependencies require separate acceptance against their configured upstreams.
3. **Configure the staging runtime and partner access.** Retain the existing staging hostname and its trusted `SITE_URL`. Select explicit LibreKitchen API/WebSocket origins and live-only or labeled fixture mode. The default service endpoints are live; use isolated endpoints or an authorized test workspace for operational writes. If guest reservations are in scope, create the scoped partner JSON secret outside Terraform and supply its full ARN through `reservation_partners_secret_arn`. Verify the runtime's exact-secret access and rotation behavior without exposing credentials.
4. **Build and publish one immutable staging image.** Build the accepted commit as Linux `amd64`, publish its immutable ECR digest, and extract `/opt/site/.next/static` from that exact image. Upload those assets under `/_next/static/` before switching the web Lambda image. Retain previous objects; do not use a delete sync. The separate browser-test build is not the release asset source. Keep prior image digests and assets available for rollback.
5. **Accept the application through the actual staging edge.** Verify search, product pages, evidence, recalls, complete sitemap output, recipe graphs, diets, unavailable service states and authorized workspaces. Check keyboard navigation and narrow screens. Exercise the complete trusted-Origin check, private no-store responses, secure scoped reservation cookies and prep-card reloads. Confirm the telemetry relay's 25-second close and browser reconnect through Lambda/CloudFront, including buffering and delivery. A fixture pass does not prove live authorization or transport.
6. **Release on the existing KnownFood.org hostname after staging acceptance.** Retain the existing website aliases, authoritative zone and certificate. Set production `SITE_URL=https://knownfood.org`, preserve the existing food API origin and independent LibreKitchen service origins, and review the image/runtime plan against the actual production state. Keep the web-only domain overrides unset. Publish the exact-image assets before updating the web Lambda, and retain the previous image/runtime settings and assets for rollback.
7. **Verify the current public origin.** Verify the KnownFood.org certificate, canonical metadata, robots file, complete sitemap set, static assets, private workflows and existing `www` redirect. Invalidate `/product/*`, `/sitemap.xml`, `/sitemaps/*` and `/robots.txt` as needed for changed public documents; the edge cache can otherwise retain the prior release. Record the actual image digest and observed results.
8. **Record the verified release result.** Update deployment status only after acceptance. Publish governance and licensing details when established. Keep organization formation, source permissions and payment activation tied to their own evidence.

### Deferred Knowing Food rename and domain transition

A future switch to `knowingfood.org` needs a separate deployment change. Confirm registrar control and the complete authoritative DNS zone, obtain an issued KnownFood-owned `us-east-1` certificate with the required names, and prepare a concrete distribution/alias/state transition that preserves old-host continuity. Map public KnownFood GET/HEAD URLs to equivalent paths and query strings; map LibreKitchen's former root catalog to `/recipes`. Keep API/streaming hosts and private POST flows separate, and plan continuity for host-scoped cookies and active workspaces.

Only that later transition should opt into `web_domain`, `web_zone_id` and `web_certificate_arn` together and change the production canonical origin. The current CloudFront public cache policy omits Host, so the later transition must invalidate cached public metadata and verify both the new origin and legacy redirects. These future steps are not prerequisites for the current KnownFood.org release.

The original [KnownFood handoff](../HANDOFF.md) documents the exact-image asset procedure and service deployment history. Its historical Phase A rollout also changes backend/worker images, migrations and ingestion settings; do not execute that entire procedure as a foundation web rollout. This change requires an environment-specific plan against the actual existing state. No account consolidation, DNS mutation or production deployment is performed by these documentation changes.

## Verification

Run the immutable import check from the repository root:

```sh
python tools/check_librekitchen_import.py
```

Run the frontend checks from `apps/web`:

```sh
npm ci
npm run typecheck
npm run lint
npm run test:unit
npm run build
npm run test:e2e
```

The browser suite requires Chromium; see the frontend README for installation and an existing-binary option. A successful import audit proves source preservation. A successful application build or fixture test does not establish production API availability, operational authorization, clinical correctness, a license grant or deployment completion. Record the actual results and environment in the PR.
