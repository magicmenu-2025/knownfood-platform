import Link from "next/link";
import { editorialMetadata, OWNERSHIP_LINE } from "@/lib/site";
export const metadata = editorialMetadata("/about", "About Knowing.Food", "A brand of MagicMenu, Inc. connecting food data, computable recipes and kitchen execution.");
export default function About() {
  return <div className="editorial editorial-wrap py-16">
    <p className="eyebrow">A brand of MagicMenu, Inc.</p><h1 className="t-h1">About Knowing.Food</h1>
    <p className="t-lede">Knowing.Food builds commercial food-intelligence infrastructure. The graph connects what a manufacturer sells, how a recipe uses it and what a kitchen measures during preparation.</p>
    <section className="editorial-section"><h2>Three libraries, one API</h2><p>Meal platforms can trace allergens and nutrition to the source. Hospitality software can follow case quantities into recipes and production plans. Food agents can resolve product identifiers against the same graph.</p>
    <Link className="link" href="/developers">Explore the API →</Link></section>
    <section className="editorial-section"><h2>Stewardship</h2><p>Database-level data-rights firewalls protect the commercial graph. As the ecosystem matures, Knowing.Food may contribute the KFS, KPS and KAS specification schemas to an independent standards body.</p>
    <details open><summary>Who operates Knowing.Food?</summary><p>{OWNERSHIP_LINE} MagicMenu, Inc. signs customer contracts, sells API access and issues paid invoices.</p></details></section>
  </div>;
}
