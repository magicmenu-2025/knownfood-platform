import { createHash } from "node:crypto";
import { afterEach, expect, it, vi } from "vitest";
import { request } from "../src/lib/api-client";

afterEach(() => vi.unstubAllGlobals());

it.each([
  { name: "Crème brûlée 🥕", servings: 2 },
  { nested: ["line\nbreak", { preserved: "012345678905" }] },
  null,
])("hashes the exact UTF-8 JSON sent by a real POST", async (body) => {
  const upstream = vi.fn<typeof fetch>().mockResolvedValue(Response.json({ ok: true }));
  vi.stubGlobal("fetch", upstream);
  await request({ demo: false, apiKey: "workspace-test-key" }, "personas", body);
  const [url, init] = upstream.mock.calls[0];
  const raw = JSON.stringify(body),
    headers = new Headers(init?.headers);
  expect(url).toBe("/api/platform/v1/personas");
  expect(init).toMatchObject({
    method: "POST",
    body: raw,
    credentials: "same-origin",
  });
  expect(headers.get("x-amz-content-sha256")).toBe(
    createHash("sha256").update(raw, "utf8").digest("hex"),
  );
  expect(headers.get("content-type")).toBe("application/json");
  expect(headers.get("x-api-key")).toBe("workspace-test-key");
});

it("serializes a request once even when toJSON changes on every call", async () => {
  const upstream = vi.fn<typeof fetch>().mockResolvedValue(Response.json({ ok: true }));
  vi.stubGlobal("fetch", upstream);
  let version = 0;
  const body = { toJSON: () => ({ version: ++version }) };
  await request({ demo: false, apiKey: "" }, "personas", body);
  const init = upstream.mock.calls[0][1];
  expect(version).toBe(1);
  expect(init?.body).toBe('{"version":1}');
  expect(new Headers(init?.headers).get("x-amz-content-sha256")).toBe(
    createHash("sha256").update('{"version":1}').digest("hex"),
  );
});

it("keeps GET requests bodyless and forwards cancellation", async () => {
  const upstream = vi.fn<typeof fetch>().mockResolvedValue(Response.json({ items: [] }));
  vi.stubGlobal("fetch", upstream);
  const controller = new AbortController();
  await request({ demo: false, apiKey: "" }, "dags", undefined, controller.signal);
  const init = upstream.mock.calls[0][1];
  expect(init?.method).toBe("GET");
  expect(init?.body).toBeUndefined();
  expect(init?.signal).toBe(controller.signal);
  expect(new Headers(init?.headers).has("x-amz-content-sha256")).toBe(false);
});

it("rejects a non-JSON body before sending a request", async () => {
  const upstream = vi.fn();
  vi.stubGlobal("fetch", upstream);
  await expect(
    request({ demo: false, apiKey: "" }, "personas", Symbol("invalid")),
  ).rejects.toThrow("Request body must be JSON serializable");
  expect(upstream).not.toHaveBeenCalled();
});

it("surfaces an unconnected offer service message to the preview instead of empty offers", async () => {
  const detail = "A supplier-offer service is not connected for this site. Current supplier quotes are unavailable.";
  vi.stubGlobal("fetch", vi.fn(async () => Response.json(
    { code: "SUPPLIER_OFFERS_NOT_CONNECTED", detail },
    { status: 503 },
  )));
  await expect(
    request({ demo: false, apiKey: "" }, "offers/search", {
      ingredient_concept_uri: "kf:concept:pepitas",
      channel_type: "RETAIL_SINGLE_UNIT",
    }),
  ).rejects.toThrow(detail);
});
