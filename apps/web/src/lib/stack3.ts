import compendium from "../../public/specifications/stack3/review-23f51229/compendium.json";
export const stack3 = compendium;
export const stack3Base = "/specs/stack3";
export const stack3Edition = stack3.edition;
export const stack3Root = stack3Base + "/" + stack3Edition;
export const stack3Assets = "/specifications/stack3/" + stack3Edition;
export const itemUrl = (id: string) => stack3Root + "/" + id.toLowerCase();
export const sectionAnchor = (section: string) =>
  "section-" + section.replaceAll(".", "-");
export const sectionUrl = (id: string, section: string) =>
  itemUrl(id) + "#" + sectionAnchor(section);
export const commentUrl = (record?: string, clause?: string) => {
  const q = new URLSearchParams();
  if (record) q.set("record", record);
  if (clause) q.set("clause", clause);
  return stack3Root + "/comment" + (q.size ? "?" + q.toString() : "");
};
export const packagesById = new Map(stack3.packages.map((p) => [p.id, p]));
export const referencesById = new Map(stack3.references.map((r) => [r.id, r]));
export const sectionsById = new Map(
  stack3.packages.flatMap((p) => p.sections.map((s) => [s.id, s] as const)),
);
export function validStack3Scope(id: unknown, clause: unknown) {
  if (id === null) return clause === null;
  if (typeof id !== "string") return false;
  const r = referencesById.get(id);
  if (r)
    return clause === null || r.locations.some((l) => l.section === clause);
  const p = packagesById.get(id);
  return !!p && (clause === null || p.sections.some((s) => s.id === clause));
}
export const publishers = [
  {
    pattern: /\b21 CFR\b/,
    title: "Title 21 · Food and Drugs",
    url: "https://www.ecfr.gov/current/title-21",
  },
  {
    pattern: /FDA Food Code/i,
    title: "FDA Food Code editions",
    url: "https://www.fda.gov/food/retail-food-protection/fda-food-code",
  },
  {
    pattern: /USDA AMS|\bIMPS\b/,
    title: "USDA Agricultural Marketing Service standards",
    url: "https://www.ams.usda.gov/grades-standards",
  },
  {
    pattern: /\bIDDSI\b/,
    title: "The IDDSI Standard",
    url: "https://www.iddsi.org/standards/framework",
  },
];
export function stack3Download(id: string) {
  const r = referencesById.get(id);
  const p = packagesById.get(id);
  if (!r && !p) return null;
  const metadata = {
    stack: 3,
    edition: stack3Edition,
    status: stack3.status,
    record: id,
    url: "https://knowingfood.org" + itemUrl(id),
    source: { file: stack3.sourceFile, sha256: stack3.sourceSha256 },
  };
  if (r)
    return {
      ...metadata,
      title: r.title || r.id,
      classification: r.kind,
      notice:
        "Unverified candidate reference. Numbering examples do not qualify a product.",
      citations: r.locations.map((l) => ({
        ...l,
        url: "https://knowingfood.org" + sectionUrl(l.package, l.section),
        heading: sectionsById.get(l.section)?.title,
      })),
    };
  return {
    ...metadata,
    title: p!.title,
    notice: p!.notice,
    sections: p!.sections.map((s) => ({
      ...s,
      url: "https://knowingfood.org" + sectionUrl(id, s.id),
    })),
  };
}
