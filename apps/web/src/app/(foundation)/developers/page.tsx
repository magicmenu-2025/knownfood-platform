import type { Metadata } from "next";
import Link from "next/link";
import { ArrowUpRight, BookOpen, Braces, Database, Network } from "lucide-react";
import { ApiExplorer } from "@/components/api-explorer";
import { backend } from "@/lib/server";
import { Console } from "@/components/Console";
import { origin } from "@/lib/api";

export const dynamic = "force-dynamic";
export const metadata: Metadata = {
  title: "Developers and pricing",
  description:
    `Explore the ${SITE_NAME} food API and the recipe and kitchen API. Compare plans and generate a free evaluation key.`,
  alternates: { canonical: "/developers" },
};

import { SITE_NAME, contactHref } from "@/lib/site";
import { foodPlans, commercialTerms, evaluationRights } from "@/lib/food-plans";

export default function DevelopersPage() {
  return (
    <div className="editorial editorial-wrap foundation-page py-12 md:py-16">
      <p className="page-kicker eyebrow">FOR DEVELOPERS & DATA PARTNERS</p>
      <h1 className="editorial-title t-h1">
        Build on knowledge.<br />
        <em>Keep its source in sight.</em>
      </h1>
      <p className="editorial-lead t-lede">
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
            batch SKU resolution through the {SITE_NAME} food API.
          </p>
          <code>{origin()}</code>
          <div className="page-actions">
            <a className="prose-link" href="#food-access">
              API keys & plans <ArrowUpRight size={16} aria-hidden="true" />
            </a>
            <a className="prose-link" href={new URL("/docs", origin()).href}>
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
            <a className="prose-link" href="https://api.librekitchen.org/docs">
              LibreKitchen documentation <ArrowUpRight size={16} aria-hidden="true" />
            </a>
          </div>
        </article>
      </div>

      <section className="editorial-section" aria-labelledby="public-api-title">
        <p className="section-eyebrow eyebrow">A SMALL REQUEST. A USEFUL CONNECTION.</p>
        <h2 className="t-h2" id="public-api-title">Explore the public APIs.</h2>
        <p>
          This explorer makes read-only requests to the current services. Results
          retain their reported evidence and verification status.
        </p>
        <ApiExplorer foodOrigin={origin()} recipeOrigin={backend()} />
      </section>

      <section className="editorial-section" id="food-access" aria-labelledby="food-access-title">
        <p className="section-eyebrow eyebrow">FOOD API ACCESS</p>
        <h2 className="t-h2" id="food-access-title">
          From a first request<br />
          <em>to food operations at scale.</em>
        </h2>
        <p>
          Start with a free evaluation key. For a paid plan, <a className="prose-link" href={contactHref(`${SITE_NAME} API plans`)}>talk to us</a>.
        </p>
        <p className="border-l-4 border-ink bg-wash p-5">{commercialTerms}</p>
        <div className="knownfood-surface">
          <div className="tiers" aria-label={`Published ${SITE_NAME} API plans`}>
            {foodPlans.map(plan => (
              <article className="panel" key={plan.id}>
                <h3>{plan.name}</h3>
                <strong>{plan.price}</strong>
                <p>{plan.allowance}</p>
                <p>{plan.terms}</p>
                {plan.start === "contact"
                  ? <a className="btn btn-line" href={contactHref(`${SITE_NAME} ${plan.name} plan`)}>Talk to us</a>
                  : <a className="prose-link" href="#evaluation-key">Get a free evaluation key</a>}
              </article>
            ))}
          </div>
          <p>On the food API, one billable request uses one credit. Issuing a key and checking usage are free.</p>
          <p>Paid plans are set up by our team. Self-serve checkout is not available yet.</p>
          <p>Product data sheets on this site are free to read.</p>
          <div id="evaluation-key"><Console slug="" apiOrigin={origin()} /></div>
        </div>
        <p className="subtle-note">{evaluationRights} Recipe and kitchen workspace keys are issued separately.</p>
        <h3 className="t-h3 mt-8">Every key includes</h3>
        <ul className="content-list">
          <li>Product search with allergen exclusion filters and product data sheets with identifiers, pack hierarchy and storage.</li>
          <li>Ingredient graphs, formulation history and source evidence for fifteen allergens in six states. Missing data stays Unknown.</li>
          <li>Sixteen nutrients per serving and per 100 g, including sodium, potassium and phosphorus.</li>
          <li>Batch resolution of up to 100 lines in order, with the match method and confidence.</li>
          <li>Linked undeclared-allergen recalls and modeled price bands from public benchmarks. These prices are estimates, not quotations.</li>
          <li>Commercial records separated by source rights, and usage reporting for your key.</li>
        </ul>
      </section>

      <section className="editorial-section" aria-labelledby="contracts-title">
        <p className="section-eyebrow eyebrow">INTEROPERABILITY WITH CONTEXT</p>
        <h2 className="t-h2" id="contracts-title">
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
            <a className="prose-link" href="https://spec.librekitchen.org">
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
            <Link className="prose-link" href="/transparency">
              Understand our approach <ArrowUpRight size={15} aria-hidden="true" />
            </Link>
          </article>
          <article className="editorial-panel">
            <Network size={25} aria-hidden="true" />
            <h3>Private operations stay private</h3>
            <p>
              Kitchen workflows use authorized workspace access. Personal needs,
              operational events and customer records are not automatically
              contributions to the libraries.
            </p>
            <Link className="prose-link" href="/kitchens">
              Explore kitchen knowledge <ArrowUpRight size={15} aria-hidden="true" />
            </Link>
          </article>
        </div>
      </section>

      <section className="editorial-section" aria-labelledby="roadmap-title">
        <p className="eyebrow">Coming next</p>
        <h2 className="t-h2" id="roadmap-title">Where the graph is heading.</h2>
        <p>These are planned. None is available yet.</p>
        <ul className="divide-y">
          {[
            "POST /v1/recipes/analyze: cooked-recipe nutrition from USDA cooking yields and nutrient retention factors, with HACCP steps and as-purchased and edible-portion costing",
            "An MCP server for AI agents",
            "Ultra-processed food (UPF) markers from the ingredient tree",
            "FSMA 204 Food Traceability List flags on products",
            "Renal and cardiac diet facets on products",
            "Bulk snapshots for enterprise sync",
            "Label-photo extraction, with API credits for contributors",
            "Self-serve checkout, prepaid balances and daily caps",
          ].map(item => <li className="flex items-start justify-between gap-4 py-4" key={item}>{item}<span className="chip">Planned</span></li>)}
        </ul>
        <a className="btn" href={contactHref(`${SITE_NAME} roadmap`)}>Talk to us about the roadmap</a>
      </section>
    </div>
  );
}
