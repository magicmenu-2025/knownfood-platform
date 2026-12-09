import { NextRequest } from "next/server";
import { origin } from "@/lib/catalog-server";
import { kitchenUrl } from "@/lib/server";
import type { Dag, Page } from "@/types/api";

async function relay(
  req: NextRequest,
  { params }: { params: Promise<{ parts: string[] }> },
) {
  const parts = (await params).parts;
  const path = parts.join("/");
  const allowed =
    req.method === "POST"
      ? ["keys", "resolve/batch"].includes(path)
      : ["search", "stats", "recalls", "recipes", "keys/usage"].includes(path) || /^products\/[\w-]+$/.test(path);
  if (!allowed) return new Response(null, { status: 404 });
  const headers = new Headers({ "Content-Type": "application/json" });
  const outgoing = new Headers({
    "Content-Type": "application/json",
    "Cache-Control": "private, no-store",
  });
  const recipes = path === "recipes";
  const key = req.headers.get("X-API-Key");
  if (!recipes && key) headers.set("X-API-Key", key);
  const upstream = recipes ? kitchenUrl("dags") : origin() + "/v1/" + path;
  let response: Response;
  try {
    response = await fetch(upstream + req.nextUrl.search, {
      method: req.method,
      headers,
      body: req.method === "POST" ? await req.text() : undefined,
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(4000),
    });
    if (recipes && response.ok) {
      const page: Page<Dag> = await response.json();
      const allowed = ["CC0-1.0", "PUBLIC_DOMAIN_US_GOV", "PUBLIC_FACTUAL_CLEAN", "BRAND_CONTRIBUTED_COMMERCIAL"];
      // This read-only commercial preview must never present a share-alike demo
      // or an unclassified recipe as licensed for customer redistribution.
      return Response.json({ items: page.items.filter(dag => allowed.includes(dag.license)) }, { headers: outgoing });
    }
  } catch {
    return Response.json({ detail: "Upstream service unavailable" }, { status: 502, headers: outgoing });
  }
  for (const h of ["X-Data-License", "X-Data-Attribution", "Retry-After"])
    if (response.headers.has(h)) outgoing.set(h, response.headers.get(h)!);
  return new Response(response.body, {
    status: response.status,
    headers: outgoing,
  });
}
export { relay as GET, relay as POST };
