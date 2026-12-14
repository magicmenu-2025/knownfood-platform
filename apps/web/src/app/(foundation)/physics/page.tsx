import Link from "next/link";
import { PhysicsWorkbench, type Report } from "@/components/physics/workbench";
import { stack2Records, stack2Url } from "@/lib/stack2";
import { API_ORIGIN, editorialMetadata } from "@/lib/site";
import "./physics.css";

export const metadata = editorialMetadata(
  "/physics",
  "Knowing Physics",
  "Audit recipe graphs, test heat and moisture budgets, and explore thirty culinary unit operations.",
);
export default async function PhysicsPage({
  searchParams,
}: {
  searchParams: Promise<{ dag?: string }>;
}) {
  const dag = (await searchParams).dag || "kf:dag:wild-mushroom-risotto@1.0.0";
  let initialReport: Report | undefined;
  if (/^(?:[\w:@.-]){1,250}$/.test(dag)) {
    try {
      const response = await fetch(
        `${API_ORIGIN}/v1/dags/${encodeURIComponent(dag)}`,
        { next: { revalidate: 60 }, signal: AbortSignal.timeout(4500) },
      );
      if (response.ok) {
        const record = await response.json();
        initialReport = {
          ...record.revision.physics_audit,
          dag: { ...record.revision.graph, dag_id: record.canonical_uri },
        };
      }
    } catch {
      /* The manual audit remains available during a catalog timeout. */
    }
  }
  const operations = stack2Records
    .filter((r) => /^KPS-32(0[1-9]|[12][0-9]|30)$/.test(r.id))
    .map((r) => ({
      id: "UO-" + r.id.slice(-2),
      title: r.title,
      href: stack2Url(r.id),
    }));
  return (
    <main className="editorial editorial-wrap physics">
      <header className="physics-title">
        <div>
          <p className="eyebrow">Knowing Physics</p>
          <h1 className="t-hero">
            Recipe physics
            <br />
            workbench.
          </h1>
        </div>
        <div>
          <p className="t-lede">
            Trace heat, water and flavor through a recipe, one operation at a
            time.
          </p>
          <Link className="link" href="/specs/monograph">
            Read the monograph →
          </Link>
        </div>
      </header>
      <nav><Link href="/plating">Terminal plating workbench</Link> · <Link href="/myths">Culinary myths</Link></nav><PhysicsWorkbench
        operations={operations}
        initialDag={dag}
        initialReport={initialReport}
      />
    </main>
  );
}
