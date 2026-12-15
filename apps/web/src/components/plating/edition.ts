import data from "../../../public/gastrophysics/edition.json";
export const edition = data;
export function appliedLink(id: string) {
  if (id.startsWith("MYTH-")) return "/myths#" + id.toLowerCase();
  if (/^(AP|LAW|BEV)-/.test(id)) return "/pairing#" + id.toLowerCase();
  return "/specs/stack2/" + id.toLowerCase();
}
