import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { once } from "node:events";
import type { AddressInfo } from "node:net";
import { WebSocketServer } from "ws";
import { NextRequest } from "next/server";
import { GET as stream } from "../src/app/api/telemetry/[twinId]/route";
import { GET, POST } from "../src/app/api/platform/v1/[...path]/route";
import { backend, websocketBase } from "../src/lib/server";
const twin = "00000000-0000-4000-8000-000000000001",
  reservation = "00000000-0000-4000-8000-000000000002",
  site = "https://knowingfood.org";
const context = (path: string) => ({
  params: Promise.resolve({ path: path.split("/") }),
});
beforeEach(() => {
  vi.stubEnv("SITE_URL", site);
  vi.stubEnv("LIBREKITCHEN_API_URL", undefined);
  vi.stubEnv("LIBREKITCHEN_WS_URL", undefined);
  vi.stubEnv("KNOWNFOOD_API_URL", undefined);
});
afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});
it.each([
  ["native", "/v1/telemetry/stream/" + twin],
  ["apigateway", "/?twin_id=" + twin],
])("authenticates the %s socket with the handshake header and forwards readings", async (transport, expectedPath) => {
  vi.stubEnv("LIBREKITCHEN_WS_TRANSPORT", transport);
  const server = new WebSocketServer({ port: 0, host: "127.0.0.1" });
  await once(server, "listening");
  try {
    vi.stubEnv(
      "NEXT_PUBLIC_LIBREKITCHEN_WS_URL",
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
    JSON.stringify({ [twin]: { apiKey: "partner-key", menu: ["approved"] } }),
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
  const result = await submit("approved");
  expect(upstream).toHaveBeenCalledWith(
    expect.stringContaining("/v1/reservations/persona-handoff"),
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
it("keeps KnownFood offer search public even with a workspace key", async () => {
  const upstream = vi.fn(async () => Response.json({ results: [] }));
  vi.stubGlobal("fetch", upstream);
  vi.stubEnv("NEXT_PUBLIC_KNOWNFOOD_API_URL", "https://knownfood.example/v1");
  await POST(
    new NextRequest("http://site", {
      method: "POST",
      headers: {
        "content-type": "application/json",
        "x-api-key": "private",
        origin: site,
      },
      body: '{"ingredient_concept_uri":"kf:concept:pepitas","channel_type":"RETAIL_SINGLE_UNIT"}',
    }),
    context("offers/search"),
  );
  expect(upstream).toHaveBeenCalledWith(
    "https://knownfood.example/v1/offers/search",
    expect.objectContaining({
      headers: { "Content-Type": "application/json" },
    }),
  );
});
it("uses runtime service origins before build-time public fallbacks", async () => {
  vi.stubEnv("LIBREKITCHEN_API_URL", "https://runtime-libre.example/v1/");
  vi.stubEnv("NEXT_PUBLIC_LIBREKITCHEN_API_URL", "https://build-libre.example");
  vi.stubEnv("LIBREKITCHEN_WS_URL", "wss://runtime-socket.example/staging/");
  vi.stubEnv("NEXT_PUBLIC_LIBREKITCHEN_WS_URL", "wss://build-socket.example");
  vi.stubEnv("KNOWNFOOD_API_URL", "https://runtime-food.example/v1/");
  vi.stubEnv("NEXT_PUBLIC_KNOWNFOOD_API_URL", "https://build-food.example");
  expect(backend()).toBe("https://runtime-libre.example");
  expect(websocketBase()).toBe("wss://runtime-socket.example/staging");
  const upstream = vi.fn(async () => Response.json({ results: [] }));
  vi.stubGlobal("fetch", upstream);
  await POST(
    new NextRequest("http://127.0.0.1:8080/api/platform/v1/offers/search", {
      method: "POST",
      headers: { "content-type": "application/json", origin: site },
      body: "{}",
    }),
    context("offers/search"),
  );
  expect(upstream).toHaveBeenCalledWith(
    "https://runtime-food.example/v1/offers/search",
    expect.any(Object),
  );
  vi.stubEnv("LIBREKITCHEN_API_URL", undefined);
  vi.stubEnv("LIBREKITCHEN_WS_URL", undefined);
  expect(backend()).toBe("https://build-libre.example");
  expect(websocketBase()).toBe("wss://build-socket.example");
  vi.stubEnv("NEXT_PUBLIC_LIBREKITCHEN_WS_URL", undefined);
  expect(websocketBase()).toBe("wss://build-libre.example");
});
it.each([
  "https://attacker.example",
  "http://knowingfood.org",
  "https://knowingfood.org:444",
  "https://knowingfood.org.attacker.example",
  "https://knowingfood.org/path",
  "https://user@knowingfood.org",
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
