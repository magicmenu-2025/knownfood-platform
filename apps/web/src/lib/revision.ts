// Matches dag_models.revision_hash for the finite numbers in the demo library.
import type { Dag } from "../types/api";
export function canonical(v: unknown): string {
  if (Array.isArray(v)) return "[" + v.map(canonical).join(",") + "]";
  if (v && typeof v === "object")
    return (
      "{" +
      Object.entries(v)
        .sort(([a], [b]) => (a < b ? -1 : 1))
        .map(([k, x]) => JSON.stringify(k) + ":" + canonical(x))
        .join(",") +
      "}"
    );
  return JSON.stringify(v);
}
export function recipeContent(
  d: Pick<Dag, "canonical_uri" | "title" | "description" | "license"> & {
    revision: Pick<Dag["revision"], "semver" | "base_servings" | "graph">;
  },
) {
  return canonical({
    recipe_uri: d.canonical_uri,
    title: d.title,
    description: d.description,
    license: d.license,
    semver: d.revision.semver,
    base_servings: d.revision.base_servings,
    graph: d.revision.graph,
  });
}
export async function localHash(d: Dag) {
  const bytes = await crypto.subtle.digest(
    "SHA-256",
    new TextEncoder().encode(recipeContent(d)),
  );
  return Array.from(new Uint8Array(bytes), (v) =>
    v.toString(16).padStart(2, "0"),
  ).join("");
}
