import index from "./stack2-index.json";

export const stack2Base = "/specs/stack2";
export const stack2Edition = "v0.1 · Rev NC";
export const stack2ArchiveHash =
  "2da94e73eea76f69f4c02dd66fc868a47e7a3e44bd336d78451987fe44a0c581";
export const stack2Records = index;
export const stack2Record = new Map(index.map((r) => [r.id.toLowerCase(), r]));
export const stack2Config = new Map(
  index.flatMap((r) =>
    r.configs.map((id) => [id.toLowerCase(), { record: r, id }] as const),
  ),
);
export const stack2Url = (id: string) => stack2Base + "/" + id.toLowerCase();
export const downloadStem = (id: string) =>
  "/specifications/stack2/specs/" + id.split("-")[0] + "/" + id;
export const stack2Library = index.map((r) => ({
  id: r.id,
  title: r.title,
  family: r.family,
  count: r.sections.length,
  keywords: r.summary,
  configs: r.configs,
}));
export function validStack2Scope(id: unknown, scope: unknown) {
  if (id === null) return scope === null;
  if (typeof id !== "string") return false;
  const r = stack2Record.get(id.toLowerCase());
  return (
    !!r &&
    r.id === id &&
    (scope === null ||
      (typeof scope === "string" &&
        (r.configs.includes(scope) || r.sections.some((s) => s.id === scope))))
  );
}
