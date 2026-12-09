import { ApiExplorer } from "@/components/api-explorer";
import { Console } from "@/components/Console";
import { foodPlans, commercialTerms } from "@/lib/food-plans";
import { API_ORIGIN, MCP_URL, STREAM_URL, contactHref, editorialMetadata } from "@/lib/site";

export const dynamic = "force-dynamic";
export const metadata = editorialMetadata("/developers", "Commercial API plans and MCP", "Compare credit pricing and connect product, recipe and kitchen software with one Knowing.Food API key.");

const weights = [
  ["1 credit", "Single product, GTIN, GS1 Digital Link or recall lookup. Specification lookup is planned."],
  ["2 credits", "Faceted search, ingredient DAG or version history"],
  ["1 credit per item (minimum 2)", "POST /v1/resolve/batch · up to 100 SKU lines"],
  ["5 credits", "POST /v1/recipes/analyze · Planned rate at launch"],
  ["10 credits", "POST /v1/ingest/label-photo · Planned. Commercial Contribute-to-Earn waiver: 0 credits for missing SKUs or records over 180 days stale."],
];
const routes = [
  ["Food & specifications", "/v1/products/* · /v1/search · /v1/resolve/batch · /v1/gs1/01/{gtin} · /v1/recalls · /v1/specs/*"],
  ["Recipes & clinical diets", "/v1/recipes/* · /v1/recipes/analyze · /v1/diets/*"],
  ["Kitchen planning & execution", "/v1/kitchens/*"],
];

export default function DevelopersPage() {
  const desktop = { mcpServers: { knowingfood: {
    command: "uvx", args: ["knowingfood-mcp"],
    env: { KNOWINGFOOD_API_KEY: "replace-with-your-key", KNOWINGFOOD_API_URL: API_ORIGIN },
  } } };
  return <div className="editorial editorial-wrap foundation-page py-12 md:py-16">
    <header><p className="eyebrow">Developer access</p><h1 className="t-h1">Commercial API plans</h1>
      <p className="t-lede">Use a free evaluation key for food data. Cross-library key access is planned with the unified gateway. Authenticate with <code>X-API-Key</code>.</p></header>
    <section id="food-access" className="editorial-section">
      <h2 className="t-h2">Plans and credits</h2>
      <p className="border-l-4 border-ink bg-wash p-5"><strong>Clean-Room Commercial Caching &amp; Multi-Tenant SaaS Redistribution Included on All Paid Plans — Zero ODbL Share-Alike Risk.</strong></p>
      <div className="knownfood-surface"><div className="tiers">{foodPlans.map(plan => <article className="panel" key={plan.id}>
        <h3>{plan.name}</h3><strong>{plan.price}</strong><p>{plan.allowance}</p><p>{plan.terms}</p>
        {plan.start === "self_serve" ? <a className="btn" href="#evaluation-key">Get a sandbox key</a>
          : <a className="btn btn-line" href={contactHref("Knowing.Food " + plan.name)}>Talk to us</a>}
      </article>)}</div></div>
      <p>MagicMenu, Inc. signs contracts, sells paid API access and invoices customers through its existing Stripe account. We confirm available features and verified credit limits before issuing a manual invoice.</p>
      <h2 className="t-h2 mt-8">Credit weights</h2>
      <table className="ktable"><thead><tr><th>Cost</th><th>Operation</th></tr></thead><tbody>{weights.map(([cost,operation]) =>
        <tr key={cost}><th scope="row">{cost}</th><td>{operation}</td></tr>)}</tbody></table>
      <p>{commercialTerms}</p>
      <div id="evaluation-key" className="knownfood-surface"><Console slug="" apiOrigin={API_ORIGIN} /></div>
    </section>
    <section className="editorial-section"><h2 className="t-h2">Unified route map</h2>
      <p>Planned REST gateway <code>{API_ORIGIN}</code>. The explorer uses the connected services today. Specification, recipe and kitchen namespace aliases and cross-library key authorization roll out with the unified gateway.</p>
      {routes.map(([name, paths]) => <article key={name}><h3>{name}</h3><code>{paths}</code></article>)}
      <p>Reserved real-time telemetry endpoint <code>{STREAM_URL}</code>.</p>
      <ApiExplorer apiOrigin={API_ORIGIN} />
    </section>
    <section className="editorial-section"><h2 className="t-h2">Official MCP quickstart</h2>
      <p>After package publication, run <code>uvx knowingfood-mcp</code>. The hosted MCP endpoint for the gateway rollout is <code>{MCP_URL}</code>. Use your commercial API key.</p>
      <h3>Claude Desktop and Cursor</h3><p>Add this entry to your local Claude Desktop configuration or Cursor’s <code>.cursor/mcp.json</code>.</p>
      <pre className="code"><code>{JSON.stringify(desktop, null, 2)}</code></pre>
      <h3>Codex</h3><p>Set <code>KNOWINGFOOD_API_KEY</code> in your environment and add the hosted server to <code>~/.codex/config.toml</code> after launch.</p>
      <pre className="code"><code>{`[mcp_servers.knowingfood]\nurl = "${MCP_URL}"\nenv_http_headers = { "X-API-Key" = "KNOWINGFOOD_API_KEY" }`}</code></pre>
    </section>
  </div>;
}
