import "server-only";
import { API_ORIGIN } from "./site";
import type { Sheet } from "./api";
export const origin = () =>
  (process.env.FOOD_API_UPSTREAM_URL || process.env.KNOWNFOOD_API_URL || API_ORIGIN).replace(/\/$/, "");
export class ApiError extends Error {
  constructor(public status: number) {
    super("Catalog request failed");
  }
}
export async function api<T>(path: string, cacheSeconds = 0): Promise<T> {
  const response = await fetch(
    origin() + path,
    {
      signal: AbortSignal.timeout(4000),
      ...(cacheSeconds ? { next: { revalidate: cacheSeconds } } : { cache: "no-store" }),
    },
  );
  if (!response.ok) throw new ApiError(response.status);
  return response.json();
}
export const sheet = (slug: string, ttl = 0) =>
  api<Sheet>("/v1/products/" + encodeURIComponent(slug), ttl);
