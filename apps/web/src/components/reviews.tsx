"use client";
import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { request } from "@/lib/api-client";
import { Crumb, ErrorText, useResource, useSession } from "./shell";
import { GraphCanvas, recipeNodes } from "./graph";
import type { Changes, Dag, Graph, Page, Pull } from "@/types/api";
import { showNumber, titleCase } from "@/lib/domain";
export function Reviews({ slug, queue }: { slug: string; queue: boolean }) {
  const d = useResource<Dag>("dags/" + encodeURIComponent(slug)),
    prs = useResource<Page<Pull>>(
      "dags/" + d.data?.id + "/pull-requests",
      !!d.data,
    );
  const [selection, select] = useState(""),
    p = prs.data?.items.find((p) => p.id === selection) ?? prs.data?.items[0];
  return (
    <div className="wrap">
      <Crumb section="Recipes" title={d.data?.title} />
      <header className="article-head">
        <h1>{queue ? "Pull requests" : "Compare revisions"}</h1>
        <Link href={"/dags/" + slug}>{d.data?.title} ↗</Link>
        <div className="tabbar">
          <Link href={"/dags/" + slug + "/compare"}>Visual diff</Link>
          <Link href={"/dags/" + slug + "/pull-requests"}>PR queue</Link>
        </div>
      </header>
      {(d.isLoading || (d.data && prs.isLoading)) && <p role="status">Loading recipe revisions…</p>}
      <ErrorText error={d.error || prs.error} />
      {(d.error || prs.error) && <button onClick={() => void (d.error ? d.refetch() : prs.refetch())}>Retry comparison</button>}
      {prs.data?.items.length === 0 && (
        <p className="empty">No pull requests for this recipe.</p>
      )}
      {!!prs.data?.items.length && (
        <label>
          Pull request
          <select value={p?.id} onChange={(e) => select(e.target.value)}>
            {prs.data.items.map((p) => (
              <option key={p.id} value={p.id}>
                {p.status} · {p.title}
              </option>
            ))}
          </select>
        </label>
      )}
      {p && d.data && <Review key={p.id} pull={p} target={d.data} />}
    </div>
  );
}
function states(change: Changes) {
  return Object.fromEntries(
    ["added", "removed", "changed"].flatMap((k) =>
      change[k as keyof Changes].map((id) => [
        id,
        k === "changed" ? "modified" : k,
      ]),
    ),
  );
}
function Review({ pull, target }: { pull: Pull; target: Dag }) {
  const s = useSession(),
    client = useQueryClient();
  const catalogRows = useQuery({
    queryKey: ["review-sources", s.demo],
    queryFn: ({ signal }) => request<Page<Dag>>(s, "dags?limit=100", undefined, signal),
    select: page => page.items,
    retry: false,
  });
  const [override, setOverride] = useState(""),
    [version, setVersion] = useState(""),
    [sourceSlug, setSourceSlug] = useState<string>(),
    [selectedSlug, setSelectedSlug] = useState(""),
    forks =
      catalogRows.data?.filter((d) => d.parent_dag_id === target.id) ?? [],
    fork = forks[0];
  const old = useResource<Dag>(
    `dags/${encodeURIComponent(selectedSlug)}?semver=${encodeURIComponent(override)}`,
    !!selectedSlug && !!override,
  );
  const source = [old.data, ...(catalogRows.data ?? [])].find(
    (d) => d?.revision.id === pull.source_revision_id,
  );
  const merge = useMutation({
    mutationFn: () => request<Pull>(s, `pull-requests/${pull.id}/merge`, {}),
    onSuccess: () => client.invalidateQueries(),
  });
  const marks = states(pull.diff_summary.nodes),
    edges = states(pull.diff_summary.edges),
    a = target.revision,
    b = source?.revision;
  const union: Graph = {
    nodes: [
      ...new Map(
        [...a.graph.nodes, ...(b?.graph.nodes ?? [])].map((n) => [
          n.node_id,
          n,
        ]),
      ).values(),
    ],
    edges: [
      ...new Map(
        [...a.graph.edges, ...(b?.graph.edges ?? [])].map((e) => [
          e.from_node_id + ":" + e.to_node_id + ":" + e.type,
          e,
        ]),
      ).values(),
    ],
  };
  return (
    <section className="panel stack">
      <div className="section-line">
        <h2>{pull.title}</h2>
        <span className="badge">{merge.data?.status ?? pull.status}</span>
      </div>
      <p>{pull.rationale}</p>
      {b ? (
        <>
          <div className="notice">
            <h3>Nutrition &amp; allergen delta</h3>
            {[
              ...new Set([
                ...Object.keys(a.nutrition_per_serving),
                ...Object.keys(b.nutrition_per_serving),
              ]),
            ]
              .filter(
                (n) =>
                  a.nutrition_per_serving[n] !== b.nutrition_per_serving[n],
              )
              .map((n) => (
                <div key={n}>
                  {titleCase(n)} ·{" "}
                  {a.nutrition_per_serving[n] == null
                    ? "unknown"
                    : showNumber(a.nutrition_per_serving[n])}{" "}
                  →{" "}
                  {b.nutrition_per_serving[n] == null
                    ? "unknown"
                    : showNumber(b.nutrition_per_serving[n])}
                  {a.nutrition_per_serving[n] != null &&
                    b.nutrition_per_serving[n] != null &&
                    " (Δ " +
                      showNumber(
                        b.nutrition_per_serving[n] - a.nutrition_per_serving[n],
                      ) +
                      ")"}
                </div>
              ))}
            {[
              ...new Set([
                ...Object.keys(a.allergens),
                ...Object.keys(b.allergens),
              ]),
            ]
              .filter((n) => a.allergens[n] !== b.allergens[n])
              .map((n) => (
                <div key={n}>
                  ⚠ {titleCase(n)} · {a.allergens[n] ?? "UNKNOWN"} →{" "}
                  {b.allergens[n] ?? "UNKNOWN"}
                </div>
              ))}
          </div>
        </>
      ) : (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            setSelectedSlug((sourceSlug ?? fork?.slug ?? "").trim());
            setOverride(version.trim());
          }}
        >
          <p>
            The source revision is outside the current catalog. Its recorded
            node and edge changes appear below.
          </p>
          <label>
            Source fork slug
            <input value={sourceSlug ?? fork?.slug ?? ""} list="review-source-forks"
              onChange={e => { setSourceSlug(e.target.value); }} required />
            <datalist id="review-source-forks">{forks.map(d => <option key={d.id} value={d.slug} />)}</datalist>
          </label>
          <label>
            Source fork version
                <input
                  value={version}
                  onChange={(e) => setVersion(e.target.value)}
                />
              </label>
          <button>Load revision</button>
        </form>
      )}
      <div className="badges">
        {Object.entries(marks).map(([n, m]) => (
          <span
            className={"badge " + (m === "added" ? "safe" : "warn")}
            key={n}
          >
            {m === "added"
              ? "+ ADDED"
              : m === "modified"
                ? "~ MODIFIED"
                : "− REMOVED"}{" "}
            · {n}
          </span>
        ))}
      </div>
      <GraphCanvas
        cards={recipeNodes(union, marks)}
        links={union.edges.map((e) => ({
          ...e,
          mark: edges[e.from_node_id + ":" + e.to_node_id + ":" + e.type],
        }))}
        label="Union graph diff"
      />
      <button
        className="primary"
        disabled={pull.status !== "OPEN" || merge.isPending || !!merge.data}
        onClick={() => merge.mutate()}
      >
        Merge pull request
      </button>
      <ErrorText error={merge.error || old.error || catalogRows.error} />
    </section>
  );
}
