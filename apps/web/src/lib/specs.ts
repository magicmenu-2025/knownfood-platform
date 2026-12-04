import records from "./spec-records";
import sources from "./spec-sources.json";

export const edition = "0.1-candidate.1";
export const base = "/specs/stack1";
export const recordUrl = (id: string) => base + "/" + id.toLowerCase();
export const families: Record<string, string> = {
  handbook: "Handbook",
  food_spec: "Material specifications",
  standard_item: "Standard items",
  process: "Kitchen processes",
  test_method: "Test methods",
  allergen: "Allergen specifications",
  capability: "Kitchen capabilities",
  recipe: "Recipe graphs",
  benchmark: "Cost benchmarks",
  list: "Qualification lists",
  dataset: "Qualification data",
  "form-definition": "Evidence forms",
};
export type Value =
  string | number | boolean | null | Value[] | { [key: string]: Value };
type Clause = {
  id: string;
  text: string;
  method: string;
  evidence: string;
  owner: string;
  decision: string;
  sources: string[];
};
export type Definition = {
  id: string;
  title: string;
  kind: string;
  rev: string;
  deps: string[];
  clauses: Clause[];
  data: Record<string, Value>;
};
export const definitions: Definition[] = records as Definition[];
export const bySlug = new Map(
  definitions.map((record) => [record.id.toLowerCase(), record]),
);
export const citations = new Map(sources.map((source) => [source.id, source]));
export const library = definitions.map(({ id, title, kind, clauses }) => ({
  id,
  title,
  family: families[kind],
  count: clauses.length,
}));
