import { afterEach, expect, it, vi } from "vitest";
import { once } from "node:events";
import type { AddressInfo } from "node:net";
import { WebSocketServer } from "ws";
import { NextRequest } from "next/server";
import { GET as stream } from "../src/app/api/telemetry/[twinId]/route";
import { GET, POST } from "../src/app/api/platform/v1/[...path]/route";
const twin = "00000000-0000-4000-8000-000000000001",
  reservation = "00000000-0000-4000-8000-000000000002";
const context = (path: string) => ({
  params: Promise.resolve({ path: path.split("/") }),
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
          headers: { "content-type": "application/json" },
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
      headers: { "content-type": "application/json", "x-api-key": "private" },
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
