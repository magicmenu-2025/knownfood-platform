import { NextRequest, NextResponse } from "next/server";
import { origin as foodOrigin } from "@/lib/catalog-server";
import {
  kitchenUrl,
  environment,
  cardTicket,
  partner,
  ReservationPartnersError,
  sameSitePost,
  ticketKey,
  trustedSiteOrigin,
} from "@/lib/server";
import type { Handoff } from "@/types/api";
export const dynamic = "force-dynamic";
const read =
  /^(?:dags(?:\/[a-z0-9-]+(?:\/pull-requests)?)?|diets(?:\/[a-z0-9-]+)?|twins|revisions\/[\da-f-]+\/verify|runs\/[\da-f-]+(?:\/(?:compliance|fhir-intake))?|reservations\/[\da-f-]+\/prep-card)$/;
const write =
  /^(?:pairings\/(?:compose|audit)|plating\/(?:specify|audit|simulate)|offers\/search|sourcing\/consolidate-prep-window|personas|personas\/[\da-f-]+\/tokens\/compile|compile\/evaluate|diets\/(?:check-conflicts|resolve-stack|evaluate-product|evaluate-recipe|adapt-recipe|fhir\/nutrition-order)|reservations\/persona-handoff|pull-requests\/[\da-f-]+\/merge|revisions\/[\da-f-]+\/ratings|dags\/[\da-f-]+\/forks)$/;
function offersUnavailable(
  code = "SUPPLIER_OFFERS_UNAVAILABLE",
  detail = "Supplier-offer search is unavailable. No current supplier quotes could be retrieved.",
) {
  return NextResponse.json(
    { code, detail },
    { status: 503, headers: { "Cache-Control": "private, no-store" } },
  );
}
async function proxy(
  req: NextRequest,
  ctx: { params: Promise<{ path: string[] }> },
) {
  const { path } = await ctx.params;
  const route = path.join("/"),
    post = req.method === "POST";
  if (!(post ? write : read).test(route))
    return NextResponse.json({ detail: "Unknown route" }, { status: 404 });
  if (post && !sameSitePost(req))
    return new Response(null, { status: 403 });
  let apiKey = req.headers.get("x-api-key") || "",
    guest = "",
    raw: string | undefined;
  if (post) {
    if (!req.headers.get("content-type")?.startsWith("application/json"))
      return new Response(null, { status: 415 });
    raw = await req.text();
    if (raw.length > (route === "plating/audit" ? 2100000 : 200000)) return new Response(null, { status: 413 });
  }
  try {
    if (!apiKey && route === "reservations/persona-handoff") {
      let body: Handoff;
      try {
        body = JSON.parse(raw!);
      } catch {
        return new Response(null, { status: 400 });
      }
      const p = body && await partner(body.twin_id);
      if (!p || typeof body.dag_revision_id !== "string" || !p.menu.includes(body.dag_revision_id.toLowerCase()))
        return NextResponse.json(
          { detail: "Restaurant has not enabled this menu for guest handoff" },
          { status: 403 },
        );
      guest = body.twin_id;
      apiKey = p.apiKey;
    }
    if (!post && !apiKey && path[0] === "reservations") {
      apiKey =
        await ticketKey(req.cookies.get("lk_card_" + path[1])?.value || "", path[1]) ||
        "";
    }
  } catch (error) {
    return NextResponse.json(
      {
        detail: "Guest reservation configuration is unavailable.",
        code: error instanceof ReservationPartnersError
          ? error.code
          : "RESERVATION_PARTNERS_UNAVAILABLE",
      },
      { status: 503, headers: { "Cache-Control": "private, no-store" } },
    );
  }
  const offer = route === "offers/search";
  const foodRoute = route.startsWith("plating/") || route.startsWith("pairings/") || /^diets\/(?:resolve-stack|evaluate-product|evaluate-recipe|adapt-recipe|fhir\/nutrition-order)$/.test(route);
  let upstream = foodRoute ? foodOrigin() + "/v1/" + route : kitchenUrl(route);
  if (offer) {
    // The product API exposes modeled prices, not supplier offers. Only an
    // explicitly connected offer service may answer this request.
    const configured = environment("KNOWNFOOD_OFFERS_API_URL");
    if (!configured?.trim())
      return offersUnavailable(
        "SUPPLIER_OFFERS_NOT_CONNECTED",
        "A supplier-offer service is not connected for this site. Current supplier quotes are unavailable.",
      );
    try {
      const url = new URL(configured);
      if (
        url.protocol !== "https:" ||
        url.username ||
        url.password ||
        /[?#\s]/.test(configured)
      )
        throw new Error("Invalid supplier-offer service URL");
      upstream = url.href.replace(/\/$/, "").replace(/\/v1$/, "") + "/v1/" + route;
    } catch {
      return offersUnavailable(
        "SUPPLIER_OFFERS_CONFIGURATION_INVALID",
        "The supplier-offer service connection is not configured correctly. Current supplier quotes are unavailable.",
      );
    }
  }
  try {
    const r = await fetch(upstream + req.nextUrl.search, {
      method: req.method,
      headers: {
        ...(post ? { "Content-Type": "application/json" } : {}),
        ...(!offer && apiKey ? { "X-API-Key": apiKey } : {}),
      },
      body: raw,
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(!post && path[0] === "dags" ? 3500 : 20000),
    });
    if (offer && (r.status === 404 || r.status >= 500))
      return offersUnavailable();
    const payload = await r.json();
    if (offer && r.ok && !Array.isArray(payload?.results))
      return offersUnavailable();
    const response = NextResponse.json(payload, {
      status: r.status,
      headers: { "Cache-Control": "private, no-store" },
    });
    if (guest && r.ok && typeof payload.id === "string") {
      const exp = Date.now() + 86400000;
      response.cookies.set(
        "lk_card_" + payload.id,
        [guest, exp, cardTicket(apiKey, guest, payload.id, exp)].join("."),
        {
          httpOnly: true,
          secure:
            environment("NODE_ENV") === "production" ||
            trustedSiteOrigin(req)?.startsWith("https://"),
          sameSite: "strict",
          path: "/api/platform/v1/reservations/" + payload.id,
          maxAge: 86400,
        },
      );
    }
    return response;
  } catch {
    if (offer) return offersUnavailable();
    return NextResponse.json(
      { detail: "Upstream service unavailable" },
      { status: 502 },
    );
  }
}
export { proxy as GET, proxy as POST };
