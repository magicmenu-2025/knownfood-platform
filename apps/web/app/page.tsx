import Link from "next/link";
import {
  Database,
  ShieldCheck,
  TriangleAlert,
  ArrowUpRight,
  BookOpen,
} from "lucide-react";
import { SearchBox } from "@/components/SearchBox";
import { Card } from "@/components/Card";
import { api, sheet, type Stats, type Results } from "@/lib/api";
export const dynamic = "force-dynamic";
export default async function Home() {
  const [stats, found] = await Promise.all([
    api<Stats>("/v1/stats").catch(() => null),
    api<Results>("/v1/search?limit=3").catch(() => null),
  ]);
  const products = await Promise.all(
    (found?.results || []).map((x) => sheet(x.slug)),
  );
  return (
    <main className="wrap">
      <section className="hero">
        <div>
          <div className="kicker">
            <span className="dot" /> PUBLIC FOOD INDEX
          </div>
          <h1>
            Know what’s in
            <br />
            <em>our food.</em>
          </h1>
          <p className="lede">
            Retail and commercial foodservice data, transparent and verifiable.
          </p>
          <SearchBox instant />
          <div className="examples">
            Try <Link href="/search?q=cheese">cheese</Link>
            <Link href="/search?q=tomato">tomato</Link>
            <Link href="/search?q=creamer">creamer</Link>
          </div>
        </div>
        <figure>
          <img src="/tomatoes.jpg" alt="Red tomatoes on the vine" />
          <figcaption>
            <LeafMark /> Food index <span>Solanum lycopersicum</span>
          </figcaption>
        </figure>
      </section>
      <div className="pills">
        {[
          ["All Foods", ""],
          ["Retail", "?channel=retail"],
          ["Commercial Foodservice", "?channel=foodservice"],
          ["Active Allergen Recalls", "?view=recalls"],
        ].map(([t, q]) => (
          <Link key={t} href={"/search" + q}>
            {t} ↗
          </Link>
        ))}
      </div>
      <section className="stats">
        {[
          [Database, stats?.indexed_skus, "Indexed products"],
          [ShieldCheck, stats?.verified_formulations, "Verified formulations"],
          [TriangleAlert, stats?.active_recalls, "Active allergen recalls"],
        ].map(([I, n, t]) => {
          const Icon = I as typeof Database;
          return (
            <div
              key={String(t)}
              title={
                t === "Verified formulations"
                  ? "Current formulations with at least one brand-attested or RD-reviewed assessment"
                  : undefined
              }
            >
              <Icon size={22} />
              <strong>
                {typeof n === "number" ? n.toLocaleString() : "—"}
              </strong>
              <span>{String(t)}</span>
            </div>
          );
        })}
      </section>
      <div className="sectionhead">
        <h2>Explore the food index</h2>
        <Link href="/search">
          View all products <ArrowUpRight size={16} />
        </Link>
      </div>
      <div className="cards">
        {products.map((p) => (
          <Card p={p} key={p.id} />
        ))}
      </div>
      {!found && <p>Catalog temporarily unavailable.</p>}
      <section className="mission">
        <BookOpen />
        <div>
          <h2>Food transparency for everyone.</h2>
          <p>
            Our nonprofit mission is to make food labels, clinical nutrients and
            their sources accessible to the public. Explore a product’s evidence
            or use the open API to build on the index.
          </p>
          <Link href="/developers">Explore the API ↗</Link>
        </div>
      </section>
    </main>
  );
}
function LeafMark() {
  return <span aria-hidden="true">✳</span>;
}
