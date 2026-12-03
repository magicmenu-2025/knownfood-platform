# Knowing Food foundation integration

Knowing Food is the proposed public-interest umbrella for three connected areas of knowledge: food and products, recipes, and kitchen practice. The intended canonical website is `https://knowingfood.org`. This change builds that public experience into the existing KnownFood repository and brings in the full LibreKitchen source while preserving each service's operational boundary.

## Current scope and status

GitHub access to `magicmenu-2025/knownfood-platform` is restored. The integration starts from its verified main commit `96b4417107be8f8597c50cbdf41622c1ff8ea532` and imports LibreKitchen commit `55d8fe249e50c3653e953f1ebd2d223f025ed371`. It is being prepared for a pull request against the existing KnownFood deployment. Publication of these files does not establish that the PR has merged, DNS has changed, or the new domain is live.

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

`SITE_URL` remains the server runtime canonical-site setting and supplies the trusted origin for LibreKitchen browser mutations. `KNOWNFOOD_API_URL` remains the server runtime origin for KnownFood requests and takes precedence over `NEXT_PUBLIC_KNOWNFOOD_API_URL` for LibreKitchen offer search. `LIBREKITCHEN_API_URL` and `LIBREKITCHEN_WS_URL` are the preferred server runtime origins for their respective services; their `NEXT_PUBLIC_*` variants are compatibility fallbacks. The new branding must not silently replace existing production settings. Partner credentials remain independently configured; see [the environment table](../apps/web/README.md#runtime-configuration).

Terraform's optional `web_domain`, `web_zone_id` and `web_certificate_arn` settings provide a future web-only override. Supply all three together; their unset defaults preserve the existing `domain`, `zone_id` and `certificate_arn` configuration. A complete override changes the website's domain, Route 53 zone and certificate, together with the API's permitted browser origin. It does not rename the API hostname, change its certificate or DNS zone, move an account, or migrate backend state. The example values for `knowingfood.org` and staging are opt-in configuration, not a deployed cutover.

The active web Lambda also receives explicit LibreKitchen settings through optional Terraform fields: `librekitchen_api_url = "https://api.librekitchen.org"`, `librekitchen_ws_url = "wss://ws.librekitchen.org"`, `librekitchen_ws_transport = "apigateway"`, and `librekitchen_mock_mode = false`. These defaults match the preserved service deployment and select live-only operation. In particular, the API Gateway WebSocket service requires its separate `ws` hostname and transport. Each KnownFood environment can select different service endpoints or explicitly enable fixture mode; none of these values follow the website-domain override. No operator or partner key is added by this configuration.

Public browsing does not require an operator key. Existing private operations continue to require authorized keys or scoped guest handoff tokens. The browser operator key is held in memory, separate from KnownFood credentials. Server-configured reservation partners use scoped card cookies; no service credential should be placed in a `NEXT_PUBLIC_*` variable or written into a client bundle. Preserve backend authorization even when multiple services share one public navigation.

LibreKitchen mutation checks compare the full request `Origin`, including scheme and port, to the trusted `SITE_URL` origin. They do not trust the incoming `Host` or forwarded headers. Production requires an explicit valid `SITE_URL`; metadata fallbacks do not satisfy this authorization check. Telemetry relay responses close after 25 seconds so they can flush within the web Lambda's 30-second timeout, then the browser reconnects. Both behaviors must be exercised through the final edge configuration.

## Canonical domain rollout

The following is a future deployment sequence, not a record of changes already applied. Existing `knownfood.org` and `librekitchen.org` deployments remain the rollback reference until the replacement is accepted.

1. **Review the application in staging.** Build the active `apps/web` image using the existing KnownFood release process. Verify search, product pages, evidence, recalls, product sitemap shards, recipe graphs, diets, authorized workspaces and scoped guest cards. Check narrow screens, keyboard navigation, missing-data states and failure states. Verify real service responses separately from labeled fixtures.
2. **Confirm the deployment account and domain control.** Use the dedicated KnownFood AWS account and its existing isolated staging/production state. Confirm ownership and authoritative DNS for `knowingfood.org` and any intended `www` alias. Retain independent LibreKitchen and MagicMenu accounts, credentials and databases. A source import is not a reason to transfer those services or their secrets.
3. **Prepare certificate coverage and the distribution change.** Obtain and validate an ACM certificate in `us-east-1` for the names that CloudFront will serve. Review the existing distribution's aliases, origin configuration and the authoritative zone before a DNS change. Confirm any alternate-domain transfer requirements rather than assuming that changing an application string makes a hostname available.
4. **Configure the runtime deliberately.** Set the three web-only Terraform overrides together for the selected environment after its zone and certificate are ready. Set `SITE_URL=https://knowingfood.org` only in the environment intended to serve that canonical origin. Retain `KNOWNFOOD_API_URL=https://api.knownfood.org` unless there is a separately reviewed API migration. Prefer the server `LIBREKITCHEN_API_URL` and `LIBREKITCHEN_WS_URL` settings over their compatibility fallbacks, and supply partner credentials through the secret store. Use live-only mode for a production workspace that must not fall back to fixtures.
5. **Validate dynamic behavior at the actual edge.** Verify that browser mutations carry an `Origin` matching the complete trusted `SITE_URL` origin. Do not derive authorization from Host or forwarded headers. Confirm HTTPS and secure scoped cookies, and ensure private API and telemetry responses are not publicly cached. Exercise the telemetry relay's 25-second close and browser reconnect cycle within the web Lambda's 30-second timeout, including buffering and delivery through CloudFront. Confirm scoped reservation reloads and printed cards on the final hostname. Do not broadly disable origin checks to make a proxy work.
6. **Cut over the canonical website after acceptance.** Review and apply the required TLS, CloudFront and DNS changes together using the appropriate release process. Verify the public certificate, canonical metadata, robots file, complete sitemap set and asset paths from the new hostname. Retain the prior image digest and static assets for rollback.
7. **Transition older public URLs deliberately.** Map public `knownfood.org` pages to their equivalent paths and map LibreKitchen's old root catalog to `/recipes`. Preserve identifiers, query parameters and deep links. Do not redirect private POST, API or streaming traffic as if it were a public page. Existing host-specific cookies do not migrate with a redirect; guest links and active workspaces require an explicit transition. Keep `api.knownfood.org`, `api.librekitchen.org` and `spec.librekitchen.org` stable unless separately migrated.
8. **Record the release result.** Update deployment and canonical-domain status only after direct verification. Publish the final governance and licensing information when established. Keep organization formation, source permissions and any payment activation as explicit work items with their own evidence.

The original [KnownFood handoff](../HANDOFF.md) contains the service's image, static-asset and infrastructure release procedures. It also includes historical checks and paths from the baseline; they should not be mistaken for validation results for this integration. No account consolidation, DNS mutation or production deployment is performed by these documentation changes.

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
