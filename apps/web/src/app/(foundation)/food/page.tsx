import { API_ORIGIN, SITE_NAME, editorialMetadata } from "@/lib/site";
export const revalidate = 60;
export const metadata = editorialMetadata(
  "/food", `${SITE_NAME} — Ingredients, products and sources`,
  "Explore food product identities, ingredients, nutrition, allergen evidence and sourcing across retail and commercial foodservice.",
);

import { FoodHero, FoodRecalls } from "@/components/food-feed";
import { OtherLibraries, PageNav } from "@/components/library-landing";
import { SectionHead } from "@/components/editorial";
import { ApiBlock, type Endpoint } from "@/components/api-summary";
import Link from "next/link";
import { type Stats, type Recall } from "@/lib/api";
import { api } from "@/lib/catalog-server";
import { SearchBox } from "@/components/SearchBox";
import { AllergenStatesTable } from "@/components/allergen-states-table";
import { PackDecoder } from "@/components/pack-decoder";
import { foodPlans, evaluationRights } from "@/lib/food-plans";
const SHEET: [string, string][] = [
  ["Identifiers", "GTIN-14, GTIN-12 UPC, manufacturer item number, USDA FDC ID and USDA CN number. Leading zeros are kept, and item numbers are scoped to their manufacturer."],
  ["Item domain", "Food, beverage, supplement, or non-food disposable, chemical or equipment. Retail and foodservice are separate flags."],
  ["Packaging", "Case, inner pack, consumer unit and serving, with pricing, sales and each units, catch weight, gross and net weight."],
  ["Storage", "Ambient, refrigerated or frozen, with a temperature range in °F and handling flags such as dairy, raw and UHT."],
  ["Nutrition", "Sixteen nutrients per serving and per 100 g, including potassium and phosphorus. Measured zeros stay zero; unknowns stay empty."],
  ["Formulation", "Immutable versions with a content hash and effective dates. A new label creates a successor; history is never overwritten."],
  ["Ingredient graph", "The ingredient statement as an ordered tree, with shared sub-ingredients and USDA links where they exist."],
  ["Price bands", "Modeled low, mid and high estimates by channel, unit and region, with confidence, method and as-of date."],
]

const RIGHTS: [string, string, string][] = [
  ["PUBLIC_DOMAIN_US_GOV", "U.S. government data", "USDA FoodData Central, USDA CN labels and Food Buying Guide yields, FDA enforcement reports, BLS and AMS price series."],
  ["PUBLIC_FACTUAL_CLEAN", "Public facts", "Factual product information that carries no restriction on reuse."],
  ["BRAND_CONTRIBUTED_COMMERCIAL", "Brand contributions", "Specifications a manufacturer submits under an explicit license to publish and transform."],
  ["ODBL_SHARE_ALIKE_ISOLATED", "Share-alike, kept apart", "Open Food Facts records live in a separate schema and reach a caller only on request, with attribution."],
]

const ENDPOINTS: Endpoint[] = [
  ["GET", "/v1/search", "Public", "Ranked search with channel, domain, category and allergen filters. Repeat exclude_allergens; add allow_nii=true to accept NII."],
  ["GET", "/v1/products/{id_or_slug}", "Public", "The canonical product data sheet."],
  ["GET", "/v1/products/{id}/graph", "Public", "Ingredient graph with USDA links and allergen evidence references."],
  ["GET", "/v1/products/{id}/versions", "Public", "Formulation history."],
  ["GET", "/v1/recalls", "Public", "Active undeclared-allergen recalls, by allergen or product."],
  ["POST", "/v1/resolve/batch", "API key", "Resolve a batch of product identifiers in request order."],
  ["POST", "/v1/reviews", "RD key", "A dietitian's review creates a successor formulation and an audit record."],
  ["POST", "/v1/keys", "Public", "Issue a free key. The plaintext is shown once."],
]

export default async function Food() {
  const [stats, response] = await Promise.all([
    api<Stats>("/v1/stats", 60).catch(() => null),
    api<{ results: (Recall & { undeclared_allergens?: string[] })[] }>("/v1/recalls?limit=4&offset=0", 60).catch(() => null),
  ]);
  return (
    <div className="editorial d-food">
      <FoodHero initial={stats} />
      <div className="editorial-wrap py-6"><p>GS1 Digital Link <code>/01/{"{gtin}"}</code> resolves a product to its evidence. The commercial roadmap adds federal UPF markers and FSMA 204 traceability.</p>
        <a className="btn mt-4" href="/developers">Query 400K+ SKUs via /v1/resolve/batch →</a>
        <p className="t-small">Catalog coverage target. The indexed count above comes from the connected API.</p></div>
      <PageNav
        items={[
          ["Food index", "index"],
          ["Allergen states", "states"],
          ["Recall alerts", "recalls"],
          ["Data sheet", "sheet"],
          ["Sources and rights", "rights"],
          ["API", "api"],
        ]}
      />

      <section className="bg-wash">
        <div className="editorial-wrap py-16 md:py-24">
          <SectionHead id="index" eyebrow="Food index" title="Every product, with its evidence.">
            Search retail and foodservice records, exclude allergens, and open the data sheet behind each one.
          </SectionHead>
          <div className="mt-10">
            <div className="label knownfood-surface"><SearchBox instant />
              <div className="mt-4 flex flex-wrap gap-2">{[
                ["All", "/search"], ["Retail", "/search?channel=retail"], ["Commercial foodservice", "/search?channel=foodservice"], ["Recall information", "/search?view=recalls"],
              ].map(([name, url]) => <Link key={url} className="chip" href={url}>{name}</Link>)}</div>
            </div>
          </div>
        </div>
      </section>

      <section className="editorial-wrap py-16 md:py-24">
        <div className="grid gap-10 lg:grid-cols-12 lg:gap-14">
          <div className="lg:col-span-4">
            <SectionHead id="states" eyebrow="Allergen evidence" title="Allergen states on food products">
              A missing statement is recorded as unknown and never displayed as absent.
            </SectionHead>
          </div>
          <div className="min-w-0 lg:col-span-8">
            <AllergenStatesTable />
            <ul className="mt-6 grid gap-4 sm:grid-cols-3">
              {[
                ["Fifteen allergens", "The US Big 9, plus gluten, sulfites, mustard, celery, lupin and molluscs."],
                ["No silent upgrades", "Not intentionally included, not known and blank never become verified free-from."],
                ["Reviewed, then versioned", "A dietitian’s review of affirmative evidence creates a new formulation and an audit record."],
              ].map(([t, d]) => (
                <li key={t} className="border-t-4 border-div pt-3">
                  <h3 className="t-h4">{t}</h3>
                  <p className="t-small mt-1 text-mute">{d}</p>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <FoodRecalls initial={response?.results ?? null} />

      <section className="editorial-wrap py-16 md:py-24">
        <div className="grid gap-10 lg:grid-cols-12 lg:gap-14">
          <div className="lg:col-span-7">
            <SectionHead id="sheet" eyebrow="Product data sheet" title="About the product" />
            <ul className="mt-8">
              {SHEET.map(([t, d], i) => (
                <li key={t} className="grid grid-cols-[2.2rem_1fr] gap-x-3 border-t border-ink py-4 sm:grid-cols-[2.2rem_9rem_1fr]">
                  <span className="t-mono text-mute">{String(i + 1).padStart(2, "0")}</span>
                  <h3 className="t-h4 text-[1.05rem]">{t}</h3>
                  <p className="t-small col-start-2 text-mute sm:col-start-3">{d}</p>
                </li>
              ))}
            </ul>
          </div>
          <div className="lg:col-span-5">
            <div className="lg:sticky lg:top-24">
              <PackDecoder />
            </div>
          </div>
        </div>
      </section>

      <section className="bg-wash">
        <div className="editorial-wrap py-16 md:py-24">
          <SectionHead id="rights" eyebrow="Sources and rights" title="Every source is classified before it enters.">
            Each record keeps its source system, URL, license, retrieval time and checksum. Evidence is append-only.
          </SectionHead>
          <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {RIGHTS.map(([code, t, d]) => (
              <div key={code} className="flex flex-col border-t-[9px] border-div bg-surface p-4">
                <p className="t-mono break-all text-[0.66rem] text-mute">{code}</p>
                <h3 className="t-h3 mt-2">{t}</h3>
                <p className="t-small mt-2 text-mute">{d}</p>
              </div>
            ))}
          </div>
          <div className="mt-8 grid gap-6 lg:grid-cols-2">
            <div className="border-l-[6px] border-flag bg-surface p-5">
              <h3 className="t-h4">Never ingested</h3>
              <p className="t-small mt-1 text-mute">
                Private distributor catalogs, proprietary distributor data dumps and customer invoice prices, in any form.
                Price bands are modeled from public benchmarks.
              </p>
            </div>
            <div className="border-l-[6px] border-ink bg-surface p-5">
              <h3 className="t-h4">No pay for placement</h3>
              <p className="t-small mt-1 text-mute">
                Partnerships never influence a nutrition, safety or product suitability assessment. Manufacturers
                contribute under an explicit license, and attribution travels with the record.
              </p>
            </div>
          </div>
        </div>
      </section>

      <section className="editorial-wrap py-16 md:py-24">
        <SectionHead id="api" eyebrow="Food API" title="Build on the index.">
          The same records, over HTTPS. Reading is public; batch resolution and reviews need a key.
        </SectionHead>
        <div className="mt-10">
          <ApiBlock base={API_ORIGIN} endpoints={ENDPOINTS} examples={[
            ["Search", "/v1/search?q=tomato&limit=5"], ["Stats", "/v1/stats"], ["Recalls", "/v1/recalls?limit=5"],
          ]} />
        </div>
        <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {foodPlans.map(({ name, price, allowance }) => (
            <div key={name} className="border-t-4 border-ink pt-3">
              <p className="eyebrow">{name}</p>
              <p className="font-display text-[2rem] font-[850] leading-tight" style={{ fontStretch: "78%" }}>
                {price}
              </p>
              <p className="t-small text-mute">{allowance}</p>
            </div>
          ))}
        </div>
        <p className="t-small mt-6 max-w-[42rem] text-mute">
          {evaluationRights}
        </p>
      </section>

      <OtherLibraries current="food" />
    </div>
  )
}
