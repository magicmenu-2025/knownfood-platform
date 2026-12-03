import type { Metadata } from "next";
import Link from "next/link";
import { ArrowUpRight, BookOpen, Braces, Database, Network } from "lucide-react";
import { ApiExplorer } from "@/components/api-explorer";
import { backend } from "@/lib/server";
import { Console } from "@/components/Console";
import { origin } from "@/lib/api";

export const dynamic = "force-dynamic";
export const metadata: Metadata = {
  title: "Developers — Build on the commons",
  description:
    "Explore the Knowing Food and LibreKitchen APIs, create a Community food API key, and understand published access tiers, data contracts and provenance.",
  alternates: { canonical: "/developers" },
};

const foodPlans = [
  ["Public Web", "$0", "Browse product data sheets"],
  ["Community Free API", "$0", "5,000 calls / month"],
  ["Developer", "$49 / mo", "50,000 calls / month"],
  ["Enterprise / Food Operations", "Custom", "High-volume batch SKU resolution"],
] as const;

export default function DevelopersPage() {
  return (
    <div className="foundation-page">
      <p className="page-kicker">FOR DEVELOPERS & DATA PARTNERS</p>
      <h1 className="editorial-title">
        Build on knowledge.<br />
        <em>Keep its source in sight.</em>
      </h1>
      <p className="editorial-lead">
        Connect food and recipe information to the tools people use. Explore the
        current APIs, understand their contracts, and check the rights attached
        to the material you plan to use.
      </p>

      <div className="api-choice-grid">
        <article>
          <Database size={26} strokeWidth={1.5} aria-hidden="true" />
          <h2>Food data API</h2>
          <p>
            Product search, formulation evidence, recall information, reviews and
            batch SKU resolution through the existing KnownFood service.
          </p>
          <code>api.knownfood.org</code>
          <div className="page-actions">
            <a className="text-link" href="#food-access">
              API keys & plans <ArrowUpRight size={16} aria-hidden="true" />
            </a>
            <a className="text-link" href="https://api.knownfood.org/docs">
              Food API documentation <ArrowUpRight size={16} aria-hidden="true" />
            </a>
          </div>
        </article>
        <article>
          <Network size={26} strokeWidth={1.5} aria-hidden="true" />
          <h2>Recipe & kitchen API</h2>
          <p>
            Published recipe graphs, revisions, contributions and evidence,
            alongside authorized access to LibreKitchen’s operational workflows.
          </p>
          <code>api.librekitchen.org</code>
          <div className="page-actions">
            <a className="text-link" href="https://api.librekitchen.org/docs">
              LibreKitchen documentation <ArrowUpRight size={16} aria-hidden="true" />
            </a>
          </div>
        </article>
      </div>

      <section className="editorial-section" aria-labelledby="public-api-title">
        <p className="section-eyebrow">A SMALL REQUEST. A USEFUL CONNECTION.</p>
        <h2 id="public-api-title">Explore the public APIs.</h2>
        <p>
          This explorer makes read-only requests to the current services. Results
          retain their reported evidence and verification status.
        </p>
        <ApiExplorer foodOrigin={origin()} recipeOrigin={backend()} />
      </section>

      <section className="editorial-section" id="food-access" aria-labelledby="food-access-title">
        <p className="section-eyebrow">KNOWNFOOD DEVELOPER ACCESS</p>
        <h2 id="food-access-title">
          From a first request<br />
          <em>to food operations at scale.</em>
        </h2>
        <p>
          Choose from the KnownFood service’s published access tiers. Create a
          Community key below to start using the food API. For higher-volume
          access or a data partnership, <Link className="text-link" href="/contribute">prepare a partnership brief</Link>.
        </p>
        <div className="knownfood-surface">
          <div className="tiers" aria-label="Published KnownFood API plans">
            {foodPlans.map(([name, price, allowance]) => (
              <article className="panel" key={name}>
                <h3>{name}</h3>
                <strong>{price}</strong>
                <p>{allowance}</p>
              </article>
            ))}
          </div>
          <Console slug="" apiOrigin={origin()} />
        </div>
        <p className="subtle-note">
          A KnownFood API key authorizes access to the food service. LibreKitchen
          workspace keys authorize recipe contributions and kitchen operations
          separately. API permissions and redistribution rights are also
          separate: check each source’s license before displaying, adapting or
          redistributing its material.
        </p>
      </section>

      <section className="editorial-section" aria-labelledby="contracts-title">
        <p className="section-eyebrow">INTEROPERABILITY WITH CONTEXT</p>
        <h2 id="contracts-title">
          A common language.<br />
          <em>Many ways to put it to work.</em>
        </h2>
        <p>
          Food identities, recipe steps and kitchen observations become more
          useful when they can be exchanged. LibreKitchen’s existing contracts
          remain versioned and traceable. A public recipe representation is
          distinct from an application’s proprietary compiler, optimization or
          real-time execution engine.
        </p>
        <div className="editorial-grid">
          <article className="editorial-panel">
            <Braces size={25} aria-hidden="true" />
            <h3>Published contracts</h3>
            <p>
              Explore the existing recipe, food-persona, diet, offer, operations
              and traceability contracts. Check the specific schema version and
              the terms governing your use.
            </p>
            <a className="text-link" href="https://spec.librekitchen.org">
              Read the specifications <ArrowUpRight size={15} aria-hidden="true" />
            </a>
          </article>
          <article className="editorial-panel">
            <BookOpen size={25} aria-hidden="true" />
            <h3>Evidence travels with data</h3>
            <p>
              Preserve source identifiers, versions, attribution and the scope of
              each review. Structural validation is different from a kitchen
              trial or specialist review.
            </p>
            <Link className="text-link" href="/transparency">
              Understand our approach <ArrowUpRight size={15} aria-hidden="true" />
            </Link>
          </article>
          <article className="editorial-panel">
            <Network size={25} aria-hidden="true" />
            <h3>Private operations stay private</h3>
            <p>
              Kitchen workflows use authorized workspace access. Personal needs,
              operational events and customer records are not automatically
              contributions to the public commons.
            </p>
            <Link className="text-link" href="/kitchens">
              Explore kitchen knowledge <ArrowUpRight size={15} aria-hidden="true" />
            </Link>
          </article>
        </div>
      </section>

      <section className="editorial-section" aria-labelledby="sustainability-title">
        <p className="section-eyebrow">SUSTAINING THE COMMONS</p>
        <h2 id="sustainability-title">
          Public access.<br />
          <em>Services that support it.</em>
        </h2>
        <p>
          Our intended foundation model combines public exploration with paid
          services for organizations that need higher volumes, curated feeds,
          verification and support. Commercial access does not change the
          underlying rights attached to a dataset.
        </p>
        <div className="page-actions">
          <Link className="button-primary" href="/contribute">
            Prepare a partnership brief <ArrowUpRight size={16} aria-hidden="true" />
          </Link>
          <Link className="text-link" href="/transparency">
            Read our commitments <ArrowUpRight size={16} aria-hidden="true" />
          </Link>
        </div>
      </section>
    </div>
  );
}
