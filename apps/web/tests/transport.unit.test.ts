import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { once } from "node:events";
import type { AddressInfo } from "node:net";
import { WebSocketServer } from "ws";
import { NextRequest } from "next/server";
import { GET as stream } from "../src/app/api/telemetry/[twinId]/route";
import { GET, POST } from "../src/app/api/platform/v1/[...path]/route";
import { backend, demoMode, kitchenUrl, websocketBase } from "../src/lib/server";
vi.mock("server-only", () => ({}));
const twin = "00000000-0000-4000-8000-000000000001",
  reservation = "00000000-0000-4000-8000-000000000002",
  approvedRevision = "00000000-0000-4000-8000-000000000003",
  site = "https://knowing.food";
const context = (path: string) => ({
  params: Promise.resolve({ path: path.split("/") }),
});
const offerRequest = () =>
  new NextRequest("http://127.0.0.1:8080/api/platform/v1/offers/search", {
    method: "POST",
    headers: {
      "content-type": "application/json",
      "x-api-key": "private-workspace-key",
      origin: site,
    },
    body: '{"ingredient_concept_uri":"kf:concept:pepitas","channel_type":"RETAIL_SINGLE_UNIT"}',
  });
beforeEach(() => {
  vi.stubEnv("SITE_URL", site);
  vi.stubEnv("KITCHEN_API_UPSTREAM_URL", undefined);
  vi.stubEnv("KITCHEN_WS_URL", undefined);
  vi.stubEnv("KNOWNFOOD_API_URL", undefined);
  vi.stubEnv("KNOWNFOOD_OFFERS_API_URL", undefined);
  vi.stubEnv("RESERVATION_PARTNERS_SECRET_ARN", undefined);
  vi.stubEnv("RESERVATION_PARTNERS_JSON", undefined);
});
afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});
it.each([
  ["native", "/v1/telemetry/stream/" + twin],
  ["apigateway", "/?twin_id=" + twin],
])("authenticates the %s socket with the handshake header and forwards readings", async (transport, expectedPath) => {
  vi.stubEnv("KITCHEN_WS_TRANSPORT", transport);
  const server = new WebSocketServer({ port: 0, host: "127.0.0.1" });
  await once(server, "listening");
  try {
    vi.stubEnv(
      "KITCHEN_WS_FALLBACK_URL",
      "ws://127.0.0.1:" + (server.address() as AddressInfo).port,
    );
    let header, path;
    server.on("connection", (ws, req) => {
      header = req.headers["x-api-key"];
      path = req.url;
      ws.send('{"sample":42}');
      ws.close();
    });
    const r = await stream(
      new Request("http://localhost/api/telemetry/" + twin, {
        headers: { "X-API-Key": "operator" },
      }),
      { params: Promise.resolve({ twinId: twin }) },
    );
    expect(await r.text()).toBe('{"sample":42}\n');
    expect(header).toBe("operator");
    expect(path).toBe(expectedPath);
  } finally {
    server.close();
  }
});
it("scopes guest handoff credentials to the configured twin, dish and resulting card", async () => {
  vi.stubEnv(
    "RESERVATION_PARTNERS_JSON",
    JSON.stringify({ [twin]: { apiKey: "partner-key", menu: [approvedRevision] } }),
  );
  const upstream = vi.fn(async () => Response.json({ id: reservation }));
  vi.stubGlobal("fetch", upstream);
  const submit = (dish: string) =>
    POST(
      new NextRequest(
        "http://site/api/platform/v1/reservations/persona-handoff",
        {
          method: "POST",
          headers: {
            "content-type": "application/json",
            origin: site,
            host: "lambda-origin.example",
          },
          body: JSON.stringify({
            twin_id: twin,
            dag_revision_id: dish,
            token: "scope",
          }),
        },
      ),
      context("reservations/persona-handoff"),
    );
  expect((await submit("other")).status).toBe(403);
  expect(upstream).not.toHaveBeenCalled();
  const result = await submit(approvedRevision);
  expect(upstream).toHaveBeenCalledWith(
    expect.stringContaining("/v1/kitchens/reservations/persona-handoff"),
    expect.objectContaining({
      headers: expect.objectContaining({ "X-API-Key": "partner-key" }),
    }),
  );
  const cookie = result.headers.get("set-cookie")!;
  expect(cookie).toContain("HttpOnly");
  expect(cookie).toContain("Secure");
  expect(cookie).toContain("SameSite=strict");
  expect(cookie).toContain("Path=/api/platform/v1/reservations/" + reservation);
  expect(cookie).not.toContain("partner-key");
  await GET(
    new NextRequest("http://site", {
      headers: { cookie: cookie.split(";")[0] },
    }),
    context("reservations/" + reservation + "/prep-card"),
  );
  expect(upstream).toHaveBeenLastCalledWith(
    expect.any(String),
    expect.objectContaining({ headers: { "X-API-Key": "partner-key" } }),
  );
  await GET(
    new NextRequest("http://site", {
      headers: { cookie: cookie.split(";")[0] },
    }),
    context("twins"),
  );
  expect(upstream).toHaveBeenLastCalledWith(
    expect.any(String),
    expect.objectContaining({ headers: {} }),
  );
});
it.each([undefined, ""])("reports an unconnected offer service without falling back to the product API (%s)", async (configured) => {
  vi.stubEnv("KNOWNFOOD_OFFERS_API_URL", configured);
  vi.stubEnv("KNOWNFOOD_API_URL", "https://runtime-products.example/v1");
  vi.stubEnv("NEXT_PUBLIC_KNOWNFOOD_API_URL", "https://build-products.example/v1");
  const upstream = vi.fn();
  vi.stubGlobal("fetch", upstream);
  const response = await POST(offerRequest(), context("offers/search"));
  expect(response.status).toBe(503);
  expect(response.headers.get("cache-control")).toBe("private, no-store");
  expect(await response.json()).toEqual({
    code: "SUPPLIER_OFFERS_NOT_CONNECTED",
    detail: "A supplier-offer service is not connected for this site. Current supplier quotes are unavailable.",
  });
  expect(upstream).not.toHaveBeenCalled();
});
it.each([
  ["https://offers.example", "https://offers.example/v1/offers/search"],
  ["https://offers.example/v1/", "https://offers.example/v1/offers/search"],
  ["https://offers.example/staging/v1", "https://offers.example/staging/v1/offers/search"],
])("uses the explicit offer service without forwarding the workspace key (%s)", async (configured, endpoint) => {
  const upstream = vi.fn(async () => Response.json({ results: [] }));
  vi.stubGlobal("fetch", upstream);
  vi.stubEnv("KNOWNFOOD_OFFERS_API_URL", configured);
  vi.stubEnv("KNOWNFOOD_API_URL", "https://runtime-products.example/v1");
  vi.stubEnv("NEXT_PUBLIC_KNOWNFOOD_API_URL", "https://build-products.example/v1");
  const response = await POST(offerRequest(), context("offers/search"));
  expect(upstream).toHaveBeenCalledWith(
    endpoint,
    expect.objectContaining({
      headers: { "Content-Type": "application/json" },
      method: "POST",
      body: '{"ingredient_concept_uri":"kf:concept:pepitas","channel_type":"RETAIL_SINGLE_UNIT"}',
      cache: "no-store",
      redirect: "error",
    }),
  );
  expect(response.status).toBe(200);
  expect(await response.json()).toEqual({ results: [] });
});
it.each([
  "not a URL",
  "http://offers.example",
  "https://user:secret@offers.example",
  "https://offers.example?token=secret",
  "https://offers.example#fragment",
])("rejects an invalid offer service connection without a request (%s)", async (configured) => {
  vi.stubEnv("KNOWNFOOD_OFFERS_API_URL", configured);
  const upstream = vi.fn();
  vi.stubGlobal("fetch", upstream);
  const response = await POST(offerRequest(), context("offers/search"));
  expect(response.status).toBe(503);
  expect(await response.json()).toMatchObject({
    code: "SUPPLIER_OFFERS_CONFIGURATION_INVALID",
  });
  expect(upstream).not.toHaveBeenCalled();
});
it.each([404, 500])("reports offer service failure without inventing an empty result (HTTP %s)", async (status) => {
  vi.stubEnv("KNOWNFOOD_OFFERS_API_URL", "https://offers.example");
  vi.stubGlobal("fetch", vi.fn(async () => Response.json({ detail: "Not Found" }, { status })));
  const response = await POST(offerRequest(), context("offers/search"));
  expect(response.status).toBe(503);
  expect(await response.json()).toEqual({
    code: "SUPPLIER_OFFERS_UNAVAILABLE",
    detail: "Supplier-offer search is unavailable. No current supplier quotes could be retrieved.",
  });
});
it("reports an incompatible offer response instead of interpreting it as no matches", async () => {
  vi.stubEnv("KNOWNFOOD_OFFERS_API_URL", "https://offers.example");
  vi.stubGlobal("fetch", vi.fn(async () => Response.json({ items: [] })));
  const response = await POST(offerRequest(), context("offers/search"));
  expect(response.status).toBe(503);
  expect(await response.json()).toMatchObject({ code: "SUPPLIER_OFFERS_UNAVAILABLE" });
});
it("reports an unreachable offer service without exposing the connection error", async () => {
  vi.stubEnv("KNOWNFOOD_OFFERS_API_URL", "https://offers.example");
  vi.stubGlobal("fetch", vi.fn(async () => { throw new Error("private connection details"); }));
  const response = await POST(offerRequest(), context("offers/search"));
  expect(response.status).toBe(503);
  expect(await response.json()).toEqual({
    code: "SUPPLIER_OFFERS_UNAVAILABLE",
    detail: "Supplier-offer search is unavailable. No current supplier quotes could be retrieved.",
  });
});
it("uses runtime kitchen service origins before build-time public fallbacks", () => {
  vi.stubEnv("KITCHEN_API_UPSTREAM_URL", "https://runtime-libre.example/v1/");
  vi.stubEnv("NEXT_PUBLIC_API_URL", "https://build-libre.example");
  vi.stubEnv("KITCHEN_WS_URL", "wss://runtime-socket.example/staging/");
  vi.stubEnv("KITCHEN_WS_FALLBACK_URL", "wss://build-socket.example");
  expect(backend()).toBe("https://runtime-libre.example");
  expect(websocketBase()).toBe("wss://runtime-socket.example/staging");
  vi.stubEnv("KITCHEN_API_UPSTREAM_URL", undefined);
  vi.stubEnv("KITCHEN_WS_URL", undefined);
  expect(backend()).toBe("https://build-libre.example");
  expect(websocketBase()).toBe("wss://build-socket.example");
  vi.stubEnv("KITCHEN_WS_FALLBACK_URL", undefined);
  expect(websocketBase()).toBe("wss://build-libre.example");
});
it.each([
  "https://attacker.example",
  "http://knowing.food",
  "https://knowing.food:444",
  "https://knowing.food.attacker.example",
  "https://knowing.food/path",
  "https://user@knowing.food",
  "null",
  "not a URL",
  undefined,
])("rejects untrusted browser Origin %s even with spoofed host headers", async (origin) => {
  const upstream = vi.fn();
  vi.stubGlobal("fetch", upstream);
  const result = await POST(
    new NextRequest("http://127.0.0.1:8080/api/platform/v1/personas", {
      method: "POST",
      headers: {
        "content-type": "application/json",
        host: "attacker.example",
        "x-forwarded-host": "attacker.example",
        "x-forwarded-proto": "https",
        ...(origin === undefined ? {} : { origin }),
      },
      body: "{}",
    }),
    context("personas"),
  );
  expect(result.status).toBe(403);
  expect(upstream).not.toHaveBeenCalled();
});
it("accepts the configured public origin when CloudFront supplies a different origin host", async () => {
  vi.stubEnv("NODE_ENV", "production");
  const upstream = vi.fn(async () => Response.json({ id: "persona" }));
  vi.stubGlobal("fetch", upstream);
  const result = await POST(
    new NextRequest("http://127.0.0.1:8080/api/platform/v1/personas", {
      method: "POST",
      headers: {
        "content-type": "application/json",
        origin: site,
        host: "private.lambda-url.example",
        "x-forwarded-host": "not-the-public-site.example",
      },
      body: "{}",
    }),
    context("personas"),
  );
  expect(result.status).toBe(200);
  expect(upstream).toHaveBeenCalledOnce();
});
it.each([
  ["development", "http://localhost:3000", undefined, 200],
  ["development", "http://127.0.0.1:3000", undefined, 200],
  ["development", "http://[::1]:3000", undefined, 200],
  ["development", "https://unconfigured.example", undefined, 403],
  ["development", "http://localhost:3000", "invalid", 403],
  ["production", "http://localhost:3000", undefined, 403],
])("limits missing SITE_URL fallback to local development (%s, %s)", async (mode, origin, configured, status) => {
  vi.stubEnv("NODE_ENV", mode);
  vi.stubEnv("SITE_URL", configured);
  const upstream = vi.fn(async () => Response.json({ id: "persona" }));
  vi.stubGlobal("fetch", upstream);
  const result = await POST(
    new NextRequest(origin + "/api/platform/v1/personas", {
      method: "POST",
      headers: { "content-type": "application/json", origin },
      body: "{}",
    }),
    context("personas"),
  );
  expect(result.status).toBe(status);
  expect(upstream).toHaveBeenCalledTimes(status === 200 ? 1 : 0);
});

it("uses public gateway namespaces and preserves native routes for private upstreams", () => {
  vi.stubEnv("NEXT_PUBLIC_API_URL", "https://public.example");
  expect(kitchenUrl("dags?q=citrus")).toBe("https://public.example/v1/recipes?q=citrus");
  expect(kitchenUrl("diets/check-conflicts")).toBe("https://public.example/v1/diets/check-conflicts");
  expect(kitchenUrl("twins")).toBe("https://public.example/v1/kitchens/twins");
  vi.stubEnv("KITCHEN_API_UPSTREAM_URL", "https://private.example/v1/");
  expect(kitchenUrl("dags?q=citrus")).toBe("https://private.example/v1/dags?q=citrus");
});

it("requires explicit demo mode in production even when upstreams are unavailable", async () => {
  vi.stubEnv("NODE_ENV", "production");
  vi.stubEnv("NEXT_PUBLIC_MOCK_MODE", undefined);
  const fetch = vi.fn();
  vi.stubGlobal("fetch", fetch);
  expect(await demoMode()).toBe(false);
  vi.stubEnv("NEXT_PUBLIC_MOCK_MODE", "true");
  expect(await demoMode()).toBe(true);
  expect(fetch).not.toHaveBeenCalled();
});
