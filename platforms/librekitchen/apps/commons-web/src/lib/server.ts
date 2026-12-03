import { createHmac, timingSafeEqual } from "node:crypto";
export const environment = (name: string) => process.env[name];
export function backend() {
  return (
    environment("NEXT_PUBLIC_LIBREKITCHEN_API_URL") ||
    "https://api.librekitchen.org"
  )
    .replace(/\/$/, "")
    .replace(/\/v1$/, "");
}
export function websocketBase() {
  return (
    environment("NEXT_PUBLIC_LIBREKITCHEN_WS_URL") ||
    backend().replace(/^http/, "ws")
  )
    .replace(/\/$/, "")
    .replace(/\/v1$/, "");
}
export async function demoMode() {
  const flag = environment("NEXT_PUBLIC_MOCK_MODE");
  if (flag === "true") return true;
  if (flag === "false") return false;
  try {
    const r = await fetch(backend() + "/v1/dags?limit=1", {
      signal: AbortSignal.timeout(2200),
      cache: "no-store",
    });
    if (!r.ok) return r.status === 404 || r.status >= 500;
    return !Array.isArray((await r.json()).items);
  } catch {
    return true;
  }
}
type Partner = { apiKey: string; menu: string[]; name?: string };
export function partner(twin: string): Partner | undefined {
  const partners: Record<string, Partner> = JSON.parse(
    process.env.RESERVATION_PARTNERS_JSON || "{}",
  );
  return Object.hasOwn(partners, twin) ? partners[twin] : undefined;
}
export function cardTicket(
  key: string,
  twin: string,
  id: string,
  expiry: number,
) {
  return createHmac("sha256", key)
    .update(JSON.stringify(["prep-card", twin, id, expiry]))
    .digest("hex");
}
export function ticketKey(cookie: string, id: string) {
  const [twin, end, signature] = cookie.split(".");
  const p = partner(twin),
    exp = Number(end);
  if (
    !p ||
    !Number.isSafeInteger(exp) ||
    Date.now() >= exp ||
    !signature ||
    !/^[a-f0-9]{64}$/.test(signature)
  )
    return;
  if (
    timingSafeEqual(
      Buffer.from(signature),
      Buffer.from(cardTicket(p.apiKey, twin, id, exp)),
    )
  )
    return p.apiKey;
}
