import { NextRequest } from "next/server";
import { origin } from "@/lib/api";
async function relay(
  req: NextRequest,
  { params }: { params: Promise<{ parts: string[] }> },
) {
  const parts = (await params).parts;
  const path = parts.join("/");
  const allowed =
    req.method === "POST"
      ? ["keys", "resolve/batch"].includes(path)
      : path === "search" || /^products\/[\w-]+$/.test(path);
  if (!allowed) return new Response(null, { status: 404 });
  const headers = new Headers({ "Content-Type": "application/json" });
  const key = req.headers.get("X-API-Key");
  if (key) headers.set("X-API-Key", key);
  const response = await fetch(origin() + "/v1/" + path + req.nextUrl.search, {
    method: req.method,
    headers,
    body: req.method === "POST" ? await req.text() : undefined,
    cache: "no-store",
    redirect: "error",
  });
  const outgoing = new Headers({
    "Content-Type": "application/json",
    "Cache-Control": "private, no-store",
  });
  for (const h of ["X-Data-License", "X-Data-Attribution", "Retry-After"])
    if (response.headers.has(h)) outgoing.set(h, response.headers.get(h)!);
  return new Response(response.body, {
    status: response.status,
    headers: outgoing,
  });
}
export { relay as GET, relay as POST };
