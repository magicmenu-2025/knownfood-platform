import { API_ORIGIN } from "./site";
import { createHmac, timingSafeEqual } from "node:crypto";
import { reservationPartner } from "./reservation-partners";
export { ReservationPartnersError } from "./reservation-partners";
export const environment = (name: string) => process.env[name];
const loopbackHosts = ["localhost", "127.0.0.1", "[::1]"];
export function backend() {
  return (
    environment("KITCHEN_API_UPSTREAM_URL") ||
    environment("NEXT_PUBLIC_API_URL") || API_ORIGIN
  )
    .replace(/\/$/, "")
    .replace(/\/v1$/, "");
}
// The pre-cutover service exposes its original route names. The public gateway
// groups recipe and execution operations while retaining the diet namespace.
export function kitchenUrl(path: string) {
  let route = path;
  if (!environment("KITCHEN_API_UPSTREAM_URL")) {
    const resource = path.split(/[/?]/, 1)[0];
    if (resource === "dags") route = path.replace(/^dags/, "recipes");
    else if (resource === "diets") route = path;
    else if (["revisions", "pull-requests"].includes(resource)) route = "recipes/" + path;
    else route = "kitchens/" + path;
  }
  return backend() + "/v1/" + route;
}
export function websocketBase() {
  return (
    environment("KITCHEN_WS_URL") ||
    environment("KITCHEN_WS_FALLBACK_URL") ||
    backend().replace(/^http/, "ws")
  )
    .replace(/\/$/, "")
    .replace(/\/v1$/, "");
}
function httpUrl(value: string) {
  try {
    const url = new URL(value);
    if (
      !["https:", "http:"].includes(url.protocol) ||
      url.username ||
      url.password
    )
      return;
    return url;
  } catch {
    return;
  }
}
// CloudFront replaces Host before reaching the Lambda URL. Only deployment
// configuration can identify the public origin; forwarded headers are untrusted.
export function trustedSiteOrigin(request: Request) {
  const configured = (environment("NEXT_PUBLIC_SITE_URL") || environment("SITE_URL"));
  if (configured) return httpUrl(configured)?.origin;
  if (environment("NODE_ENV") === "production") return;
  const local = httpUrl(request.url);
  if (local && loopbackHosts.includes(local.hostname)) {
    // NextRequest normalizes loopback IP addresses to localhost. Normalize both
    // sides only for this development fallback, retaining protocol and port.
    local.hostname = "localhost";
    return local.origin;
  }
}
export function sameSitePost(request: Request) {
  const expected = trustedSiteOrigin(request),
    origin = httpUrl(request.headers.get("origin") || "");
  if (
    !(environment("NEXT_PUBLIC_SITE_URL") || environment("SITE_URL")) &&
    environment("NODE_ENV") !== "production" &&
    origin &&
    loopbackHosts.includes(origin.hostname)
  )
    origin.hostname = "localhost";
  return (
    expected !== undefined &&
    origin !== undefined &&
    origin.pathname === "/" &&
    !origin.search &&
    !origin.hash &&
    origin.origin === expected
  );
}
export async function demoMode() {
  const flag = environment("NEXT_PUBLIC_MOCK_MODE");
  if (flag === "true") return true;
  if (flag === "false" || environment("NODE_ENV") === "production") return false;
  try {
    const r = await fetch(kitchenUrl("dags?limit=1"), {
      signal: AbortSignal.timeout(2200),
      next: { revalidate: 60 },
    });
    if (!r.ok) return r.status === 404 || r.status >= 500;
    return !Array.isArray((await r.json()).items);
  } catch {
    return true;
  }
}
export async function partner(twin: string) {
  return reservationPartner(twin);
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
export async function ticketKey(cookie: string, id: string) {
  const [twin, end, signature, extra] = cookie.split("."),
    exp = Number(end);
  if (
    extra !== undefined ||
    !Number.isSafeInteger(exp) ||
    Date.now() >= exp ||
    !signature ||
    !/^[a-f0-9]{64}$/.test(signature)
  )
    return;
  const p = await partner(twin);
  if (!p) return;
  if (
    timingSafeEqual(
      Buffer.from(signature),
      Buffer.from(cardTicket(p.apiKey, twin, id, exp)),
    )
  )
    return p.apiKey;
}
