import type { Metadata } from "next";
import Link from "next/link";
import { SITE_NAME } from "@/lib/site";
import { Arrow, SectionHead, Plate } from "@/components/editorial";
import { DivisionIcon, FoundationEmblem } from "@/components/brand-icons";
import { LIBRARIES } from "@/components/libraries";
export const dynamic = "force-dynamic";
export const metadata: Metadata = {title: "The Foundation", description: "Mission, independence, funding and roadmap for the three culinary knowledge libraries.", alternates: {canonical: "/about"}};
type LibId = "food" | "recipes" | "kitchens"

const PRINCIPLES = [
  ["Public benefit comes first", "The foundation has to deliver public benefit in its own right. Its mission is written without reference to any company's commercial success."],
  ["An independent board", "The proposed governance model calls for independent directors. Any agreement with a related company is made at fair market value."],
  ["Open to competitors", "Any organization can license the libraries, including companies that compete with one another."],
  ["No private tools on charitable funds", "Charitable funds are never used to build proprietary technology for a single company."],
  ["No pay for placement", "Sponsorship and partnership never influence a nutrition, safety or product suitability assessment."],
  ["Rights before ingestion", "Every collection and document is reviewed for license, authorship and provenance before it enters a library."],
]

const OWNERSHIP: { who: string; sub: string; color: string; items: string[] }[] = [
  {
    who: "The foundation stewards",
    sub: "Public knowledge and the open format",
    color: "var(--primary)",
    items: ["Canonical food product database", "Canonical recipe database", "Public food and recipe identifiers", "Open recipe interchange format", "Culinary knowledge reference library", "Generalized cooking process data", "Authorized public research benchmarks"],
  },
  {
    who: "Software companies keep",
    sub: "Their own engineering",
    color: "var(--saffron)",
    items: ["Internal ontologies and graph formats", "Compilers and transformation algorithms", "Optimization and scheduling methods", "Prediction models", "Real-time execution engines"],
  },
  {
    who: "Kitchens keep",
    sub: "Their own operations",
    color: "var(--ink)",
    items: ["Production plans", "Execution records", "Resident and employee data", "Purchasing prices", "Any recipe they have not chosen to contribute"],
  },
]

const REVENUE: [string, boolean, boolean, boolean][] = [
  ["Enterprise API access", true, true, true],
  ["Bulk data delivery", true, true, true],
  ["Verification services", true, true, true],
  ["Standardization services", true, true, true],
  ["Manufacturer partnerships", true, true, true],
  ["Research grants", true, true, true],
  ["University partnerships", true, true, true],
  ["Culinary education", false, true, true],
  ["Equipment research", false, false, true],
  ["Institutional benchmarking", false, false, true],
]

const ROADMAP: [string, string, string][] = [
  ["Data", "Build a rights-aware source registry", "Review about 30 public recipe collections for license, authorship, provenance and completeness."],
  ["Data", "Assemble the first corpus", "Select 100 to 300 institutional recipes from clearly authorized sources."],
  ["Data", "Publish the interchange format", "Source identifiers, ingredients, quantities, methods, yields, versions, verification status and license."],
  ["Prototype", "Prove the layers separate", "Compile the open format into an independent planning engine without changing the format."],
  ["Prototype", "Capture production evidence", "Authorized pilot kitchens measure yield, duration and equipment use."],
  ["Organization", "Establish the foundation", "Recruit independent directors, formalize contributor agreements and licensing, and apply for tax-exempt status."],
  ["Organization", "Open the APIs", "Give access to researchers, dietitians, culinary educators and other software providers."],
]

const AUDIENCES = [
  {
    who: "Kitchens and chefs",
    give: "Share the recipes you cook for many people at once, and measurements from service if you choose.",
    get: ["Professional credit on every record", "Nutritional analysis", "Standardized quantities and documentation", "Access to other kitchens' recipes"],
  },
  {
    who: "Food manufacturers",
    give: "Contribute product facts and product recipes under an explicit license.",
    get: ["Standardized distribution", "Product-to-recipe linking", "Attribution and links back", "Reach among operators and developers"],
  },
  {
    who: "Researchers, educators and developers",
    give: "Use the libraries, test the format and tell us where the data falls short.",
    get: ["Open records and datasets", "A documented interchange format", "Stable public identifiers", "A say in verification standards"],
  },
]

const FAQ = [
  ["Can competing companies use the same libraries?", "Yes. Any organization can license the libraries, and basic records are open to the public. A software company's advantage should come from how well it reasons, plans and executes, and never from exclusive access to ingredient lists and recipes."],
  ["Is the data free?", "Basic, rights-cleared knowledge is free to read. Organizations pay for the services that make it dependable at scale: high-volume API access, bulk delivery, verification, standardization, version management and support."],
  ["Who owns a recipe I contribute?", "You keep credit and whatever rights you hold. A contribution agreement must specify a license that allows redistribution, adaptation and machine-readable transformation. You need the authority to share it, and employment agreements, employer ownership, confidentiality terms and recipe subscriptions can all limit that authority."],
  ["Does data from my kitchen flow to the foundation automatically?", "No. Contribution happens through an explicit program that each kitchen opts into. Resident records, staff records and prices stay under the operator's control."],
  ["Why one foundation and not three?", "The three libraries depend on each other. A recipe references food products, a process transforms ingredients, and execution produces evidence that improves both. One board, one engineering team and one set of identifiers keep them aligned."],
  ["Are contributions tax-deductible?", "This site does not establish tax-exempt status or promise tax-deductibility. Formal governance and tax-exemption information will be published when finalized."],
]

function Check({ on, cls }: { on: boolean; cls: string }) {
  return on ? (
    <span className={`${cls} inline-flex`}>
      <span className="dot" style={{ width: "0.85rem", height: "0.85rem" }} />
      <span className="sr-only">Yes</span>
    </span>
  ) : (
    <span className="text-mute">
      <span aria-hidden="true">–</span>
      <span className="sr-only">No</span>
    </span>
  )
}

export default function Foundation() {
  return (
    <div className="editorial ">
      <section className="editorial-wrap pb-12 pt-10 md:pb-16 md:pt-16">
        <div className="grid gap-8 lg:grid-cols-12 lg:gap-12">
          <div className="lg:col-span-8">
            <div className="flex items-center gap-3 rise">
              <FoundationEmblem size={36} />
              <p className="eyebrow" style={{ color: "var(--ink)" }}>
                The Foundation
              </p>
            </div>
            <h1 className="t-h1 mt-5 max-w-[16ch] rise rise-2">An independent home for what the world knows about food.</h1>
            <div className="mt-3 h-[9px] w-full max-w-[26rem] bg-ink grow-x" />
            <p className="t-lede mt-8 rise rise-3">
              {SITE_NAME} is a proposed nonprofit that stewards three public libraries of culinary knowledge
              and the open format that connects them. <Link className="prose-link" href="/transparency#organizational-status">Organizational status</Link>
            </p>
          </div>
          <div className="hidden lg:col-span-4 lg:block rise rise-4">
            <Plate fig="Emblem" caption="Three libraries, one vault">
              <FoundationEmblem size={176} />
            </Plate>
          </div>
        </div>
      </section>

      {/* Mission */}
      <section id="mission" className="band" style={{ scrollMarginTop: "4rem" }}>
        <div className="editorial-wrap py-16 md:py-24">
          <p className="eyebrow">Our mission</p>
          <p className="t-mission mt-6 max-w-[34ch]">
            To advance <span className="hl">public health</span>, <span className="hl">food safety</span>,{" "}
            <span className="hl">nutrition</span>, <span className="hl">culinary education</span> and{" "}
            <span className="hl">food accessibility</span> through the collection, validation, standardization and
            dissemination of independent knowledge about food, recipes and culinary processes.
          </p>
        </div>
      </section>

      {/* Structure */}
      <section className="editorial-wrap py-16 md:py-24">
        <div className="grid gap-10 lg:grid-cols-12 lg:gap-14">
          <div className="lg:col-span-5">
            <SectionHead eyebrow="Structure" title="One foundation. Three libraries.">
              The libraries are separate collections inside a single organization.
            </SectionHead>
            <p className="t-body mt-6">
              A recipe references food products. A culinary process transforms ingredients. Execution generates evidence
              that improves both. Keeping them under one board, one engineering team and one set of identifiers keeps
              the data connected and the overhead low.
            </p>
          </div>
          <div className="lg:col-span-7">
            <div className="flex items-center gap-4 border-2 border-ink bg-surface p-5">
              <FoundationEmblem size={44} />
              <div>
                <p className="eyebrow">Independent nonprofit, proposed</p>
                <p className="t-h3 mt-1 text-[1.6rem]">{SITE_NAME}</p>
                <p className="t-small text-mute">One board · shared engineering · shared identifiers</p>
              </div>
            </div>
            <div className="mx-auto h-6 w-[2px] bg-ink" aria-hidden="true" />
            <div className="grid gap-3 sm:grid-cols-3">
              {LIBRARIES.map((l) => (
                <Link key={l.id} href={`/${l.id}`} className={`${l.cls} flex flex-col gap-2 border-2 border-ink bg-surface p-4 hover:bg-wash`} style={{ borderTop: "9px solid var(--div)" }}>
                  <DivisionIcon id={l.id as LibId} size={30} />
                  <span className="t-h4 text-[1.1rem]">{l.name}</span>
                  <span className="t-small text-mute">{l.holds}</span>
                  <span className="mt-auto pt-2">
                    <Arrow size={16} />
                  </span>
                </Link>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Independence */}
      <section className="bg-wash">
        <div className="editorial-wrap py-16 md:py-24">
          <SectionHead id="independence" eyebrow="Independence" title="Six commitments that keep the libraries neutral." />
          <ul className="mt-10 grid gap-x-10 md:grid-cols-2">
            {PRINCIPLES.map(([t, d]) => (
              <li key={t} className="border-t-4 border-ink py-5">
                <h3 className="t-h3 text-[1.4rem]">{t}</h3>
                <p className="mt-2 text-mute">{d}</p>
              </li>
            ))}
          </ul>
        </div>
      </section>

      {/* Ownership */}
      <section className="editorial-wrap py-16 md:py-24">
        <SectionHead eyebrow="Who holds what" title="A clear line between public knowledge and private work.">
          The libraries hold what can be reused by everyone. Commercial tools can build on the commons. Engineering and operations stay with the people who do them. Presenting datasets and software together does not transfer ownership. Existing licenses apply, and formal relationships require their own agreements.
        </SectionHead>
        <div className="mt-10 grid gap-8 lg:grid-cols-3">
          {OWNERSHIP.map((o) => (
            <div key={o.who} className="border-t-[9px] pt-4" style={{ borderColor: o.color }}>
              <h3 className="t-h3 text-[1.45rem]">{o.who}</h3>
              <p className="t-small mt-1 text-mute">{o.sub}</p>
              <ul className="mt-4 font-display text-[0.97rem]">
                {o.items.map((i) => (
                  <li key={i} className="border-t border-line py-2">
                    {i}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </section>

      {/* Funding */}
      <section className="band">
        <div className="editorial-wrap py-16 md:py-24">
          <div id="funding" className="grid gap-10 lg:grid-cols-12 lg:gap-14" style={{ scrollMarginTop: "5.5rem" }}>
            <div className="lg:col-span-5">
              <p className="eyebrow">Funding</p>
              <h2 className="t-h2 mt-4">Free to read. Paid to scale.</h2>
              <p className="t-lede mt-4" style={{ color: "var(--band-muted)" }}>
                Basic, rights-cleared knowledge is open to the public. Revenue comes from services that businesses and
                institutions need, plus grants and partnerships.
              </p>
              <p className="t-small mt-6" style={{ color: "var(--band-muted)" }}>
                Paid services cover structured delivery, high-volume access, verification, advanced search, version
                management, data quality and support.
              </p>
            </div>
            <div className="scroll-x lg:col-span-7">
              <table className="ktable" style={{ minWidth: "20rem" }}>
                <thead>
                  <tr>
                    <th style={{ color: "var(--band-muted)", borderColor: "var(--band-ink)" }}>Revenue stream</th>
                    {(["Food", "Recipes", "Kitchens"] as const).map((h) => (
                      <th key={h} style={{ color: "var(--band-muted)", borderColor: "var(--band-ink)", textAlign: "center", paddingRight: 0, width: "4.4rem" }}>
                        <span className="flex flex-col items-center gap-1" style={{ color: "var(--band-ink)" }}>
                          <DivisionIcon id={h.toLowerCase() as LibId} size={26} />
                          <span style={{ color: "var(--band-muted)" }}>{h}</span>
                        </span>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {REVENUE.map(([name, f, r, k]) => (
                    <tr key={name}>
                      <td style={{ borderColor: "var(--band-line)" }}>{name}</td>
                      {[f, r, k].map((on, i) => (
                        <td key={i} style={{ borderColor: "var(--band-line)", textAlign: "center", paddingRight: 0 }}>
                          <Check on={on} cls={LIBRARIES[i].cls} />
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </section>

      {/* Roadmap */}
      <section className="editorial-wrap py-16 md:py-24">
        <SectionHead id="roadmap" title="Roadmap">
          Data work and prototyping come first. The organization is established once the libraries have something real
          to steward.
        </SectionHead>

        {/* Wide screens: one horizontal track, steps alternating above and below */}
        <ol className="tl mt-14 hidden lg:grid" style={{ gridTemplateColumns: "repeat(8, minmax(0, 1fr))", gridTemplateRows: "auto 4px auto" }}>
          {ROADMAP.map(([phase, t, d], i) => {
            const above = i % 2 === 0
            return (
              <li
                key={t}
                className={`tl-step ${above ? "self-end pb-9" : "pt-9"}`}
                style={{ gridColumn: `${i + 1} / span 2`, gridRow: above ? 1 : 3 }}
              >
                <span className={`tl-node ${above ? "tl-node-below" : "tl-node-above"}`} aria-hidden="true" />
                <p className="t-mono text-mute">
                  Step {i + 1} · {phase}
                </p>
                <h3 className="t-h3 mt-1 text-[1.35rem]">{t}</h3>
                <p className="t-small mt-2 text-mute">{d}</p>
              </li>
            )
          })}
          <li className="tl-track" style={{ gridColumn: "1 / -1", gridRow: 2 }} aria-hidden="true" />
        </ol>

        {/* Phones and tablets: the same track, turned vertical */}
        <ol className="mt-10 lg:hidden">
          {ROADMAP.map(([phase, t, d], i) => (
            <li key={t} className="tl-vstep">
              <span className="tl-vnode" aria-hidden="true" />
              <p className="t-mono text-mute">
                Step {i + 1} · {phase}
              </p>
              <h3 className="t-h3 mt-1 text-[1.35rem]">{t}</h3>
              <p className="t-small mt-1 text-mute">{d}</p>
            </li>
          ))}
        </ol>

        <p className="t-small mt-10 max-w-[39rem] text-mute">Planned sequence. Dates will be published as each step is funded.</p>
      </section>

      {/* Get involved */}
      <section className="bg-wash">
        <div className="editorial-wrap py-16 md:py-24">
          <SectionHead id="get-involved" eyebrow="Get involved" title="Three ways to take part." />
          <div className="mt-10 grid gap-6 lg:grid-cols-3">
            {AUDIENCES.map((a) => (
              <div key={a.who} className="flex flex-col border-2 border-ink bg-surface p-5">
                <h3 className="t-h3 text-[1.45rem]">{a.who}</h3>
                <p className="mt-3">{a.give}</p>
                <p className="eyebrow mt-5">What you receive</p>
                <ul className="mt-2 font-display text-[0.97rem]">
                  {a.get.map((g) => (
                    <li key={g} className="border-t border-line py-2">
                      {g}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
          <div className="mt-8 flex flex-wrap items-baseline gap-x-4 gap-y-1 border-t-4 border-ink pt-4">
            <Link className="btn" href="/contribute">Prepare a contribution brief <Arrow /></Link>
          </div>
        </div>
      </section>

      {/* Questions */}
      <section className="editorial-wrap py-16 md:py-24">
        <div className="grid gap-10 lg:grid-cols-12 lg:gap-14">
          <div className="lg:col-span-4">
            <SectionHead id="questions" eyebrow="Questions" title="Asked often." />
          </div>
          <div className="lg:col-span-8">
            <div className="border-t-4 border-ink">{FAQ.map(([q, answer], i) =>
              <details key={q} open={i === 0} className="border-b border-ink">
                <summary className="w-full cursor-pointer py-5 font-display text-xl font-bold text-ink">{q}</summary>
                <p className="t-body pb-6 text-mute">{answer}</p>
              </details>)}</div>
          </div>
        </div>
      </section>
    </div>
  )
}
