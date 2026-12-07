import { API_ORIGIN, STREAM_URL } from "@/lib/site";
import { editorialMetadata } from "@/lib/site";
export const dynamic = "force-dynamic";
export const metadata = editorialMetadata(
  "/kitchens", "Knowing Kitchens",
  "Connect culinary processes, equipment and documented observations. Explore the developing kitchen knowledge library and existing kitchen execution tools.",
);

import { LibraryHero, OtherLibraries, PageNav, Anchor, ToolLink } from "@/components/library-landing";
import { SectionHead } from "@/components/editorial";
import { ApiBlock, type Endpoint } from "@/components/api-summary";
const TIERS: { title: string; note: string; color: string; items: string[] }[] = [
  {
    title: "Stays with the kitchen",
    note: "Never leaves the operator's control.",
    color: "var(--band-ink)",
    items: ["Resident names and diet orders", "Individual meal consumption", "Employee productivity records", "Negotiated purchasing prices", "Live production schedules", "Safety incidents, apart from required reporting"],
  },
  {
    title: "Shared only with permission",
    note: "Contributed through an explicit program.",
    color: "var(--saffron)",
    items: ["Actual batch measurements", "Kitchen-specific recipes", "Cook and receiving proofs"],
  },
  {
    title: "Published for everyone",
    note: "De-identified, generalized, rights-cleared.",
    color: "var(--steel)",
    items: ["General cooking yield statistics", "Aggregated equipment performance", "Generalized process knowledge"],
  },
]

const SCOPE: [string, string][] = [
  ["Culinary processes", "Braising, roasting, steaming, emulsifying"],
  ["Food state transitions", "Raw to cooked, frozen to thawed"],
  ["Equipment capabilities", "Combi ovens, induction, steamers, tilt skillets"],
  ["Equipment performance", "Capacity, throughput, recovery time"],
  ["Process durations", "Preparation and production time ranges"],
  ["Yield measurements", "Cooking loss, trimming loss, edible yield"],
  ["Scaling behavior", "How recipes change with batch size"],
  ["Food safety", "Cross-contact, sanitation, critical limits"],
  ["Texture modification", "Preparation methods and validated testing"],
  ["Labor", "Active labor and passive processing time"],
  ["Quality", "Consistency, moisture, appearance"],
  ["Waste", "Preparation waste and overproduction"],
]

const DEVICES: [string, string][] = [
  ["OPC UA 30200", "Combi steamers: core, external core and chamber temperatures."],
  ["NAFEM NDP", "Holding cabinets, through a decoding gateway, in °C or °F."],
  ["Matter 1.3", "The temperature measurement cluster, in hundredths of a degree."],
  ["MQTT edge bridge", "Delivery confirmed per reading, with an on-site queue that survives a dropped connection."],
]

const ENDPOINTS: Endpoint[] = [
  ["POST", "/v1/kitchens/twins", "API key", "Describe a kitchen: zones, stations, capabilities and inventory."],
  ["POST", "/v1/kitchens/runs/compile", "API key", "Merge orders into shared batches, assign stations and plan sourcing."],
  ["POST", "/v1/kitchens/telemetry/ingest", "API key", "Accept device readings for a run, node and station, sent through the edge bridge."],
  ["WS", "/v1/kitchens/telemetry/stream/{twin_id}", "API key", "Stream committed readings live."],
  ["POST", "/v1/kitchens/runs/{id}/receive", "API key", "Record a receipt and write its traceability event."],
  ["GET", "/v1/kitchens/runs/{id}/compliance", "API key", "The evidence behind every proof hash."],
  ["GET", "/v1/kitchens/runs/{id}/fhir-intake", "API key", "An R4 Observation of the nutrients prepared for an order."],
  ["GET", "/v1/kitchens/reservations/{id}/prep-card", "API key", "The chef's card: adapted steps, swaps, texture checks, zone and lot."],
]

export default function Kitchens() {
  return (
    <div className="editorial d-kitchens">
      <LibraryHero
        index="3"
        name="Knowing Kitchens"
        question="How do culinary processes work in practice?"
        lede="Knowing Kitchens is the library of how cooking actually happens: the equipment and what it can do, how orders share batches, and the sensor evidence that each critical step was done right."
        facts={[
          ["Kitchen standard", "ops/v1"],
          ["Cook proof", "Food-core probe"],
          ["Operational records", "Private by default"],
        ]}
      />
      <PageNav
        items={[
          ["Kitchen twin", "twin"],
          ["A compiled run", "run"],
          ["Proof of cooking", "proof"],
          ["Receiving", "receiving"],
          ["What is shared", "shared"],
          ["API", "api"],
        ]}
      />

      <section id="tools" className="bg-wash">
        <div className="editorial-wrap py-16 md:py-24">
          <SectionHead id="twin" eyebrow="Kitchen twin" title="A kitchen, described so software can plan in it.">
            Stations, capabilities, capacity and inventory, in the same open format for every kitchen.
          </SectionHead>
          <div className="mt-10">
            <ToolLink href="/ops/twins/kitchen" title="Open the kitchen twin">Inspect stations, equipment capabilities and the current kitchen run.</ToolLink>
          </div>
        </div>
      </section>

      <section className="editorial-wrap py-16 md:py-24">
        <SectionHead id="run" eyebrow="A compiled run" title="From production plan to measured service.">Trace orders, station assignments and shared batches in your kitchen workspace.</SectionHead>
        <div className="mt-10">
          <ToolLink href="/ops/twins/kitchen" title="Inspect a production run">Follow station assignments, proof checks and the FHIR intake export.</ToolLink>
        </div>
      </section>

      <section className="bg-wash">
        <div className="editorial-wrap py-16 md:py-24">
          <SectionHead id="proof" eyebrow="Proof of cooking" title="Temperatures, measured. Not assumed.">
            A cook step is proven when one food-core probe stays at or above its target for the full hold, with no more than
            five seconds between readings.
          </SectionHead>
          <div className="mt-10">
            <ToolLink href="/ops/twins/kitchen" title="Open thermal evidence">Run the thermal ramp and check the probe evidence for each critical step.</ToolLink>
          </div>
          <ul className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {DEVICES.map(([t, d]) => (
              <li key={t} className="border-t-4 border-div pt-3">
                <h3 className="t-h4">{t}</h3>
                <p className="t-small mt-1 text-mute">{d}</p>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="editorial-wrap py-16 md:py-24">
        <SectionHead id="receiving" eyebrow="Receiving and traceability" title="Every lot, from the door to the plate.">
          Chilled deliveries are checked against a 5 °C ceiling, or a tighter limit when the product requires it.
        </SectionHead>
        <div className="mt-10">
          <ToolLink href="/reserve/kitchen" title="Open reservations and prep cards">Trace the incoming SKU and lot through the reservation and its prep card.</ToolLink>
        </div>
      </section>

      <section className="band">
        <div className="editorial-wrap py-16 md:py-24">
          <Anchor id="shared" />
          <div className="flex flex-col gap-4">
            <p className="eyebrow">The data contribution program</p>
            <h2 className="t-h2 max-w-[18ch]">Nothing flows automatically.</h2>
            <p className="t-lede" style={{ color: "var(--band-muted)" }}>
              Kitchens choose what to contribute. Raw, real-time records stay in the systems and under the agreements of the
              operator who created them.
            </p>
          </div>
          <div className="mt-12 grid gap-8 lg:grid-cols-3">
            {TIERS.map((t) => (
              <div key={t.title} className="border-t-[9px] pt-4" style={{ borderColor: t.color }}>
                <h3 className="t-h3 text-[1.45rem]">{t.title}</h3>
                <p className="t-small mt-1" style={{ color: "var(--band-muted)" }}>
                  {t.note}
                </p>
                <ul className="mt-4 font-display text-[0.97rem]">
                  {t.items.map((i) => (
                    <li key={i} className="border-t py-2" style={{ borderColor: "var(--band-line)" }}>
                      {i}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
          <p className="t-body mt-10" style={{ color: "var(--band-muted)" }}>
            Removing a name does not make a record anonymous. Where HIPAA applies, data is de-identified under its Safe Harbor
            or Expert Determination standard, and an operator’s contracts can restrict use further.
          </p>
        </div>
      </section>

      <section className="editorial-wrap py-16 md:py-24">
        <SectionHead eyebrow="What the library covers" title="Twelve kinds of kitchen knowledge." />
        <ul className="mt-10 grid gap-x-10 md:grid-cols-2">
          {SCOPE.map(([k, ex]) => (
            <li key={k} className="flex flex-col gap-[2px] border-t border-ink py-3 sm:flex-row sm:items-baseline sm:justify-between sm:gap-6">
              <span className="t-h4 text-[1.05rem]">{k}</span>
              <span className="t-small text-mute sm:text-right">{ex}</span>
            </li>
          ))}
        </ul>
      </section>

      <section className="editorial-wrap pb-16 md:pb-24">
        <SectionHead id="api" eyebrow="Kitchen operations API" title="Private by default.">
          The unified gateway will expose these operations under /v1/kitchens. Real-time probe and IoT telemetry is reserved at {STREAM_URL}. Operations use the authorized tenant’s API key. Nothing here is public unless the kitchen contributes it.
        </SectionHead>
        <div className="mt-10">
          <ApiBlock base={API_ORIGIN} endpoints={ENDPOINTS} examples={[
            ["Kitchen twins", "/v1/kitchens/twins"], ["Operations contract", "/openapi.json"],
          ]} />
        </div>
      </section>

      <OtherLibraries current="kitchens" />
    </div>
  )
}
