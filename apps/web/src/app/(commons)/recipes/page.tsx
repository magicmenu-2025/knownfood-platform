import { API_ORIGIN } from "@/lib/site";
import { SITE_NAME } from "@/lib/site";
import { editorialMetadata } from "@/lib/site";
import { Catalog } from "@/components/catalog";
import { PublicPage } from "@/lib/public-pages";
export const metadata = editorialMetadata(
  "/recipes", "Knowing Recipes — Recipes and flow diagrams",
  "Browse recipes as step-by-step flow diagrams. Follow ingredients through preparation, check yields and compare recipe versions.",
);
import { LibraryHero, OtherLibraries, PageNav, Anchor, ToolLink } from "@/components/library-landing";
import { SectionHead } from "@/components/editorial";
import { ApiBlock, type Endpoint } from "@/components/api-summary";
const TIERS: [string, string, string][] = [
  ["Draft", "Ingredient concepts not yet resolved against the food index.", "Tier 0"],
  ["Lint verified", "Zero lint errors: steps in order, sub-recipes pinned by version and hash, yields and mass balance checked, every ingredient resolved.", "Tier 1"],
  ["Telemetry proven", "Cooked in a kitchen whose sensors proved each critical temperature for the full hold.", "Tier 2"],
  ["Attested", "Signed by a registered reviewer with an Ed25519 key over the exact content hash.", "Tier 3"],
]
const CHANNELS: [string, string][] = [
  ["Government and public collections", "The starting corpus: large-batch recipes written for military, school and child-nutrition foodservice."],
  ["Contributing kitchens", "Senior living, hospitals, camps, universities and community kitchens share the recipes they cook every week."],
  ["Food manufacturers", "Recipes that show how a product is used, contributed under an explicit license and linked to the product record."],
  ["Commissioned work", "Chefs and registered dietitians fill gaps such as texture-modified meals, multiple-allergen adaptations and standard sauces."],
  ["Openly licensed recipes", "Open cookbook projects, research datasets and community contributions, CC0 and CC BY preferred."],
  ["Independently developed", `Traditional dishes belong to everyone. ${SITE_NAME} develops, tests and documents its own formulations.`],
]

const ENDPOINTS: Endpoint[] = [
  ["GET", "/v1/dags", "Public", "Search recipes by text, minimum trust tier and free_from_allergens. Every requested allergen must roll up to FREE_FROM."],
  ["GET", "/v1/dags/{slug_or_id}", "Public", "One recipe, at any semver, scaled to servings, with sub-recipes expanded on request."],
  ["POST", "/v1/dags/{id}/forks", "Key", "Fork a recipe under a new slug."],
  ["POST", "/v1/dags/{id}/pull-requests", "Key", "Propose a revision; the owner merges with a three-way merge."],
  ["GET", "/v1/revisions/{id}/verify", "Public", "Recompute the content hash and check attestations."],
  ["GET", "/v1/diets", "Public", "Versioned diet protocols with rules, citations and signatures."],
  ["POST", "/v1/diets/check-conflicts", "Key", "Return incompatible protocol bounds with both source URIs."],
  ["POST", "/v1/compile/evaluate", "Key", "Adapt a recipe to a persona token: swaps, texture, nutrient checks and sourcing."],
]

export default function RecipesPage() {
  return (
    <div className="editorial d-recipes">
      <LibraryHero
        index="2"
        name="Knowing Recipes"
        question="How can food be combined into meals?"
        lede="Each recipe has a flow diagram that shows how ingredients come together, which steps happen in order, and what equipment each step uses. The technical term for this diagram is a graph."
        facts={[
          ["Recipe standard", "dag/v1"],
          ["Trust tiers", "0 to 3"],
        ]}
      />
      <PageNav items={[[ "Recipe catalog", "catalog" ], ["Diet protocols", "protocols"], ["Trust tiers", "trust"], ["Sources and rights", "sources"], ["API", "api"]]} />
      <section id="catalog" className="catalog-tool">
        <PublicPage catalog paths={["diets"]}><Catalog /></PublicPage>
      </section>
      <div id="protocols" className="editorial-wrap pb-12">
        <ToolLink href="/diets" title="Explore diet protocols">Compare protocol bounds and check constraints. Open any recipe in the catalog for its flow diagram, adaptations and revision history.</ToolLink>
      </div>
      <section className="band">
        <div className="editorial-wrap py-16 md:py-24">
          <Anchor id="trust" />
          <div className="grid gap-10 lg:grid-cols-12 lg:gap-14">
            <div className="lg:col-span-5">
              <p className="eyebrow">Trust tiers</p>
              <h2 className="t-h2 mt-4">Verified for what, exactly?</h2>
              <p className="t-lede mt-4" style={{ color: "var(--band-muted)" }}>
                A structurally valid graph, a measured kitchen run and a signed review are different claims. Each recipe
                states which one it has earned.
              </p>
            </div>
            <ol className="lg:col-span-7">
              {TIERS.map(([name, d, t], i) => (
                <li key={name} className="grid grid-cols-[3rem_1fr] gap-x-4 border-t py-4" style={{ borderColor: "var(--band-line)" }}>
                  <span className="font-display text-[2.4rem] font-[850] leading-[0.85] num" style={{ fontStretch: "75%", color: "var(--saffron)" }}>
                    {i}
                  </span>
                  <span>
                    <span className="t-mono" style={{ color: "var(--band-muted)" }}>
                      {t}
                    </span>
                    <h3 className="t-h3">{name}</h3>
                    <p className="t-small mt-1" style={{ color: "var(--band-muted)" }}>
                      {d}
                    </p>
                    <span className="mt-3 flex gap-1" aria-hidden="true">
                      {[1, 2, 3].map((j) => (
                        <span key={j} className="h-[6px] w-10" style={{ background: j <= i ? "var(--saffron)" : "var(--band-line)" }} />
                      ))}
                    </span>
                  </span>
                </li>
              ))}
            </ol>
          </div>
        </div>
      </section>

      <section className="bg-wash">
        <div className="editorial-wrap py-16 md:py-24">
          <SectionHead id="sources" eyebrow="Sources and rights" title="Recipe sources and rights">
            The library starts with recipes written for feeding many people at once. Every source is reviewed for rights
            before anything is ingested.
          </SectionHead>
          <ol className="mt-10 grid gap-x-10 md:grid-cols-2">
            {CHANNELS.map(([t, d], i) => (
              <li key={t} className="border-t border-ink py-4">
                <div className="flex items-baseline gap-3">
                  <span className="t-mono text-mute">0{i + 1}</span>
                  <h3 className="t-h3">{t}</h3>
                </div>
                <p className="mt-1 text-mute">{d}</p>
              </li>
            ))}
          </ol>
          <div className="mt-8 grid gap-6 lg:grid-cols-3">
            <div className="border-t-[9px] border-div bg-surface p-4">
              <h3 className="t-h4">Collected</h3>
              <p className="t-small mt-1 text-mute">Ingredient lists, quantities and ratios, temperatures and times, the sequence of operations, equipment, batch size and yield.</p>
            </div>
            <div className="border-t-[9px] border-ink bg-surface p-4">
              <h3 className="t-h4">Left with the author</h3>
              <p className="t-small mt-1 text-mute">Headnotes and narrative, photographs and video, a cookbook’s selection and arrangement, and confidential formulations.</p>
            </div>
            <div className="border-t-[9px] border-saffron bg-surface p-4">
              <h3 className="t-h4">Licensed openly</h3>
              <p className="t-small mt-1 text-mute">Separately licensed demonstration recipes are excluded from commercial redistribution. Contributions keep their attribution, and share-alike terms travel with every fork.</p>
            </div>
          </div>
          <p className="t-small mt-6 max-w-[44rem] text-mute">
            Under U.S. law, ingredient lists and plain functional directions generally fall outside copyright. Converting a
            recipe into a graph does not replace the rights review.
          </p>
        </div>
      </section>

      <section className="editorial-wrap py-16 md:py-24">
        <SectionHead id="api" eyebrow="For developers" title="Recipe API endpoints">
          Reading is public and metered by address. Writes, forks and persona evaluation need a key.
        </SectionHead>
        <div className="mt-10">
          <ApiBlock base={API_ORIGIN} endpoints={ENDPOINTS} examples={[
            ["Catalog", "/v1/dags?limit=5"], ["Protocols", "/v1/diets"],
          ]} />
        </div>
      </section>

      <section className="editorial-wrap"><a className="link" href="/pairing#composer">Compose sides &amp; plating spec →</a></section><OtherLibraries current="recipes" />
    </div>
  )
}
