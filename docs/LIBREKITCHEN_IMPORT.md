# LibreKitchen source import and provenance

Current production clients use the [Knowing Food API](https://api.knowing.food/docs) and the [physics workbench](https://knowing.food/physics). This historical record identifies the original services by their former hostnames. Both former API hostnames are compatibility aliases with a December 31, 2028 sunset.

The complete LibreKitchen source snapshot is preserved under [`platforms/librekitchen/`](../platforms/librekitchen/). Its backend, schemas, migrations, frontend, deployment definitions, tests, documentation and assets are included. The active combined website is [`apps/web/`](../apps/web/); it adapts a separate copy of the LibreKitchen frontend to the existing KnownFood application.

## Pinned sources

| Source | Commit | Git root tree | Tracked files |
| --- | --- | --- | ---: |
| [KnownFood baseline](https://github.com/magicmenu-2025/knownfood-platform/tree/96b4417107be8f8597c50cbdf41622c1ff8ea532) | `96b4417107be8f8597c50cbdf41622c1ff8ea532` | `577427ac11bf3176b0f1f46f96536331cfb15bf2` | 141 |
| [LibreKitchen import](https://github.com/dusty-dequine/librekitchen-platform/tree/55d8fe249e50c3653e953f1ebd2d223f025ed371) | `55d8fe249e50c3653e953f1ebd2d223f025ed371` | `14e3ec4cd821641506115baabef46fe371ee04c5` | 220 |

The source inventories are [`knownfood-source-manifest.json`](knownfood-source-manifest.json) and [`librekitchen-source-manifest.json`](librekitchen-source-manifest.json). Each entry records its original path, Git mode, blob SHA and byte count. The KnownFood inventory describes the starting baseline; intentional changes to its active web application and root documentation are part of this integration. The LibreKitchen inventory describes an immutable import.

Repository access is restored. Both snapshots were retrieved through the authenticated GitHub connector and every downloaded file was checked against its Git blob SHA before integration. The source integration merged through [PR #5](https://github.com/magicmenu-2025/knownfood-platform/pull/5) against `magicmenu-2025/knownfood-platform`. The current public name and domain remain KnownFood.org; the Knowing Food rename is deferred. A source import or merge does not establish that either service has been redeployed.

## Reproduce the immutable import audit

From the repository root, using Python 3.11 or later:

```sh
python tools/check_librekitchen_import.py
```

The checker performs no network calls and requires no dependencies. It:

- Checks all **220 files**, totaling **1,794,486 bytes**, using Git's `blob <byte-count>\0<bytes>` hashing format.
- Detects missing and unexpected files, symlinks, changed contents and changed executable modes on POSIX systems.
- Reconstructs the directory tree, including file modes, from the manifest and checks its hash against the pinned Git root tree in the checker. A changed manifest cannot silently redefine the accepted snapshot.

The expected result is `PASS: 220 LibreKitchen files verified; 1,794,486 exact bytes.` An import update must deliberately select a new upstream commit, update the manifest and pinned constants, and review that change. Do not edit imported files to resolve active-website issues; make those changes in `apps/web`.

## What is preserved

| Imported area | Location relative to `platforms/librekitchen` | Treatment |
| --- | --- | --- |
| Recipe and operational backend | `app/`, `services/`, `scripts/` | Original service code, jobs and operational scripts remain intact. |
| Database history | `alembic/` | Existing migrations remain unchanged; no migration is applied by the import. |
| Schema packages and contract projections | `openfood_schemas/`, frontend `src/types/` | Original schemas, identifiers, versions and generated projections retain their provenance. |
| Original web application | `apps/commons-web/` | Preserved in full; the unified web application is maintained separately in `apps/web`. |
| Deployment definitions | `infra/`, Dockerfiles, Compose files | Retained as source for the separate LibreKitchen deployment. Inclusion does not provision infrastructure. |
| Workflow templates | `.github/workflows/` | Nested under the imported namespace. They are not top-level workflows for the KnownFood repository. |
| Tests, fixtures and documentation | Original paths | Retained as evidence of the source's behavior and assumptions. |

The original frontend was mounted at `/`. The active integration mounts its recipe catalog at `/recipes` and preserves `/dags`, `/diets`, `/ops` and `/reserve` URL families. Route groups in the active Next.js source do not change these public URLs. See [the active frontend README](../apps/web/README.md) for the complete route map and runtime configuration.

## Rights, identifiers and trust claims

The imported snapshot contains **no top-level LICENSE file**. A repository import therefore does not establish an open-source license, a public-domain dedication or a transfer of copyright. The owner must confirm the applicable software license, contributor authority and third-party terms before an additional distribution or licensing commitment. Existing notices, asset references and per-record licenses are preserved. The website makes no blanket license grant over the imported software or recipe records.

LibreKitchen's existing `lk:` identifiers, OpenFood contract names, versioned URIs, content hashes and signed payloads are retained. Renaming the public website does not authorize rewriting signed data or reassign ownership of the underlying contracts. The snapshot's README identifies its vendored OpenFood contracts at commit [`298f11fa7d2f649f49d7e424a0389291eefa87bd`](https://github.com/dusty-dequine/openfood-schemas/tree/298f11fa7d2f649f49d7e424a0389291eefa87bd); this reference is provenance, not a new license grant.

The proposed foundation and MagicMenu need explicit agreements for any contributed schemas, implementations or services. The user-facing distinction between shared recipe knowledge and proprietary application execution does not retroactively assign existing LibreKitchen code to either entity. Converting a recipe into nodes and edges does not remove source attribution, permissions or other source conditions.

The imported frontend README records its editorial image sources. Active `public/tomatoes.jpg` comes from the existing KnownFood deployment and retains its existing asset rights. Fonts and third-party packages retain their respective terms. Demonstration recipes, seed personas and example telemetry remain demonstrations: structural validation, a demonstration signature and a recorded kitchen trial establish different things.

### Demonstration fixture provenance

The original frontend's `src/lib/seed.json` is a 296,382-byte demonstration fixture with Git blob SHA `2627d70586e24ef6739e04f6fab100b4b55123cb`. The active frontend copy and immutable import contain the same bytes. A read-only provenance audit found the following evidence:

- The [original frontend README](../platforms/librekitchen/apps/commons-web/README.md#contracts-and-demo-evidence) explicitly describes the captured recipe, operational, reservation, telemetry and observation records as demonstration material, identifies illustrative additions, and describes the disposable Ed25519 **public** verification key.
- The [M2 recipe seed](../platforms/librekitchen/scripts/seed_m2.py), [M3 demonstration registry](../platforms/librekitchen/scripts/demo_m3.py) and [M4 operations seed](../platforms/librekitchen/scripts/seed_m4_ops.py) define fictional catalog inputs, synthetic nutrient profiles, code-authored supplier offers, demonstration lots and three example orders. Both original M4 registry offers exactly match their serialized counterparts in the fixture. The kitchen name, type, example location, equipment and location identifier match the code-authored topology.
- All 48 captured readings match the [telemetry simulator](../platforms/librekitchen/services/edge_bridge/simulator.py): six groups reproduce its eight-point temperature curve at five-second intervals. The captured observations use example order labels and contain no patient, subject, encounter or performer fields.
- The [demo verifier](../platforms/librekitchen/apps/commons-web/src/app/api/demo/v1/revisions/[id]/verify/route.ts) reads `signature.key` with `createPublicKey` as the public `x` coordinate of an Ed25519 JWK. The audited JSON has no `signing_key` field or private JWK `d` parameter. Local verification confirmed a public Ed25519 key object, a valid signature for the one signed demonstration recipe, and matching recomputed content hashes for all four recipes. API keys, passwords, scoped bearer tokens and private-key material were not identified in the fixture.
- The [demo client](../platforms/librekitchen/apps/commons-web/src/lib/demo.ts) imports this fixture for tab-local demonstration behavior and accepts only its named fixture tokens; personal tokens require the live service.

This audit establishes the fixture's documented demonstration purpose and independently checks significant generated components. The pristine snapshot does not include a complete export/capture generator, and the backend seed uses generated UUIDs and timestamps, so the audit does not claim a byte-for-byte regeneration of the entire export. It does not reclassify live operational data as public or alter the import's software and source-license boundaries.

## Deployment boundary

This integration combines source and navigation. It does not consolidate AWS accounts, databases, credentials, migrations or infrastructure state. The KnownFood API continues at `https://api.knownfood.org`; the LibreKitchen API and schema publication continue at `https://api.librekitchen.org` and `https://spec.librekitchen.org`.

The KnownFood deployment continues to build the active `apps/web` application with its established Lambda Web Adapter image. The imported LibreKitchen deployment and workflow definitions retain their original paths and assumptions; they are not executable instructions for deploying the combined site without a separate review and adaptation. In particular, do not copy their workflows into the repository's top-level `.github/workflows` merely to activate the import.

Future canonical-domain work, including certificate coverage, DNS ownership, staging, credential handling, streaming and old-domain transition, is described in [KNOWINGFOOD_FOUNDATION.md](KNOWINGFOOD_FOUNDATION.md). The original [KnownFood handoff](../HANDOFF.md) and [LibreKitchen README](../platforms/librekitchen/README.md) remain available for their respective services.
