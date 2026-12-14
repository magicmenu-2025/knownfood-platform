import Link from "next/link";
import { SearchBox } from "./SearchBox";
import { STREAM_URL, contactHref } from "@/lib/site";
import { Facets } from "./home-diagrams";
import { SectionHead } from "@/components/editorial";

export function FoundationHome() {
  return (
    <div className="editorial">
      {/* Hero */}
      <section className="editorial-wrap pb-14 pt-10 md:pb-20 md:pt-16">
        <p className="eyebrow">Food-as-Medicine · Hospitality SaaS · Food AI</p>
        <h1 className="t-hero mt-5">The Connected <span className="grad">Food Intelligence API.</span></h1>
        <p className="t-lede mt-8">Explore food data, computable recipes, clinical diet protocols and kitchen physics. Paid API plans include multi-tenant SaaS caching rights. Explore all four libraries through the REST API or the hosted MCP server.</p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link className="btn" href="/developers">Get Commercial API Key</Link>
          <a className="btn btn-line" href="#founding-partner">Book a Founding Partner Pilot</a>
        </div>
        <div className="label knownfood-surface mt-8"><SearchBox instant includeSpecs /></div>
      </section>
      <section className="editorial-wrap pb-14" aria-label="Four libraries">
        <Facets />
        <div className="editorial-grid">
          <article className="editorial-panel d-food"><h2>Food Ground Truth</h2>
            <p>Retail and foodservice SKUs, case-to-serving pack math, six-state allergen evidence and usable-unit price bands. Explore the Stack 2 specifications and the roadmap for federal UPF markers, FSMA 204 traceability and FDA/FSIS recalls.</p>
            <Link href="/food">Explore products →</Link> · <Link href="/specs">Search specifications →</Link></article>
          <article className="editorial-panel d-recipes"><h2>Computable Recipes &amp; Clinical Diets</h2>
            <p>Follow executable recipe DAGs and test diabetic, cardiac and renal ESKD protocol conflicts. Cooked-nutrition analysis using USDA cooking yields and nutrient retention is in the launch sprint.</p>
            <Link href="/recipes">Browse recipes →</Link> · <Link href="/diets">Test diet protocols →</Link></article>
          <article className="editorial-panel d-kitchens"><h2>Kitchen Physics &amp; Execution</h2>
            <p>Model a Kitchen Twin, inspect FDA Food Code HACCP critical control points, FoodKeeper shelf life, thermal proofs and FHIR R4 intake export. Real-time probe telemetry is reserved at <code>{STREAM_URL}</code>.</p>
            <Link href="/kitchens">Explore kitchen execution →</Link></article>
          <article className="editorial-panel d-physics"><h2>Knowing Physics</h2>
            <p>Trace recipe operations, simulate heat transfer and compare five worked culinary audits against the Stack 2 specifications.</p>
            <Link href="/physics">Open the physics workbench →</Link></article>
        </div>
      </section>
      <section id="founding-partner" className="band">
        <div className="editorial-wrap py-16">
          <SectionHead eyebrow="30-day Founding Design Partner program" title="Building in Food-as-Medicine, Hospitality Back-of-House SaaS, or Food AI?">
            Lock in a Founding Design Partner slot ($750/mo or $5,500/yr prepaid) including commercial caching &amp; redistribution rights, direct engineering Slack access, and custom crosswalk onboarding for your top 1,000 SKUs.
          </SectionHead>
          <div className="page-actions"><a className="btn" href={contactHref("Knowing.Food Founding Partner Pilot")}>Book a Founding Partner Pilot</a>
            <a className="link" href={contactHref("48-Hour SKU / Recipe Benchmark")}>Send us 25 of your ugliest distributor SKUs or 5 clinical recipes for a free 48-hour benchmark →</a></div>
          <p className="t-small mt-4">Send shareable product identifiers or de-identified recipes. Keep invoices, contract prices and patient information with your organization.</p>
        </div>
      </section>
    </div>
  );
}
