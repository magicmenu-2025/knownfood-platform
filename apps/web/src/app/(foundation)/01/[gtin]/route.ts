import { api, ApiError } from "@/lib/catalog-server";

const publicHeaders = { "Cache-Control": "public, max-age=60, s-maxage=3600" };
export async function GET(_request: Request, { params }: { params: Promise<{ gtin: string }> }) {
  const { gtin } = await params;
  if (!/^[0-9]{14}$/.test(gtin)) return new Response(null, { status: 404, headers: publicHeaders });
  try {
    const result = await api<{ slug: string }>("/v1/gs1/01/" + gtin, 3600);
    return new Response(null, {
      status: 307,
      headers: { ...publicHeaders, Location: "/product/" + encodeURIComponent(result.slug) },
    });
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      return new Response(null, { status: 404, headers: publicHeaders });
    }
    return new Response("Product lookup temporarily unavailable", {
      status: 503, headers: { "Cache-Control": "no-store", "Retry-After": "60" },
    });
  }
}
