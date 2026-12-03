import type { components } from "./contracts";
export type Sheet = components["schemas"]["ProductDataSheet"];
export type Form = components["schemas"]["FormulationSchema"];
export type Evidence = components["schemas"]["EvidenceReference"];
export type Recall = components["schemas"]["RecallDTO"];
export function recallLabel(recall: Recall) {
  if (recall.recall_number) return recall.recall_number;
  return recall.fda_event_id
    ? `FDA event ${recall.fda_event_id} · Recall number pending`
    : "Recall number pending";
}

export function recallSource(recall: Recall) {
  const field = recall.recall_number ? "recall_number" : "event_id";
  const value = recall.recall_number || recall.fda_event_id;
  if (!value) return undefined;
  return "https://api.fda.gov/food/enforcement.json?search=" +
    encodeURIComponent(`${field}:"${value}"`);
}

export type Hit = {
  id: string;
  slug: string;
  name: string;
  item_domain: string;
  category_path: string[];
};
export type Results = {
  results: Hit[];
  allergen_filter: { allow_nii: boolean };
};
export type Stats = {
  indexed_skus: number;
  verified_formulations: number;
  active_recalls: number;
};
export const origin = () =>
  process.env.KNOWNFOOD_API_URL || "http://127.0.0.1:8000";
export class ApiError extends Error {
  constructor(public status: number) {
    super("Catalog request failed");
  }
}
export async function api<T>(path: string, cacheSeconds = 0): Promise<T> {
  const response = await fetch(
    origin() + path,
    cacheSeconds
      ? { next: { revalidate: cacheSeconds } }
      : { cache: "no-store" },
  );
  if (!response.ok) throw new ApiError(response.status);
  return response.json();
}
export const sheet = (slug: string, ttl = 0) =>
  api<Sheet>("/v1/products/" + encodeURIComponent(slug), ttl);
export const big9 = [
  "milk",
  "eggs",
  "fish",
  "crustacean_shellfish",
  "tree_nuts",
  "peanuts",
  "wheat",
  "soybeans",
  "sesame",
] as const;
export const clinical = [
  "gluten",
  "sulfites",
  "mustard",
  "celery",
  "lupin",
  "molluscs",
] as const;
export const label = (s: string) => s.replaceAll("_", " ");
export const money = (s: string | number) =>
  new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 2,
  }).format(Number(s));
