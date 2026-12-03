import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";

vi.mock("server-only", () => ({}));
const aws = vi.hoisted(() => ({ send: vi.fn(), construct: vi.fn(), destroy: vi.fn() }));
vi.mock("@aws-sdk/client-secrets-manager", () => ({
  SecretsManagerClient: class {
    constructor(config: unknown) { aws.construct(config); }
    send = aws.send;
    destroy = aws.destroy;
  },
  GetSecretValueCommand: class {
    constructor(public input: unknown) {}
  },
}));

// All IDs, ARNs and credentials here are synthetic test fixtures.
const twin = "d0000000-0000-4000-8000-000000000001";
const revision = "d0000000-0000-4000-8000-000000000002";
const reservation = "d0000000-0000-4000-8000-000000000003";
const otherTwin = "d0000000-0000-4000-8000-000000000004";
const arn = "arn:aws:secretsmanager:us-east-1:111111111111:secret:reservation-fixture-AbCd12";
const fakeKey = "test-only-partner-key";
const entry = (key = fakeKey) => ({ apiKey: key, menu: [revision], name: "Test fixture restaurant" });
const configuration = (key = fakeKey) => JSON.stringify({ [twin]: entry(key) });
const load = () => import("../src/lib/reservation-partners");

beforeEach(() => {
  vi.resetModules();
  aws.send.mockReset();
  aws.construct.mockReset();
  aws.destroy.mockReset();
  vi.stubEnv("RESERVATION_PARTNERS_SECRET_ARN", undefined);
  vi.stubEnv("RESERVATION_PARTNERS_JSON", undefined);
  vi.stubEnv("SITE_URL", "https://knowingfood.org");
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

it("keeps guest handoff disabled without configuration and makes no AWS request", async () => {
  const { reservationPartner } = await load();
  expect(await reservationPartner(twin)).toBeUndefined();
  expect(await reservationPartner("kitchen")).toBeUndefined();
  expect(aws.construct).not.toHaveBeenCalled();
  expect(aws.send).not.toHaveBeenCalled();
});

it("retains explicit local JSON and returns only the requested partner", async () => {
  vi.stubEnv("RESERVATION_PARTNERS_JSON", configuration());
  const { reservationPartner } = await load();
  expect(await reservationPartner(twin.toUpperCase())).toEqual(entry());
  expect(await reservationPartner(otherTwin)).toBeUndefined();
  expect(aws.send).not.toHaveBeenCalled();
});

it.each([
  ["malformed JSON", "not-json:test-only-marker"],
  ["null map", "null"],
  ["array map", "[]"],
  ["invalid twin", JSON.stringify({ invalid: entry() })],
  ["missing key", JSON.stringify({ [twin]: { menu: [revision] } })],
  ["header injection", JSON.stringify({ [twin]: { ...entry(), apiKey: "fake\r\ninjected" } })],
  ["non-array menu", JSON.stringify({ [twin]: { ...entry(), menu: revision } })],
  ["non-UUID menu", JSON.stringify({ [twin]: { ...entry(), menu: ["unapproved"] } })],
  ["invalid public name", JSON.stringify({ [twin]: { ...entry(), name: 42 } })],
  ["oversized payload", " ".repeat(65_537)],
])("rejects %s without parser diagnostics or partial authorization", async (_, value) => {
  vi.stubEnv("RESERVATION_PARTNERS_JSON", value);
  const { reservationPartner } = await load();
  await expect(reservationPartner(twin)).rejects.toMatchObject({
    code: "RESERVATION_PARTNERS_INVALID_CONFIGURATION",
    message: "Guest reservation configuration is unavailable.",
  });
  expect(aws.send).not.toHaveBeenCalled();
});

it("prefers the configured secret, reads AWSCURRENT and uses runtime IAM", async () => {
  vi.stubEnv("RESERVATION_PARTNERS_SECRET_ARN", arn);
  vi.stubEnv("RESERVATION_PARTNERS_JSON", "deliberately invalid ignored local value");
  aws.send.mockResolvedValue({ SecretString: configuration() });
  const { reservationPartner } = await load();
  expect(await reservationPartner(twin)).toEqual(entry());
  expect(aws.construct).toHaveBeenCalledWith({ region: "us-east-1", maxAttempts: 2 });
  expect(aws.send).toHaveBeenCalledWith(
    expect.objectContaining({ input: { SecretId: arn, VersionStage: "AWSCURRENT" } }),
    expect.objectContaining({ abortSignal: expect.any(AbortSignal) }),
  );
});

it("rejects an invalid configured ARN before creating an AWS client or using local JSON", async () => {
  vi.stubEnv("RESERVATION_PARTNERS_SECRET_ARN", "https://untrusted.invalid/secret");
  vi.stubEnv("RESERVATION_PARTNERS_JSON", configuration());
  const { reservationPartner } = await load();
  await expect(reservationPartner(twin)).rejects.toMatchObject({ code: "RESERVATION_PARTNERS_INVALID_CONFIGURATION" });
  expect(aws.construct).not.toHaveBeenCalled();
});

it("sanitizes AWS failure and does not fall back to local credentials", async () => {
  vi.stubEnv("RESERVATION_PARTNERS_SECRET_ARN", arn);
  vi.stubEnv("RESERVATION_PARTNERS_JSON", configuration("test-only-stale-local-key"));
  aws.send.mockRejectedValue(new Error(`Access denied: ${arn}; ${fakeKey}`));
  const { reservationPartner } = await load();
  const error = await reservationPartner(twin).catch((failure: unknown) => failure);
  expect(error).toMatchObject({ code: "RESERVATION_PARTNERS_UNAVAILABLE", message: "Guest reservation configuration is unavailable." });
  expect(error).not.toHaveProperty("cause");
  expect(String(error)).not.toContain(arn);
  expect(String(error)).not.toContain(fakeKey);
});

it.each([
  { SecretString: "{malformed:test-only-marker" },
  { SecretBinary: new Uint8Array([1, 2, 3]) },
  {},
])("rejects a malformed or missing JSON SecretString", async (response) => {
  vi.stubEnv("RESERVATION_PARTNERS_SECRET_ARN", arn);
  aws.send.mockResolvedValue(response);
  const { reservationPartner } = await load();
  await expect(reservationPartner(twin)).rejects.toMatchObject({ code: "RESERVATION_PARTNERS_INVALID_CONFIGURATION" });
});

it("shares concurrent reads and prevents callers from changing cached authorization", async () => {
  vi.stubEnv("RESERVATION_PARTNERS_SECRET_ARN", arn);
  let finish!: (value: { SecretString: string }) => void;
  aws.send.mockImplementation(() => new Promise((resolve) => { finish = resolve; }));
  const { reservationPartner } = await load();
  const first = reservationPartner(twin);
  const second = reservationPartner(twin);
  expect(aws.send).toHaveBeenCalledTimes(1);
  finish({ SecretString: configuration() });
  const [a, b] = await Promise.all([first, second]);
  expect(a).toEqual(entry());
  expect(b).toEqual(entry());
  a!.menu.length = 0;
  a!.apiKey = "test-only-mutated-key";
  expect(await reservationPartner(twin)).toEqual(entry());
  expect(aws.send).toHaveBeenCalledTimes(1);
});

it("refreshes AWSCURRENT after the 60-second cache lifetime", async () => {
  vi.useFakeTimers();
  vi.setSystemTime(new Date("2026-12-03T00:00:00Z"));
  vi.stubEnv("RESERVATION_PARTNERS_SECRET_ARN", arn);
  aws.send.mockResolvedValueOnce({ SecretString: configuration() })
    .mockResolvedValueOnce({ SecretString: configuration("test-only-rotated-key") });
  const { reservationPartner } = await load();
  expect((await reservationPartner(twin))?.apiKey).toBe(fakeKey);
  vi.advanceTimersByTime(59_999);
  expect((await reservationPartner(twin))?.apiKey).toBe(fakeKey);
  expect(aws.send).toHaveBeenCalledTimes(1);
  vi.advanceTimersByTime(1);
  expect((await reservationPartner(twin))?.apiKey).toBe("test-only-rotated-key");
  expect(aws.send).toHaveBeenCalledTimes(2);
});

it("never serves an expired value after refresh failure and permits a later retry", async () => {
  vi.useFakeTimers();
  vi.setSystemTime(new Date("2026-12-03T00:00:00Z"));
  vi.stubEnv("RESERVATION_PARTNERS_SECRET_ARN", arn);
  aws.send.mockResolvedValueOnce({ SecretString: configuration() })
    .mockRejectedValueOnce(new Error("Synthetic service failure"))
    .mockResolvedValueOnce({ SecretString: configuration("test-only-recovered-key") });
  const { reservationPartner } = await load();
  await reservationPartner(twin);
  vi.advanceTimersByTime(60_000);
  await expect(reservationPartner(twin)).rejects.toMatchObject({ code: "RESERVATION_PARTNERS_UNAVAILABLE" });
  expect((await reservationPartner(twin))?.apiKey).toBe("test-only-recovered-key");
  expect(aws.send).toHaveBeenCalledTimes(3);
});

it("does not reuse a cached value when the configured ARN changes", async () => {
  vi.stubEnv("RESERVATION_PARTNERS_SECRET_ARN", arn);
  aws.send.mockResolvedValueOnce({ SecretString: configuration() })
    .mockResolvedValueOnce({ SecretString: configuration("test-only-other-secret-key") });
  const { reservationPartner } = await load();
  await reservationPartner(twin);
  vi.stubEnv("RESERVATION_PARTNERS_SECRET_ARN", arn.replace("AbCd12", "EfGh34"));
  expect((await reservationPartner(twin))?.apiKey).toBe("test-only-other-secret-key");
  expect(aws.send).toHaveBeenCalledTimes(2);
});

it("verifies card tickets asynchronously and stops accepting the prior key after rotation", async () => {
  vi.useFakeTimers();
  vi.setSystemTime(new Date("2026-12-03T00:00:00Z"));
  vi.stubEnv("RESERVATION_PARTNERS_SECRET_ARN", arn);
  aws.send.mockResolvedValueOnce({ SecretString: configuration() })
    .mockResolvedValueOnce({ SecretString: configuration("test-only-rotated-key") });
  const { cardTicket, ticketKey } = await import("../src/lib/server");
  expect(await ticketKey("invalid", reservation)).toBeUndefined();
  expect(aws.send).not.toHaveBeenCalled();
  const expires = Date.now() + 86_400_000;
  const cookie = [twin, expires, cardTicket(fakeKey, twin, reservation, expires)].join(".");
  expect(await ticketKey(cookie, reservation)).toBe(fakeKey);
  expect(await ticketKey(cookie, otherTwin)).toBeUndefined();
  vi.advanceTimersByTime(60_000);
  expect(await ticketKey(cookie, reservation)).toBeUndefined();
  const rotated = [twin, expires, cardTicket("test-only-rotated-key", twin, reservation, expires)].join(".");
  expect(await ticketKey(rotated, reservation)).toBe("test-only-rotated-key");
});

const handoffRequest = () => new NextRequest("https://knowingfood.org/api/platform/v1/reservations/persona-handoff", {
  method: "POST",
  headers: { "Content-Type": "application/json", Origin: "https://knowingfood.org" },
  body: JSON.stringify({ twin_id: twin, dag_revision_id: revision, token: "test-only-scoped-token" }),
});
const handoffContext = () => ({ params: Promise.resolve({ path: ["reservations", "persona-handoff"] }) });

it("uses the secret-backed partner for an approved guest handoff without exposing its key", async () => {
  vi.stubEnv("RESERVATION_PARTNERS_SECRET_ARN", arn);
  aws.send.mockResolvedValue({ SecretString: configuration() });
  const upstream = vi.fn(async () => Response.json({ id: reservation }));
  vi.stubGlobal("fetch", upstream);
  const { POST } = await import("../src/app/api/platform/v1/[...path]/route");
  const response = await POST(handoffRequest(), handoffContext());
  expect(response.status).toBe(200);
  expect(upstream).toHaveBeenCalledWith(expect.any(String), expect.objectContaining({
    headers: { "Content-Type": "application/json", "X-API-Key": fakeKey },
  }));
  expect(await response.text()).not.toContain(fakeKey);
  expect(response.headers.get("set-cookie")).not.toContain(fakeKey);
});

it.each([
  ["invalid", "RESERVATION_PARTNERS_INVALID_CONFIGURATION"],
  ["upstream", "RESERVATION_PARTNERS_UNAVAILABLE"],
])("returns a sanitized structured 503 for %s partner configuration", async (failure, code) => {
  vi.stubEnv("RESERVATION_PARTNERS_SECRET_ARN", arn);
  if (failure === "invalid") aws.send.mockResolvedValue({ SecretString: fakeKey });
  else aws.send.mockRejectedValue(new Error(`${arn}; ${fakeKey}`));
  const upstream = vi.fn();
  vi.stubGlobal("fetch", upstream);
  const { POST } = await import("../src/app/api/platform/v1/[...path]/route");
  const response = await POST(handoffRequest(), handoffContext());
  expect(response.status).toBe(503);
  expect(await response.json()).toEqual({ code, detail: "Guest reservation configuration is unavailable." });
  expect(response.headers.get("cache-control")).toBe("private, no-store");
  expect(upstream).not.toHaveBeenCalled();
});
