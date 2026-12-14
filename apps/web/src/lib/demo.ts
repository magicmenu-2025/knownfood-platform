import { localHash } from "./revision";
import seed from "@kitchen-demo/seed.json";
import type {
  Audit,
  Dag,
  Diet,
  Evaluation,
  Graph,
  Handoff,
  Observation,
  Prep,
  Pull,
  Reading,
  Run,
  Twin,
} from "../types/api";
import type { SupplierOfferV1 } from "../types/openfood";
import { fees } from "../types/api";
import { bounds, scaleGraph, unit, type Preset } from "./domain";
type Sample = {
  dags: Dag[];
  diets: Diet[];
  evaluations: Record<string, Record<Preset, Evaluation>>;
  expanded: Record<string, Graph>;
  pull: Pull;
  twin: Twin;
  run: Run;
  cards: Record<string, Prep>;
  menuCards: Record<string, Partial<Record<Preset, Prep | { error: string }>>>;
  partnerStop: string;
  offers: SupplierOfferV1[];
  audit: Audit;
  observations: Record<string, Observation>;
  readings: Reading[];
};
const sample = seed as unknown as Sample;
export const demoReadings = () => sample.readings;
export const demoRun = () => sample.run.id;
const key = "lk-commons-demo-v1";
interface Local {
  dags: Dag[];
  merged: boolean;
  completed: boolean;
  ratings: Record<string, number>;
  cards: Record<string, Prep>;
}
function state(): Local {
  return JSON.parse(
    sessionStorage.getItem(key) ??
      '{"dags":[],"merged":false,"completed":false,"ratings":{},"cards":{}}',
  );
}
function save(s: Local) {
  sessionStorage.setItem(key, JSON.stringify(s));
}
export async function localVerification(id: string) {
  const s = state(),
    dag = s.dags.find((d) => d.revision.id === id);
  if (!dag) return;
  const valid = (await localHash(dag)) === dag.revision.content_hash_sha256;
  return {
    revision_id: id,
    valid,
    content_hash_valid: valid,
    trust_tier: 1,
    effective_trust_tier: valid ? 1 : 0,
    valid_attestations: 0,
    active_attestations: 0,
  };
}
export function demoTier(id: string, tier: number) {
  return state().completed &&
    tier === 1 &&
    sample.run.orders.some((o) => o.dag_revision_id === id)
    ? 2
    : tier;
}
export function finishRamp() {
  const s = state();
  s.completed = true;
  save(s);
}
function fixtureToken(t: string) {
  if (
    !["general", "cardiac", "texture", "isolated"].some(
      (k) => t === "fixture." + k,
    )
  )
    throw Error(
      "Use a demo preset here. Personal tokens require the live API.",
    );
  return t.slice(8) as Preset;
}
function unknown(): never {
  throw new Error("Record unavailable in the demonstration");
}
// Local drafts reuse a captured graph only when its content matches the fixture.
function fixtureFor(dag: Dag) {
  return (
    sample.dags.find((d) => d.revision.id === dag.revision.id) ??
    sample.dags.find(
      (d) =>
        JSON.stringify(d.revision.graph) === JSON.stringify(dag.revision.graph),
    )
  );
}
export async function demoRequest(
  path: string,
  body?: unknown,
): Promise<unknown> {
  const s = state(),
    url = new URL(path, "https://fixture.invalid/"),
    p = url.pathname.slice(1).split("/"),
    q = url.searchParams;
  const dags = [
    ...new Map([...sample.dags, ...s.dags].map((d) => [d.id, d])).values(),
  ].map((d) => {
    const promoted =
      s.completed &&
      d.revision.trust_tier === 1 &&
      sample.run.orders.some((o) => o.dag_revision_id === d.revision.id);
    const rating = s.ratings[d.revision.id],
      count = d.revision.rating_count;
    return {
      ...d,
      revision: {
        ...d.revision,
        trust_tier: promoted ? 2 : d.revision.trust_tier,
        ...(rating
          ? {
              avg_rating:
                ((d.revision.avg_rating ?? 0) * count + rating) / (count + 1),
              rating_count: count + 1,
            }
          : {}),
      },
    };
  });
  if (p[0] === "dags") {
    if (!p[1]) {
      const free = q.getAll("free_from_allergens"),
        search = (q.get("q") ?? "").toLowerCase(),
        limit = Number(q.get("limit") ?? 20),
        offset = Number(q.get("offset") ?? 0);
      const items = dags.filter(
        (d) =>
          [d.title, d.description, d.slug]
            .join(" ")
            .toLowerCase()
            .includes(search) &&
          d.revision.trust_tier >= Number(q.get("min_trust_tier") ?? 0) &&
          free.every((a) => d.revision.allergens[a] === "FREE_FROM"),
      );
      return { items: items.slice(offset, offset + limit), limit, offset };
    }
    let dag = dags.find((d) => [d.id, d.slug].includes(p[1])) ?? unknown();
    const version =
      q.get("semver") ??
      (p[2] === "forks" ? (body as { semver?: string }).semver : undefined);
    if (version && version !== dag.revision.semver) {
      dag =
        sample.dags.find(
          (d) => d.id === dag.id && d.revision.semver === version,
        ) ?? unknown();
    }
    if (p[2] === "pull-requests") {
      const match = dag.id === sample.pull.target_dag_id;
      return {
        items: match
          ? [{ ...sample.pull, status: s.merged ? "MERGED" : "OPEN" }]
          : [],
        limit: 20,
        offset: 0,
      };
    }
    if (p[2] === "forks") {
      const { slug } = body as { slug: string };
      if (
        !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug) ||
        dags.some((d) => d.slug === slug)
      )
        throw Error("Choose an unused lowercase slug");
      const id = crypto.randomUUID(),
        rid = crypto.randomUUID(),
        fork = {
          ...dag,
          id,
          slug,
          title: dag.title + " (fork)",
          canonical_uri: "lk:dag:" + slug,
          parent_dag_id: dag.id,
          fork_base_revision_id: dag.revision.id,
          current_revision_id: rid,
          revision: {
            ...dag.revision,
            id: rid,
            dag_id: id,
            trust_tier: 1,
            avg_rating: null,
            rating_count: 0,
          },
        };
      fork.revision.content_hash_sha256 = await localHash(fork);
      s.dags.push(fork);
      save(s);
      return fork;
    }
    const graph =
      q.get("expand_subrecipes") === "true"
        ? (sample.expanded[fixtureFor(dag)?.slug ?? dag.slug] ??
          dag.revision.graph)
        : dag.revision.graph;
    return {
      ...dag,
      revision: {
        ...dag.revision,
        graph: scaleGraph(
          graph,
          dag.revision.base_servings,
          Number(q.get("servings") ?? dag.revision.base_servings),
        ),
      },
    };
  }
  if (p[0] === "pull-requests" && p[1] === sample.pull.id && p[2] === "merge") {
    if (s.merged) throw Error("Pull request already resolved");
    const base = sample.dags.find((d) => d.id === sample.pull.target_dag_id)!,
      source = sample.dags.find(
        (d) => d.revision.id === sample.pull.source_revision_id,
      )!;
    const revision = {
      ...source.revision,
      id: crypto.randomUUID(),
      dag_id: base.id,
      semver: "1.0.1",
      trust_tier: 1,
    };
    const merged = { ...base, current_revision_id: revision.id, revision };
    revision.content_hash_sha256 = await localHash(merged);
    s.dags.push(merged);
    s.merged = true;
    save(s);
    return {
      ...sample.pull,
      status: "MERGED",
      merged_revision_id: revision.id,
      revision,
    };
  }
  if (p[0] === "revisions" && p[2] === "ratings") {
    const { rating } = body as { rating: number };
    s.ratings[p[1]] = rating;
    save(s);
    const original = sample.dags.find((d) => d.revision.id === p[1])?.revision;
    const count = original?.rating_count ?? 0;
    return {
      revision_id: p[1],
      avg_rating: ((original?.avg_rating ?? 0) * count + rating) / (count + 1),
      rating_count: count + 1,
    };
  }
  if (p[0] === "diets") {
    const diets = sample.diets;
    if (!p[1]) return diets;
    if (p[1] === "check-conflicts") {
      const selected = (body as { linked_diet_uris: string[] })
        .linked_diet_uris;
      const merged = bounds(
        diets.filter((d) => selected.some(uri => uri.replace(/^lk:/, "kf:") === d.canonical_uri.replace(/^lk:/, "kf:"))),
      );
      return {
        conflicts: Object.entries(merged)
          .filter(([, b]) => (b.minimum ?? 0) > (b.maximum ?? Infinity))
          .map(([nutrient, b]) => ({
            nutrient,
            unit: unit(nutrient),
            min_value: b.minimum,
            min_source: b.min_source,
            max_value: b.maximum,
            max_source: b.max_source,
          })),
      };
    }
    return diets.find((d) => d.slug === p[1]) ?? unknown();
  }
  if (p[0] === "compile") {
    const b = body as { token: string; dag_revision: string; servings: number };
    const d = dags.find((d) => d.revision.id === b.dag_revision) ?? unknown();
    const e =
      sample.evaluations[fixtureFor(d)?.slug ?? d.slug]?.[
        fixtureToken(b.token)
      ] ?? unknown();
    return {
      ...e,
      adapted_dag_json:
        e.adapted_dag_json && scaleGraph(e.adapted_dag_json, 1, b.servings),
      sourcing_requirements: e.sourcing_requirements.map((r) => ({
        ...r,
        quantity_si: r.quantity_si * b.servings,
      })),
    };
  }
  if (p[0] === "offers") {
    const b = body as { ingredient_concept_uri: string; channel_type: string };
    return {
      results: sample.offers.filter(
        (o) =>
          o.ingredient_concept_uri === b.ingredient_concept_uri &&
          o.channel_type === b.channel_type,
      ),
    };
  }
  if (p[0] === "twins")
    return [
      sample.twin,
      {
        ...sample.twin,
        id: sample.partnerStop,
        name: "South Denver Partner Kitchen",
        ops_v1: {
          ...sample.twin.ops_v1,
          kitchen_twin_id: "lk:twin:" + sample.partnerStop,
        },
      },
    ];
  if (p[0] === "runs" && p[1] === sample.run.id) {
    if (p[2] === "fhir-intake") {
      if (!s.completed) throw Error("Run is awaiting thermal evidence");
      return sample.observations[q.get("order_id") ?? ""] ?? unknown();
    }
    if (p[2] === "compliance")
      return s.completed
        ? sample.audit
        : {
            status: "RUNNING",
            assertions: sample.audit.assertions.filter(
              (a) => a.assertion_type === "FSMA_RECEIVING_TEMP",
            ),
          };
    return { ...sample.run, status: s.completed ? "COMPLETED" : "RUNNING" };
  }
  if (p[0] === "sourcing") {
    const { twin_ids, service_date } = body as {
      twin_ids: string[];
      service_date?: string;
    };
    const stops = [...new Set(twin_ids)].sort();
    if (stops.some((id) => ![sample.twin.id, sample.partnerStop].includes(id)))
      unknown();
    const fixtureDay = sample.readings[0].event.observed_at.slice(0, 10);
    if (service_date && service_date !== fixtureDay) return { routes: [] };
    const allocation = sample.cards.C.incoming[0],
      total = allocation.delivery_fee_cents ?? 0;
    return {
      routes: [
        {
          id: sample.run.id,
          corridor: sample.twin.geo.corridor,
          dispatch_at: fixtureDay + "T14:00:00-07:00",
          fulfillment_carrier_id: allocation.fulfillment_carrier_id,
          delivery_fee_cents: total,
          finalized: true,
          stops: stops.map((twin_id, i) => ({
            twin_id,
            delivery_fee_cents:
              Math.floor(total / stops.length) +
              Number(i < total % stops.length),
            pickups: [
              {
                reservation_ref: "DEMO-" + i,
                seller_id: allocation.seller_id,
                sku: allocation.sku,
                quantity_si: allocation.quantity_si,
              },
            ],
          })),
        },
      ],
    };
  }
  if (p[0] === "reservations") {
    if (p[1] === "persona-handoff") {
      const b = body as Handoff,
        persona = fixtureToken(b.token);
      const d =
        dags.find((d) => d.revision.id === b.dag_revision_id) ?? unknown();
      const e = sample.evaluations[d.slug]?.[persona];
      if (!e || !["ADAPTED_COMPLIANT", "COMPLIANT"].includes(e.status))
        throw Error(
          "This dish requires a different preparation or dietitian review",
        );
      if (b.twin_id !== sample.twin.id)
        throw Error(
          "Select the South Denver shared kitchen for this demo menu",
        );
      const card = sample.menuCards[d.slug]?.[persona];
      if (!card) throw Error("Dish unavailable for these constraints");
      if ("error" in card) throw Error(card.error);
      const id = crypto.randomUUID(),
        [guest, restaurant] = fees[b.reservation.pricing_model];
      s.cards[id] = {
        ...card,
        order_id: b.order_id,
        pricing_model: b.reservation.pricing_model,
        guest_sourcing_surcharge_cents: guest * 100,
        restaurant_fee_cents: restaurant * 100,
      };
      save(s);
      return {
        id,
        reservation_ref: b.reservation.reservation_ref,
        run_graph_id: card.run_graph_id,
      };
    }
    return s.cards[p[1]] ?? unknown();
  }
  return unknown();
}
