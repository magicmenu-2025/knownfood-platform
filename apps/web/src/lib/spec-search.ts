export const families: Record<string, { label: string; description: string; tone: string }> = {
  KSP: { label: "Standard practices", description: "Document control, evidence and acceptance", tone: "practice" },
  KFS: { label: "Food specifications", description: "Food identity and standard configurations", tone: "food" },
  KPS: { label: "Process specifications", description: "Preparation, handling and production", tone: "process" },
  KTM: { label: "Test methods", description: "Measurements and verification", tone: "test" },
  KAS: { label: "Allergen specifications", description: "Allergen evidence and controls", tone: "allergen" },
  KKQ: { label: "Kitchen qualifications", description: "Facilities, equipment and capability", tone: "kitchen" },
  KHB: { label: "Handbook", description: "Guidance for putting the system to work", tone: "practice" },
};
export type SearchEntry = {
  id: string; title: string; family: string; summary: string;
  sections: number; configs: string[]; text: string;
};
export function searchEntries(entries: SearchEntry[], query: string, family: string, sort: string) {
  const terms = query.toLowerCase().trim().split(/\s+/).filter(Boolean);
  const exact = entries.filter((entry) => [entry.id, ...entry.configs].some((id) => id.toLowerCase() === query.trim().toLowerCase()));
  return (exact.length ? exact : entries).filter((entry) => (!family || entry.id.startsWith(family + "-")) &&
    terms.every((term) => [entry.id, entry.title, entry.family, entry.summary, entry.text, ...entry.configs]
      .join(" ").toLowerCase().includes(term)))
    .sort((a, b) => sort === "title" ? a.title.localeCompare(b.title) : a.id.localeCompare(b.id));
}
export function resultExcerpt(entry: SearchEntry, query: string) {
  const term = query.trim().split(/\s+/).find((word) => entry.text.toLowerCase().includes(word.toLowerCase()));
  if (!term || entry.summary.toLowerCase().includes(term.toLowerCase())) return entry.summary;
  const at = entry.text.toLowerCase().indexOf(term.toLowerCase());
  const start = Math.max(0, entry.text.lastIndexOf(" ", Math.max(0, at - 60)));
  return (start ? "…" : "") + entry.text.slice(start, at + 150).trim() + "…";
}
