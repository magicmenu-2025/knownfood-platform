import {Composer, Labs} from "@/components/plating/workbench";
import "@/components/plating/plating.css";
import { ApiExplorer } from "@/components/api-explorer";
import { Console } from "@/components/Console";
import { foodPlans, commercialTerms } from "@/lib/food-plans";
import { API_ORIGIN, MCP_URL, contactHref, editorialMetadata } from "@/lib/site";

export const dynamic = "force-dynamic";
export const metadata = editorialMetadata("/developers", "Commercial API plans and MCP", "Compare credit pricing and connect product, recipe and kitchen software with one Knowing.Food API key.");

const weights = [
  ["1 credit", "Single product, GTIN, GS1 Digital Link, specification or recall lookup"],
  ["2 credits", "Faceted search, ingredient DAG or version history"],
  ["1 credit per item (minimum 2)", "POST /v1/resolve/batch · up to 100 SKU lines"],
  ["5 credits", "POST /v1/recipes/analyze · Launching in 30-Day Sprint"],
  ["10 credits", "POST /v1/ingest/label-photo · Planned. Commercial Contribute-to-Earn waiver: 0 credits for missing SKUs or records over 180 days stale."],
];
const routes = [
  ["Food & specifications", "/v1/products/* · /v1/search · /v1/resolve/batch · /v1/gs1/01/{gtin} · /v1/recalls · /v1/specs/*"],
  ["Recipes & clinical diets", "/v1/dags/* · /v1/dags/synthesize · /v1/diets/*"],
  ["Culinary physics", "/v1/physics/audit · /v1/physics/simulate · /v1/physics/diagnose-taste"],
  ["Kitchen planning & execution", "/v1/twins · /v1/runs/* · /v1/telemetry/ingest"],
];

export default function DevelopersPage() {
  const desktop = { mcpServers: { knowingfood: {
    url: MCP_URL, headers: { Authorization: "Bearer YOUR_KEY" },
  } } };
  return <div className="editorial editorial-wrap foundation-page py-12 md:py-16">
    <header><p className="eyebrow">Developer access</p><h1 className="t-h1">Commercial API plans</h1>
      <p className="t-lede">Request a scoped evaluation key at <code>POST /v1/keys</code> and send <code>Authorization: Bearer YOUR_KEY</code>.</p></header>
    <section id="food-access" className="editorial-section">
      <h2 className="t-h2">Plans and credits</h2>
      <p className="border-l-4 border-ink bg-wash p-5"><strong>Clean-Room Commercial Caching &amp; Multi-Tenant SaaS Redistribution Included on All Paid Plans — Zero ODbL Share-Alike Risk.</strong></p>
      <div className="knownfood-surface"><div className="tiers">{foodPlans.map(plan => <article className="panel" key={plan.id}>
        <h3>{plan.name}</h3><strong>{plan.price}</strong><p>{plan.allowance}</p><p>{plan.terms}</p>
        {plan.start === "self_serve" ? <a className="btn" href="#evaluation-key">Get a sandbox key</a>
          : <a className="btn btn-line" href={contactHref("Knowing.Food " + plan.name)}>Talk to us</a>}
      </article>)}</div></div>
      <p>MagicMenu, Inc. signs contracts, sells paid API access and invoices customers through its existing Stripe account. Features marked for rollout are available by pilot agreement.</p>
      <h2 className="t-h2 mt-8">Credit weights</h2>
      <table className="ktable"><thead><tr><th>Cost</th><th>Operation</th></tr></thead><tbody>{weights.map(([cost,operation]) =>
        <tr key={cost}><th scope="row">{cost}</th><td>{operation}</td></tr>)}</tbody></table>
      <p>{commercialTerms}</p>
      <div id="evaluation-key" className="knownfood-surface"><Console slug="" apiOrigin={API_ORIGIN} /></div>
    </section>
    <section className="editorial-section"><h2 className="t-h2">Unified route map</h2>
      <p>Explore the <a href={API_ORIGIN + "/docs"}>Knowing Food API</a> or try the <a href="/physics">physics workbench</a>.</p>
      {routes.map(([name, paths]) => <article key={name}><h3>{name}</h3><code>{paths}</code></article>)}
      <ApiExplorer apiOrigin={API_ORIGIN} />
      <details className="plate-book"><summary>Plating and pairing API explorer</summary><p>Compose and specify cost 3 credits each. Pairing audit costs 2, pass audit costs 5, and simulations and knowledge reads cost 1.</p><a href={API_ORIGIN+"/openapi.json"}>OpenAPI schemas</a><Composer withPlan/><Labs/></details>
    </section>
    <section className="editorial-section"><h2 className="t-h2">Official MCP quickstart</h2>
      <p>Connect a remote HTTP MCP client to <code>{MCP_URL}</code> for food search, recipe auditing, synthesis, taste diagnosis and physics simulation. The plating tools are compose_plate_pairing, audit_plate_pairing, specify_plating_dag, audit_plated_dish, simulate_plating_physics and lookup_debunked_myths.</p>
      <h3>Remote HTTP clients</h3><p>Add this entry to a compatible client such as Cursor’s <code>.cursor/mcp.json</code>.</p>
      <pre className="code"><code>{JSON.stringify(desktop, null, 2)}</code></pre>
      <h3>Codex</h3><p>Set <code>KNOWINGFOOD_API_KEY</code> in your environment and add the hosted server to <code>~/.codex/config.toml</code>.</p>
      <pre className="code"><code>{`[mcp_servers.knowingfood]\nurl = "${MCP_URL}"\nbearer_token_env_var = "KNOWINGFOOD_API_KEY"`}</code></pre>
    </section>
  </div>;
}
