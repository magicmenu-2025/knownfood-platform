"use client";
import {Composer, type TerminalStep} from "./plating/workbench";
import "./plating/plating.css";
import { SITE_NAME } from "@/lib/site";
import Link from "next/link";
import { expandedView } from "@/lib/domain";
import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Copy, GitFork, Network, ShieldCheck, Star } from "lucide-react";
import { evaluate, presetToken, request } from "@/lib/api-client";
import {
  ingredient,
  presets,
  showNumber,
  titleCase,
  type Preset,
} from "@/lib/domain";
import type { Audit, Dag, Evaluation, Run, Verification } from "@/types/api";
import type { SupplierOfferV1 } from "@/types/openfood";
import {
  Crumb,
  ErrorText,
  Modal,
  TrustTierBadge,
  useResource,
  useSession,
} from "./shell";
import { GraphCanvas, recipeNodes, type Connection } from "./graph";
export function Article({
  slug,
  action,
  runId,
}: {
  slug: string;
  action?: string;
  runId?: string;
}) {
  const [servings, setServings] = useState(4),
    [version, setVersion] = useState(""),
    [expanded, setExpanded] = useState(false),
    [overrides, setOverrides] = useState<Record<string, boolean>>({}),
    [subs, setSubs] = useState(true),
    [modal, setModal] = useState(action === "fork" ? "fork" : ""),
    [copy, setCopy] = useState(false);
  const [plating,setPlating]=useState<{revision:string;steps:TerminalStep[]}|null>(null);
  const q = new URLSearchParams({
    servings: String(servings),
    expand_subrecipes: String(
      expanded || Object.values(overrides).some(Boolean),
    ),
  });
  if (version) q.set("semver", version);
  const dag = useResource<Dag>("dags/" + encodeURIComponent(slug) + "?" + q);
  const [overlay, setOverlay] = useState<{
    key: string;
    value: Evaluation;
  } | null>(null);
  const d = dag.data;
  if (!d)
    return (
      <div className="wrap">
        <ErrorText error={dag.error} />
        {dag.isPending && "Loading recipe…"}
      </div>
    );
  const r = d.revision,
    key = r.id + ":" + servings,
    e = overlay?.key === key ? overlay.value : null,
    g = e?.adapted_dag_json ?? r.graph,
    marks: Record<string, string> = {};
  for (const swap of e?.applied_substitutions ?? [])
    marks[swap.node_id] = "adapted";
  for (const t of e?.iddsi_modifications ?? []) marks[t.node_id] = "texture";
  const isOpen = (id: string) => overrides[id] ?? expanded;
  const visible = expandedView(g, isOpen);
  const cards = recipeNodes(
    visible,
    marks,
    (id) => setOverrides({ ...overrides, [id]: !isOpen(id) }),
    isOpen,
  );
  const links: Connection[] = visible.edges.filter(
    (edge) => subs || edge.type !== "SUBSTITUTE",
  );
  const upstreamOperations = [...new Set(visible.nodes.flatMap(n =>
    "uo_id" in n && typeof n.uo_id === "string" && /^UO-(0[1-9]|1[0-9]|2[0-4])$/.test(n.uo_id) ? [n.uo_id] : []
  ))];
  if (plating?.revision === key && plating.steps.length) {
    const consumption = new Set(visible.nodes.filter(n => n.type === "CONSUMPTION").map(n => n.node_id));
    const passEdges = links.filter(edge => consumption.has(edge.to_node_id));
    const parents = passEdges.length
      ? [...new Set(passEdges.map(edge => edge.from_node_id))]
      : visible.nodes.filter(n => !consumption.has(n.node_id) && !links.some(e => e.from_node_id === n.node_id)).map(n => n.node_id);
    const destinations = new Set(passEdges.map(edge => edge.to_node_id));
    for (const edge of passEdges) links.splice(links.indexOf(edge), 1);
    plating.steps.forEach((step, index) => {
      const id = "plating:" + step.op_id;
      cards.push({id, data: {kind: "PLATING", label: step.op_id, detail: step.action}});
      for (const parent of index ? ["plating:" + plating.steps[index - 1].op_id] : parents)
        links.push({from_node_id: parent, to_node_id: id, type: "FINISH"});
    });
    for (const destination of destinations)
      links.push({from_node_id: "plating:" + plating.steps[plating.steps.length - 1].op_id, to_node_id: destination, type: "FINISH"});
  }
  if (subs) {
    for (const swap of e?.applied_substitutions ?? []) {
      if (!cards.some((c) => c.id === swap.node_id)) continue;
      const id = "original:" + swap.node_id;
      cards.push({
        id,
        data: {
          kind: "INGREDIENT",
          label: ingredient(swap.from_concept_uri),
          detail: "Original ingredient",
        },
      });
      links.push({
        from_node_id: id,
        to_node_id: swap.node_id,
        type: "SUBSTITUTE",
        mark: "adapted",
      });
    }
  }
  return (
    <div className="wrap">
      <Crumb section="Recipes" title={d.title} />
      <header className="article-head">
        <div className="kicker green">
          <Network size={15} /> RECIPE DAG
        </div>
        <h1>{d.title}</h1>
        <p>{d.description}</p>
        {r.physics_audit && <Link href={"/physics?dag="+encodeURIComponent(`kf:dag:${d.slug}@${r.semver}`)}>{r.physics_audit.passed ? "Tier 1P · Plan verified" : "Inspect physics audit"} →</Link>}
        <code className="uri">
          {`kf:dag:${d.slug}@${r.semver}`}
        </code>
        <div className="badges">
          <TrustTierBadge
            tier={r.trust_tier}
            onClick={() => setModal("trust")}
          />
          <span className="badge">{d.license.includes("BY-SA") ? "Separate share-alike demo · " + d.license + " · excluded from commercial API rights" : d.license}</span>
          <RatingPopover dag={d} />
          <button className="badge" onClick={() => setModal("fork")}>
            <GitFork size={14} />
            Fork
          </button>
          <button
            className="badge"
            title={r.content_hash_sha256}
            onClick={async () => {
              await navigator.clipboard.writeText(r.content_hash_sha256);
              setCopy(true);
            }}
          >
            <Copy size={13} />
            {copy
              ? "Copied SHA-256"
              : "SHA-256 " + r.content_hash_sha256.slice(0, 12) + "…"}
          </button>
        </div>
        <div className="tabbar">
          <Link href={"/dags/" + slug + "/compare"}>Compare revisions</Link>
          <Link href={"/dags/" + slug + "/pull-requests"}>Pull requests</Link>
          <button className="text-btn" onClick={() => setModal("version")}>
            Version {r.semver} ▾
          </button>
        </div>
      </header>
      <section className="panel">
        <div className="section-line">
          <h2>Recipe graph</h2>
          <div className="row">
            <span>Servings</span>
            <div className="segmented">
              {[1, 4, 50, 200, 500].map((n) => (
                <button
                  key={n}
                  aria-pressed={servings === n}
                  onClick={() => setServings(n)}
                >
                  {n}
                </button>
              ))}
            </div>
          </div>
        </div>
        <div className="row">
          <label className="check-label">
            <input
              type="checkbox"
              checked={subs}
              onChange={(e) => setSubs(e.target.checked)}
            />
            Show SUBSTITUTE edges
          </label>
          <label className="check-label">
            <input
              type="checkbox"
              checked={expanded}
              onChange={(e) => {
                setOverrides({});
                setExpanded(e.target.checked);
              }}
            />
            Expand sub-recipes
          </label>
        </div>
        <GraphCanvas
          cards={cards}
          links={links}
          label="Recipe directed acyclic graph"
        />
      </section>
      <details className="plate-book"><summary>Compose sides &amp; plating spec</summary><Composer key={key} withPlan recipeTitle={d.title} upstreamOperations={upstreamOperations} onSteps={steps=>setPlating({revision:key,steps})}/></details>
      <PersonaOverlayBar
        key={key}
        dag={d}
        servings={servings}
        apply={(result) => setOverlay(result ? { key, value: result } : null)}
      />
      {modal === "trust" && (
        <TrustVerificationModal
          dag={d}
          runId={runId}
          close={() => setModal("")}
        />
      )}
      {["fork", "version"].includes(modal) && (
        <ArticleAction
          mode={modal}
          dag={d}
          close={() => setModal("")}
          setVersion={setVersion}
        />
      )}
    </div>
  );
}
function TrustVerificationModal({
  dag,
  runId,
  close,
}: {
  dag: Dag;
  runId?: string;
  close: () => void;
}) {
  const s = useSession(),
    v = useResource<Verification>(`revisions/${dag.revision.id}/verify`);
  const [id, setId] = useState(runId ?? "");
  const fixture = useQuery({
    queryKey: ["fixture-run"],
    enabled: s.demo,
    queryFn: async () => (await import("@/lib/demo")).demoRun(),
  });
  const run = id || fixture.data || "";
  const record = useResource<Run>("runs/" + encodeURIComponent(run), !!run);
  const relevant = record.data?.orders.some(
    (o) => o.dag_revision_id === dag.revision.id,
  );
  const audit = useResource<Audit>(
    "runs/" + encodeURIComponent(run) + "/compliance",
    !!relevant,
  );
  const orders = new Set(
    record.data?.orders
      .filter((o) => o.dag_revision_id === dag.revision.id)
      .map((o) => o.order_id),
  );
  const nodes = new Set(
    record.data?.merged_graph.nodes
      .filter((n) => n.order_ids.some((o) => orders.has(o)))
      .map((n) => n.id),
  );
  const proofs =
    audit.data?.assertions.filter(
      (a) =>
        a.passed &&
        a.assertion_type === "HACCP_COOK_TEMP" &&
        nodes.has(a.node_id),
    ) ?? [];
  return (
    <Modal title="Trust verification" close={close}>
      <TrustTierBadge tier={dag.revision.trust_tier} />
      <h3 className="mt-4">Tier 1 · Graph lint</h3>
      <p>
        {dag.revision.lint_report.all_concepts_resolved
          ? "✓ All ingredient concepts resolved"
          : "Ingredient concepts unresolved"}{" "}
        · {dag.revision.lint_report.errors.length} errors ·{" "}
        {dag.revision.lint_report.warnings.length} warnings
      </p>
      <h3>Tier 2 · Telemetry evidence</h3>
      {!s.demo && (
        <label>
          Evidence run UUID
          <input value={id} onChange={(e) => setId(e.target.value)} />
        </label>
      )}
      {proofs.map((a) => (
        <p key={a.assertion_id} className="hash">
          {a.assertion_type} · {a.proof_hash_sha256}
        </p>
      ))}
      {!proofs.length && <p>No matching cook proof loaded.</p>}
      <h3>Tier 3 · Ed25519 signature</h3>
      {v.data && (
        <p role="status" className="notice">
          {v.data.valid && v.data.valid_attestations > 0
            ? "Ed25519 signature verified"
            : v.data.active_attestations
              ? "Signature verification failed"
              : "No active attestations"}{" "}
          · {v.data.valid_attestations} valid · content hash{" "}
          {v.data.content_hash_valid ? "verified" : "mismatch"}
        </p>
      )}
      <ErrorText error={v.error || record.error || audit.error} />
      <button onClick={() => v.refetch()}>Verify again</button>
    </Modal>
  );
}
function RatingPopover({ dag }: { dag: Dag }) {
  const s = useSession(),
    qc = useQueryClient(),
    ref = useRef<HTMLDivElement>(null),
    r = dag.revision;
  const rating = useMutation({
    mutationFn: (value: number) =>
      request(s, `revisions/${r.id}/ratings`, { rating: value }),
    onSuccess: async () => {
      ref.current?.hidePopover();
      await qc.invalidateQueries();
    },
  });
  return (
    <>
      <button className="badge" popoverTarget="rating-popover">
        <Star size={14} />
        {r.avg_rating ? showNumber(r.avg_rating) : "Unrated"} · Rate
      </button>
      <div
        className="rating-popover"
        popover="auto"
        ref={ref}
        id="rating-popover"
      >
        <h3>Community rating</h3>
        <p>{r.rating_count} ratings · Choose 1 to 5 stars.</p>
        <div className="row">
          {[1, 2, 3, 4, 5].map((n) => (
            <button
              aria-label={"Rate " + n + " stars"}
              key={n}
              disabled={rating.isPending}
              onClick={() => rating.mutate(n)}
            >
              <Star size={14} />
              {n}
            </button>
          ))}
        </div>
        <ErrorText error={rating.error} />
      </div>
    </>
  );
}
function ArticleAction({
  mode,
  dag,
  close,
  setVersion,
}: {
  mode: string;
  dag: Dag;
  close: () => void;
  setVersion: (v: string) => void;
}) {
  const fork = mode === "fork",
    s = useSession(),
    router = useRouter(),
    qc = useQueryClient(),
    [input, setInput] = useState(
      fork ? dag.slug + "-fork" : dag.revision.semver,
    );
  const mutation = useMutation({
    mutationFn: async () => {
      if (fork) {
        const d = await request<Dag>(s, `dags/${dag.id}/forks`, {
          slug: input,
          semver: dag.revision.semver,
        });
        router.push("/dags/" + d.slug);
      } else {
        await request(
          s,
          `dags/${dag.slug}?semver=${encodeURIComponent(input)}`,
        );
        setVersion(input);
      }
      await qc.invalidateQueries();
      close();
    },
  });
  return (
    <Modal
      title={fork ? "Fork this recipe" : "Select a revision"}
      close={close}
    >
      <form
        className="stack"
        onSubmit={(e) => {
          e.preventDefault();
          mutation.mutate();
        }}
      >
        <label>
          {fork ? "New recipe slug" : "Semantic version"}
          <input
            required
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
        </label>
        <button className="primary" disabled={mutation.isPending}>
          {fork ? "Create fork" : "Open revision"}
        </button>
        <ErrorText error={mutation.error} />
      </form>
    </Modal>
  );
}
function PersonaOverlayBar({
  dag,
  servings,
  apply,
}: {
  dag: Dag;
  servings: number;
  apply: (e: Evaluation | null) => void;
}) {
  const s = useSession(),
    [preset, setPreset] = useState<Preset | "token">("cardiac"),
    [token, setToken] = useState("");
  const m = useMutation({
    mutationFn: async () =>
      evaluate(
        s,
        dag.revision.id,
        preset === "token" ? token : await presetToken(s, preset),
        servings,
      ),
    onSuccess: (result) => {
      apply(result);
      setToken("");
    },
  });
  const reset = () => {
    m.reset();
    apply(null);
  };
  return (
    <section className="panel stack">
      <div className="kicker green">
        <ShieldCheck size={15} /> FOOD PERSONA
      </div>
      <h2>Persona overlay</h2>
      <div className="field-grid">
        <label>
          Persona or token
          <select
            disabled={m.isPending}
            value={preset}
            onChange={(e) => {
              reset();
              setPreset(e.target.value as typeof preset);
            }}
          >
            {Object.entries(presets).map(([k, p]) => (
              <option key={k} value={k}>
                {p.label}
              </option>
            ))}
            <option value="token">Paste scoped token</option>
          </select>
        </label>
        {preset === "token" && (
          <label>
            Scoped constraint token
            <input
              type="password"
              autoComplete="off"
              value={token}
              onChange={(e) => {
                reset();
                setToken(e.target.value);
              }}
            />
          </label>
        )}
      </div>
      <button
        className="primary"
        disabled={m.isPending || (preset === "token" && !token)}
        onClick={() => {
          reset();
          m.mutate();
        }}
      >
        Evaluate recipe
      </button>{" "}
      <ErrorText error={m.error} />
      {m.data && (
        <>
          <p className="notice">
            <ShieldCheck size={16} className="inline" /> Scoped Token Verified:
            0 diagnosis codes or PII transmitted
          </p>
          <h3>{m.data.status}</h3>
          {m.data.applied_substitutions.map((a) => (
            <p key={a.node_id}>
              <Check size={14} className="inline" /> SUBSTITUTE ·{" "}
              {ingredient(a.from_concept_uri)} → {ingredient(a.to_concept_uri)}
            </p>
          ))}
          {m.data.iddsi_modifications.map((t) => (
            <p key={t.node_id}>
              {t.max_particle_size_mm === 15
                ? "IDDSI L6: ≤ 15mm"
                : t.max_particle_size_mm === 4
                  ? "IDDSI L5: ≤ 4mm"
                  : "IDDSI texture check"}{" "}
              · {t.node_id}
            </p>
          ))}
          <h3>Nutrient compliance per serving</h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  {["Nutrient", "Minimum", "Actual", "Maximum", "Check"].map(
                    (x) => (
                      <th key={x}>{x}</th>
                    ),
                  )}
                </tr>
              </thead>
              <tbody>
                {Object.entries(m.data.nutrient_check_table).map(([k, v]) => (
                  <tr key={k}>
                    <th>{titleCase(k)}</th>
                    <td>{v.minimum ?? "—"}</td>
                    <td>
                      {v.actual == null ? "Unknown" : showNumber(v.actual)}
                    </td>
                    <td>{v.maximum ?? "—"}</td>
                    <td>{v.passed ? "✓ Pass" : "⚠ Review"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {m.data.violations?.length ||
          m.data.review_reasons?.length ||
          m.data.conflicts.length ? (
            <pre>
              {JSON.stringify(
                [
                  ...(m.data.violations ?? []),
                  ...(m.data.review_reasons ?? []),
                  ...m.data.conflicts,
                ],
                null,
                2,
              )}
            </pre>
          ) : null}
          {m.data.sourcing_requirements.length > 0 && (
            <Offers
              concepts={m.data.sourcing_requirements.map((r) => r.concept_uri)}
              initial={m.data.applied_substitutions[0]?.to_concept_uri}
            />
          )}
        </>
      )}
    </section>
  );
}
function Offers({
  concepts,
  initial,
}: {
  concepts: string[];
  initial?: string;
}) {
  const s = useSession(),
    [concept, setConcept] = useState(initial ?? concepts[0]);
  const channels = [
    "BROADLINE_WHOLESALE",
    "LOCAL_PRODUCER_LOT",
    "RETAIL_SINGLE_UNIT",
  ];
  const offers = useMutation({
    mutationFn: () =>
      Promise.all(
        channels.map(async (channel) => ({
          channel,
          offers: (
            await request<{ results: SupplierOfferV1[] }>(s, "offers/search", {
              ingredient_concept_uri: concept,
              channel_type: channel,
            })
          ).results,
        })),
      ),
  });
  return (
    <div className="stack">
      <h3>Supplier offers</h3>
      <p className="muted">
        {s.demo
          ? "These sample offers demonstrate comparison across channels; they are not current supplier quotes."
          : `Preview offers across channels when a supplier-offer service is connected. ${SITE_NAME} product price estimates are modeled benchmarks, not supplier quotes or confirmation of availability.`}
      </p>
      <label>
        Ingredient
        <select
          value={concept}
          onChange={(e) => {
            setConcept(e.target.value);
            offers.reset();
          }}
        >
          {[...new Set(concepts)].map((c) => (
            <option key={c} value={c}>
              {ingredient(c)}
            </option>
          ))}
        </select>
      </label>
      <button
        type="button"
        disabled={offers.isPending}
        onClick={() => offers.mutate()}
      >
        Preview multi-channel offers
      </button>
      <ErrorText error={offers.error} />
      {offers.data?.map((g) => (
        <div key={g.channel}>
          <h4>{titleCase(g.channel)}</h4>
          {g.offers.length
            ? g.offers.map((o) => (
                <p key={o.offer_id}>
                  <span className="badge">Seller · {o.seller.seller_id}</span>{" "}
                  <span className="badge">
                    Carrier · {o.fulfillment_carrier.fulfillment_carrier_id}
                  </span>{" "}
                  · {o.availability.lead_time_minutes} min
                </p>
              ))
            : "No matching offers"}
        </div>
      ))}
    </div>
  );
}
