import Link from "next/link";
import { SITE_NAME } from "@/lib/site";
import { Arrow, SectionHead } from "@/components/editorial"
import { Facets, SharedData } from "./home-diagrams"


const VERBS = [
  ["Collect", "Recipes, product facts and kitchen measurements from public collections, contributing kitchens, manufacturers and commissioned work."],
  ["Validate", "Every record carries a verification level that says exactly what was tested, and who tested it."],
  ["Standardize", "One identity per ingredient, consistent units, structured steps and versioned records."],
  ["Share", "Free to read, in open formats that any person and any software can use."],
]

const LEVELS = [
  ["Documented", "Known source, acquisition rights and recipe version."],
  ["Normalized", "Standardized ingredient identities, quantities and units."],
  ["Culinary tested", "Prepared and evaluated in a documented kitchen environment."],
  ["Institutionally validated", "Tested yield, portion size, equipment and production conditions."],
  ["Specialist reviewed", "Qualified review for the specific dietary, nutritional or texture requirements claimed."],
]

const LOOP = [
  ["Knowledge", "The recipe", "Combine these ingredients using these processes to produce this food."],
  ["Planning", "The production plan", "Produce these quantities for these people, with this equipment and this crew."],
  ["Execution", "What happened", "Actual operations, temperatures, delays, deviations and completed portions."],
  ["Learning", "The evidence", "How processes, equipment and conditions affect real outcomes."],
]

export function FoundationHome() {
  return (
    <div className="editorial">
      {/* Hero */}
      <section className="editorial-wrap pb-14 pt-10 md:pb-20 md:pt-16">
        <p className="eyebrow flex items-center gap-2 rise">
          <span className="inline-block h-[0.6rem] w-[0.6rem] rounded-full bg-spruce" aria-hidden="true" />A new approach to
          culinary knowledge
        </p>
        <h1 className="t-hero mt-5 rise rise-2">
          Food knowledge should <br className="hidden md:block" />
          be <span className="grad">public infra&shy;structure.</span>
        </h1>
        <p className="t-lede mt-8 rise rise-3 lg:mt-10">
          We are rethinking how the world understands food. The {SITE_NAME} gathers what is known about
          ingredients, recipes, and kitchens—verifies it, standardizes it, and opens it to cooks, dietitians, researchers,
          and software builders.
        </p>
        <div className="mt-12 rise rise-4 md:mt-16">
          <Facets />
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

          <ol className="mt-14 grid gap-x-8 gap-y-8 sm:grid-cols-2 lg:grid-cols-4">
            {VERBS.map(([v, d], i) => (
              <li key={v} className="border-t-4 pt-4" style={{ borderColor: "var(--saffron)" }}>
                <p className="t-mono" style={{ color: "var(--band-muted)" }}>
                  0{i + 1}
                </p>
                <h3 className="t-h3 mt-1 text-[1.6rem]">{v}</h3>
                <p className="t-small mt-2" style={{ color: "var(--band-muted)" }}>
                  {d}
                </p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      {/* Shared data */}
      <SharedData />

      {/* Verification */}
      <section className="editorial-wrap py-16 md:py-24">
        <SectionHead eyebrow="Trust, stated precisely" title="Five levels of verification.">
          Every record says how far it has been checked. A recipe reviewed for nutrition has not thereby been validated
          for allergen safety, texture modification or large-batch production.
        </SectionHead>
        <ol className="mt-12 grid gap-0 lg:grid-cols-5">
          {LEVELS.map(([name, d], i) => (
            <li key={name} className="flex gap-4 border-t border-ink py-5 lg:flex-col lg:gap-3 lg:border-l lg:border-t-0 lg:px-5 lg:py-0 lg:first:border-l-0 lg:first:pl-0">
              <span className="flex flex-none flex-col items-start gap-2">
                <span className="font-display text-[2.6rem] font-[850] leading-[0.85] num" style={{ fontStretch: "75%" }}>
                  {i + 1}
                </span>
                <span className="flex gap-[3px]" aria-hidden="true">
                  {LEVELS.map((_, j) => (
                    <span key={j} className="h-[6px] w-[10px]" style={{ background: j <= i ? "var(--primary)" : "var(--line)" }} />
                  ))}
                </span>
              </span>
              <span>
                <h3 className="t-h4 text-[1.1rem]">{name}</h3>
                <p className="t-small mt-1 text-mute">{d}</p>
              </span>
            </li>
          ))}
        </ol>
      </section>

      {/* The loop */}
      <section className="band">
        <div className="editorial-wrap py-16 md:py-24">
          <div className="flex flex-col gap-4">
            <p className="eyebrow">How the libraries grow</p>
            <h2 className="t-h2 max-w-[18ch]">Every kitchen can add to what is known.</h2>
            <p className="t-lede" style={{ color: "var(--band-muted)" }}>
              A recipe says what should happen. A plan says what one kitchen intends. Execution records what did happen.
              The difference between them is evidence.
            </p>
          </div>
          <ol className="mt-12 grid gap-0 md:grid-cols-4">
            {LOOP.map(([k, sub, d], i) => (
              <li
                key={k}
                className="relative border-t py-5 md:border-l md:border-t-0 md:px-5 md:py-0 md:first:border-l-0 md:first:pl-0"
                style={{ borderColor: "var(--band-line)" }}
              >
                <p className="t-mono" style={{ color: i === 3 ? "var(--saffron)" : "var(--band-muted)" }}>
                  0{i + 1} · {k}
                </p>
                <h3 className="t-h3 mt-2 text-[1.5rem]">{sub}</h3>
                <p className="t-small mt-2" style={{ color: "var(--band-muted)" }}>
                  {d}
                </p>
              </li>
            ))}
          </ol>
          <div className="mt-10 flex items-start gap-4 border-2 p-4 md:items-center" style={{ borderColor: "var(--saffron)" }}>
            <svg width="34" height="34" viewBox="0 0 34 34" aria-hidden="true" style={{ flex: "none" }}>
              <path d="M28 12a12 12 0 1 0 1 9" stroke="var(--saffron)" strokeWidth="2.6" fill="none" />
              <path d="M21 11h8V3" stroke="var(--saffron)" strokeWidth="2.6" fill="none" />
            </svg>
            <p className="font-display text-[1.02rem] leading-snug">
              Only rights-cleared, de-identified research data returns to the public libraries. Resident records, staff
              records and prices stay with the kitchen that owns them.
            </p>
          </div>
          <Link href="/kitchens" className="link d-kitchens mt-8">
            How kitchens contribute evidence <Arrow size={16} />
          </Link>
        </div>
      </section>

      {/* Funding */}
      <section className="editorial-wrap py-16 md:py-24">
        <div className="grid gap-10 lg:grid-cols-12 lg:gap-14">
          <div className="lg:col-span-5">
            <SectionHead eyebrow="How the work is paid for" title="Free to read. Paid to scale.">
              Basic, rights-cleared knowledge stays open to the public. Organizations pay for the services that make it
              dependable at volume.
            </SectionHead>
            <Link className="link mt-8" href="/about#funding">
              See the full funding model <Arrow size={16} />
            </Link>
          </div>
          <div className="grid gap-5 sm:grid-cols-2 lg:col-span-7">
            <div className="border-t-[9px] border-ink pt-4">
              <h3 className="t-h3">Open to everyone</h3>
              <ul className="mt-3">
                {["Rights-cleared food, recipe and process records", "Sources and verification levels", "The open interchange format", "Published research datasets"].map((t) => (
                  <li key={t} className="border-t border-line py-2 font-display text-[0.97rem]">
                    {t}
                  </li>
                ))}
              </ul>
            </div>
            <div className="border-t-[9px] pt-4" style={{ borderColor: "var(--saffron)" }}>
              <h3 className="t-h3">Paid services</h3>
              <ul className="mt-3">
                {["Enterprise API access", "Bulk data delivery", "Verification and standardization services", "Version management, advanced search and support"].map((t) => (
                  <li key={t} className="border-t border-line py-2 font-display text-[0.97rem]">
                    {t}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* Get involved */}
      <section className="editorial-wrap pb-20">
        <div className="rule-heavy pt-8">
          <div className="grid gap-8 lg:grid-cols-12">
            <h2 className="t-h2 lg:col-span-5">Help build the commons.</h2>
            <div className="flex flex-col gap-5 lg:col-span-7">
              <p className="t-lede">
                Institutional kitchens, manufacturers, dietitians, educators and developers each hold a piece of what is
                known about feeding people.
              </p>
              <div className="flex flex-wrap gap-3">
                <Link className="btn" href="/contribute">
                  Ways to take part <Arrow />
                </Link>
                <Link href="/about" className="btn btn-line">
                  About the foundation
                </Link>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
