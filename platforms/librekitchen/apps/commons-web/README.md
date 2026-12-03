# LibreKitchen Commons

The Next.js 16 application for librekitchen.org runs on Node 22 and pnpm 10.34.9. Install with `pnpm install --frozen-lockfile`. Start a seeded workspace with `NEXT_PUBLIC_MOCK_MODE=true pnpm dev`.

## Runtime configuration

| Environment variable | Purpose |
| --- | --- |
| NEXT_PUBLIC_LIBREKITCHEN_API_URL | FastAPI origin, optionally including /v1. Defaults to https://api.librekitchen.org. |
| NEXT_PUBLIC_LIBREKITCHEN_WS_URL | WebSocket origin, optionally including /v1. Defaults to the API origin with ws or wss. |
| NEXT_PUBLIC_KNOWNFOOD_API_URL | KnownFood origin for public offer search. Defaults to https://api.knownfood.org. |
| NEXT_PUBLIC_MOCK_MODE | Set true for isolated fixtures or false for live-only traffic. When unset, the server checks the public DAG catalog and opens a labeled demo if it cannot reach the service or receives a 5xx. |
| RESERVATION_PARTNERS_JSON | Server-only JSON object keyed by twin UUID. Each entry contains a restaurant apiKey, a menu array of allowed revision UUIDs and an optional name. Inject from the deployment secret store. |

Open `/ops/twins/<twin-uuid>?run_id=<run-uuid>` for an existing run. Enter the operator key in **Live commons**. It stays in memory. The same-origin telemetry relay opens the backend WebSocket with the required X-API-Key handshake header, then streams its messages to the browser. The browser reconnects after interruptions. Core hold time uses a single probe and node. Compliance and promotion come from persisted backend evidence.

Partners place `/reserve/<twin-uuid>` in their confirmation emails. Guests provide a scoped token, select one approved dish per handoff and choose the guest/restaurant tariff. The server uses the restaurant key only for its configured menu and the resulting card. A short-lived, card-specific HttpOnly cookie permits reload and printing. Keep the kitchen hostname behind HTTPS and preserve the Host header when forwarding requests.

## Contracts and demo evidence

The generated TypeScript under `src/types/openfood` comes verbatim from `packages/ts/openfood-schemas/src` at OpenFood commit `298f11fa7d2f649f49d7e424a0389291eefa87bd`. FastAPI projections in `src/types/api.ts` follow platform commit `99100c0`. No sibling checkout or external code generator is needed for builds.

The demo captures M2 recipes, M3 diet and substitution compiler outputs, M4 topology, isolated per-persona reservation cards, normalized sensor readings, HACCP and receiving assertions, and R4 Observations. The pepita fork, community ratings, sample offers, Strict Keto conflict and second courier stop are illustrative. The demo verifier checks a disposable Ed25519 public key and recomputes the content hash. Demo changes are tab-local. A personal token can be evaluated in a live workspace. Real compilation or reservation failures are surfaced directly.

The catalog sends search, trust and strict free-from filters to FastAPI. Diet filters compare published per-meal nutrient bounds. Texture filters require a declared serving level. Missing safety data cannot satisfy a filter. The current backend supports selection by semantic version and run UUID. It does not publish version histories or a run index.

## Verification and container

Run `pnpm typecheck && pnpm lint && pnpm test:unit && pnpm build`, then `pnpm exec playwright install chromium` and `NEXT_PUBLIC_MOCK_MODE=true pnpm test:e2e`. The Playwright suite starts the production server. Set PLAYWRIGHT_CHROMIUM_EXECUTABLE to use an existing Chrome binary.

From this directory run `docker build --platform linux/arm64 -t librekitchen-web .`. The non-root standalone image listens on port 3000 and serves `/api/health`. Use a load balancer with streaming responses enabled for telemetry.

Editorial food photographs are bundled from Unsplash image IDs photo-1512621776951-a57141f2eefd, photo-1547592180-85f173990554, photo-1473093295043-cdd812d0e601, and photo-1547514701-42782101795e. Fonts and icons are bundled locally.
