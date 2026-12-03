// Render editorial metadata with the deployment runtime SITE_URL.
export const dynamic = "force-dynamic";
import type { Metadata } from "next";
import Link from "next/link";
import { ArrowUpRight, ClipboardList, FlaskConical, Gauge, NotebookPen, Utensils, Workflow } from "lucide-react";

export const metadata: Metadata = {
  title: "Knowing Kitchens",
  description:
    "Connect culinary processes, equipment and documented observations. Explore the developing kitchen knowledge commons and existing LibreKitchen tools.",
  alternates: { canonical: "/kitchens" },
};

export default function KitchensPage() {
  return (
    <div className="foundation-page">
      <header className="editorial-section">
        <p className="page-kicker">KNOWING KITCHENS</p>
        <h1 className="editorial-title">
          Every kitchen has
          <br />
          <em>something to teach.</em>
        </h1>
        <p className="editorial-lead">
          Recipes describe a process. Kitchens show how it behaves in practice.
          We’re developing a home for knowledge about equipment, preparation and
          the conditions that shape a meal.
        </p>
        <div className="page-actions">
          <a className="button-primary" href="#tools">
            Explore kitchen tools <ArrowUpRight size={17} aria-hidden="true" />
          </a>
          <Link className="button-secondary" href="/contribute">Contribute knowledge</Link>
        </div>
      </header>

      <section className="editorial-section" aria-labelledby="learning-heading">
        <p className="section-eyebrow">A DEVELOPING KNOWLEDGE COMMONS</p>
        <h2 id="learning-heading" className="section-title">Connect the method with the evidence.</h2>
        <p>
          A preparation time makes more sense when you know the batch size.
          A measured yield is more useful when you know the ingredient and the
          equipment. Knowing Kitchens brings those questions together, with an
          emphasis on context and clearly documented observations.
        </p>
        <div className="editorial-grid">
          <article className="editorial-panel">
            <Utensils size={24} aria-hidden="true" />
            <h3>Culinary processes</h3>
            <p>Preparation methods, food-state changes, subrecipes and the conditions that influence the result.</p>
          </article>
          <article className="editorial-panel">
            <Gauge size={24} aria-hidden="true" />
            <h3>Equipment and capacity</h3>
            <p>Equipment capabilities, practical batch limits and the difference between active work and elapsed time.</p>
          </article>
          <article className="editorial-panel">
            <FlaskConical size={24} aria-hidden="true" />
            <h3>Observed outcomes</h3>
            <p>Measured yields, preparation durations and research that identifies its method, scope and limitations.</p>
          </article>
        </div>
      </section>

      <section className="editorial-section" aria-labelledby="boundaries-heading">
        <p className="section-eyebrow">KNOWLEDGE WITH CONTEXT</p>
        <h2 id="boundaries-heading" className="section-title">Learn from outcomes. Respect their source.</h2>
        <p>
          A recipe describes what could be made. A production plan describes an
          intended kitchen run. An execution record describes what was observed.
          Keeping those distinct helps people interpret the evidence rather than
          mistake a plan for proof.
        </p>
        <p>
          Sharing useful research does not mean publishing a kitchen’s private
          operations. Contributions need appropriate permission and review for
          privacy, confidentiality and re-identification risk. Individual health
          information, staff records and customer-specific commercial terms do not
          belong in a public contribution brief.
        </p>
        <Link className="text-link" href="/transparency">
          Read our evidence and privacy principles <ArrowUpRight size={16} aria-hidden="true" />
        </Link>
      </section>

      <section id="tools" className="editorial-section" aria-labelledby="tools-heading">
        <p className="section-eyebrow">THE EXISTING LIBREKITCHEN TOOLS</p>
        <h2 id="tools-heading" className="section-title">Follow the knowledge into the kitchen.</h2>
        <p>
          LibreKitchen’s recipe, diet, operations and reservation workflows remain
          available here. Kitchen-specific records and actions require the
          appropriate access credentials.
        </p>
        <div className="editorial-grid">
          <article className="editorial-panel">
            <Workflow size={24} aria-hidden="true" />
            <h3>Kitchen operations</h3>
            <p>Open the kitchen workspace to inspect authorized production runs, sourcing and recorded observations.</p>
            <Link className="text-link" href="/ops/twins/kitchen">
              Open kitchen workspace <ArrowUpRight size={16} aria-hidden="true" />
            </Link>
          </article>
          <article className="editorial-panel">
            <ClipboardList size={24} aria-hidden="true" />
            <h3>Reservations</h3>
            <p>Continue into the existing reservation workflow and its preparation-card tools.</p>
            <Link className="text-link" href="/reserve/kitchen">
              Open reservations <ArrowUpRight size={16} aria-hidden="true" />
            </Link>
          </article>
          <article className="editorial-panel">
            <NotebookPen size={24} aria-hidden="true" />
            <h3>Diet protocols</h3>
            <p>Explore published protocol versions and their stated sources, rules and evidence.</p>
            <Link className="text-link" href="/diets">
              Explore diet protocols <ArrowUpRight size={16} aria-hidden="true" />
            </Link>
          </article>
          <article className="editorial-panel">
            <Utensils size={24} aria-hidden="true" />
            <h3>Recipe graphs</h3>
            <p>Trace ingredients through preparation steps and examine the current recipe collection.</p>
            <Link className="text-link" href="/recipes">
              Browse the recipe commons <ArrowUpRight size={16} aria-hidden="true" />
            </Link>
          </article>
        </div>
        <p className="subtle-note">
          These operational tools are distinct from the developing public research
          collection. Access to a workspace does not authorize publication of its records.
        </p>
      </section>
    </div>
  );
}
