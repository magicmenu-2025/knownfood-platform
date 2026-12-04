import type { Metadata } from "next";
export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Knowing Food — Ingredients, products and sources", description: "Explore food product identities, ingredients, nutrition, allergen evidence and sourcing across retail and commercial foodservice.", alternates: { canonical: "/food" } };

import { LibraryHero, OtherLibraries, PageNav } from "@/components/library-landing";
import { SectionHead } from "@/components/editorial";
import { ApiBlock, type Endpoint } from "@/components/api-summary";
import Link from "next/link";
import { api, recallLabel, recallSource, type Stats, type Recall } from "@/lib/api";
import { SearchBox } from "@/components/SearchBox";
import { PackDecoder } from "@/components/pack-decoder";
import { foodPlans } from "@/lib/food-plans";
// The public contract distinguishes each cross-contact state and never infers absence.
const STATES = [
  ["contains", "Contains", "Declared on the label or by the supplier."],
  ["may", "May contain · shared equipment", "Made on equipment that also handles the allergen."],
  ["may", "May contain · shared facility", "Made in a facility that also handles the allergen."],
  ["nii", "Not intentionally included", "Not an ingredient. Cross-contact is not verified."],
  ["free", "Verified free-from", "Affirmative reviewed or brand-attested evidence."],
  ["unknown", "Unknown", "Insufficient data. Never treated as free-from."],
] as const;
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
  const facts: [string, string][] = [];
  if (stats) {
    if (Number.isFinite(stats.indexed_skus)) facts.push(["Indexed products", stats.indexed_skus.toLocaleString("en-US")]);
    if (Number.isFinite(stats.active_recalls)) facts.push(["Active allergen recalls", stats.active_recalls.toLocaleString("en-US")]);
  }
  facts.push(["Allergens assessed", "15 per product"]);
  const recalls = response?.results ?? [];

  return (
    <div className="editorial d-food">
      <LibraryHero
        index="1"
        name="Knowing Food"
        question="What is food, and where can we obtain it?"
        lede="Knowing Food is the public index of what is sold through stores and foodservice distributors: what each product is, what it contains, how it is packed, and where every fact came from."
        facts={facts}
      />
      <PageNav
        items={[
          ["Food index", "index"],
          ["Allergen states", "states"],
          ...(recalls.length ? [["Recall alerts", "recalls"] as [string, string]] : []),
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
            <SectionHead id="states" eyebrow="Allergen evidence" title="Six states. Unknown is one of them.">
              A missing statement is recorded as unknown and never displayed as absent.
            </SectionHead>
          </div>
          <div className="min-w-0 lg:col-span-8">
            <div className="scroll-x">
              <table className="ktable" style={{ minWidth: "34rem" }}>
                <thead>
                  <tr>
                    <th>State</th>
                    <th>Meaning</th>
                    <th style={{ textAlign: "center" }}>Strict</th>
                    <th style={{ textAlign: "center" }}>With NII</th>
                  </tr>
                </thead>
                <tbody>
                  {STATES.map(([state, label, note]) => (
                    <tr key={label}>
                      <td>
                        <span className="flex items-center gap-2">
                          <span aria-hidden="true" className={`state-swatch badge ${state}`} />
                          {label}
                        </span>
                      </td>
                      <td style={{ fontWeight: 400, color: "var(--muted)" }}>{note}</td>
                      <td style={{ textAlign: "center" }}>{state === "free" ? "Passes" : "–"}</td>
                      <td style={{ textAlign: "center" }}>{state === "free" || state === "nii" ? "Passes" : "–"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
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

      {recalls.length > 0 && <section id="recalls" className="band">
        <div className="editorial-wrap py-16 md:py-24">
          <p className="eyebrow">Recall alerts</p><h2 className="t-h2 mt-3">Active allergen recalls</h2>
          <ul className="mt-8">{recalls.map(r => <li key={r.id} className="border-t border-bandline py-4">
            <p className="t-mono text-bandmute">{[r.report_date, r.classification].filter(Boolean).join(" · ")}</p>
            <h3 className="t-h3 mt-2">{recallSource(r) ? <a className="underline" href={recallSource(r)}>{recallLabel(r)}</a> : recallLabel(r)}</h3>
            <p className="mt-2">{r.reason_for_recall}</p>
            {r.undeclared_allergens?.length ? <ul aria-label="Undeclared allergens" className="mt-3 flex flex-wrap gap-2">
              {r.undeclared_allergens.map(allergen => <li className="chip border-bandmute text-bandink" key={allergen}>{allergen.replaceAll("_", " ")}</li>)}
            </ul> : null}
          </li>)}</ul><Link className="link mt-6" href="/search?view=recalls">View recall information →</Link>
        </div>
      </section>}

      <section className="editorial-wrap py-16 md:py-24">
        <div className="grid gap-10 lg:grid-cols-12 lg:gap-14">
          <div className="lg:col-span-7">
            <SectionHead id="sheet" eyebrow="Product data sheet" title="Everything a kitchen needs to know about one item." />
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
          <ApiBlock base="https://api.knownfood.org" endpoints={ENDPOINTS} examples={[
            ["Search", "/v1/search?q=tomato&limit=5"], ["Stats", "/v1/stats"], ["Recalls", "/v1/recalls?limit=5"],
          ]} />
        </div>
        <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {foodPlans.map(([n, p, d]) => (
            <div key={n} className="border-t-4 border-ink pt-3">
              <p className="eyebrow">{n}</p>
              <p className="font-display text-[2rem] font-[850] leading-tight" style={{ fontStretch: "78%" }}>
                {p}
              </p>
              <p className="t-small text-mute">{d}</p>
            </div>
          ))}
        </div>
        <p className="t-small mt-6 max-w-[42rem] text-mute">
          An API key grants access to the service; it does not change a record’s license. Check each source’s terms before
          you display, adapt or redistribute its material.
        </p>
      </section>

      <OtherLibraries current="food" />
    </div>
  )
}
