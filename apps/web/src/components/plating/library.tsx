"use client";
import { useState } from "react";
import Link from "next/link";
import { edition, appliedLink } from "./edition";
import { SourcePedigreePill, MythCalloutBadge } from "./pedigree";
import Markdown from "react-markdown";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";

export function Prose({ text }: { text: string }) {
  return (
    <Markdown remarkPlugins={[remarkMath]} rehypePlugins={[rehypeKatex]}>
      {text}
    </Markdown>
  );
}
export function PlateHeader({
  title,
  summary,
}: {
  title: string;
  summary: string;
}) {
  return (
    <header className="plate-header">
      <div>
        <p className="eyebrow">Knowing Food · Handbook IV</p>
        <h1>{title}</h1>
        <p className="t-lede">{summary}</p>
      </div>
      <nav aria-label="Gastrophysics library">
        {["plating", "pairing", "myths", "references"].map((p) => (
          <Link key={p} href={"/" + p}>
            {p}
          </Link>
        ))}
      </nav>
    </header>
  );
}
export function Filter({
  label,
  values,
  value,
  onChange,
}: {
  label: string;
  values: string[];
  value: string;
  onChange: (s: string) => void;
}) {
  return (
    <label>
      {label}
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        {values.map((k) => (
          <option key={k} value={k}>
            {k.replaceAll("_", " ")}
          </option>
        ))}
      </select>
    </label>
  );
}
function proofLink(route: string, id: string) {
  const site: Record<string, string> = {
    "MYTH-P01": "#lab-geometry",
    "MYTH-P02": "#lab-color",
    "MYTH-P03": "#ap-01",
    "MYTH-P04": "#lab-matrix",
    "MYTH-P05": "#lab-geometry",
    "MYTH-P06": "#lab-geometry",
    "MYTH-P07": "#lab-geometry",
    "MYTH-P08": "#law-01",
    "MYTH-P09": "#composer",
    "MYTH-P10": "#lab-matrix",
    "MYTH-P11": "#lab-thermal",
    "MYTH-P12": "#lab-thermal",
    "MYTH-P13": "#case-5",
    "MYTH-P14": "#lab-lighting",
    "MYTH-P15": "#appetite",
  };
  return route === "/plating" || route === "/pairing"
    ? route + (site[id] ?? "")
    : route;
}
export function Knowledge({ kind }: { kind: "myths" | "references" }) {
  const [q, setQ] = useState(""),
    [group, setGroup] = useState("All"),
    [status, setStatus] = useState("All");
  const myths = kind === "myths",
    match = (s: string) => s.toLowerCase().includes(q.toLowerCase());
  const rows = edition.myths.filter(
    (r) =>
      match(r.myth_statement + " " + r.myth_id + " " + r.empirical_truth) &&
      (group === "All" || r.domain === group) &&
      (status === "All" || r.verdict_badge === status),
  );
  const refs = edition.references.filter(
    (r) =>
      match([r.ref_id, r.title, r.authors, r.fundamentals_covered].join(" ")) &&
      (group === "All" || String(r.tier) === group) &&
      (status === "All" || r.priority_tier === status),
  );
  return (
    <>
      <div className="plate-filters">
        <label>
          Search {kind}
          <input
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
        </label>
        <Filter
          label={myths ? "Domain" : "Reference tier"}
          values={[
            "All",
            ...(myths
              ? [
                  ...new Set([
                    ...edition.myths.map((r) => r.domain),
                    "culinary_physics",
                  ]),
                ]
              : ["1", "2", "3", "4"]),
          ]}
          value={group}
          onChange={setGroup}
        />
        <Filter
          label={myths ? "Verdict" : "Priority"}
          values={[
            "All",
            ...new Set(
              myths
                ? edition.myths.map((r) => r.verdict_badge)
                : edition.references.map((r) => r.priority_tier),
            ),
          ]}
          value={status}
          onChange={setStatus}
        />
      </div>
      <p role="status">{myths ? rows.length : refs.length} records</p>
      {myths
        ? rows.map((m) => (
            <article
              className="plate-record"
              key={m.myth_id}
              id={m.myth_id.toLowerCase()}
            >
              <aside>
                {m.myth_id}
                <small>{m.domain.replaceAll("_", " ")}</small>
              </aside>
              <div>
                <span className="plate-verdict">{m.verdict_badge}</span>
                <h2>{m.myth_statement}</h2>
                <Prose text={m.empirical_truth} />
                <h3>Kitchen rule</h3>
                <Prose text={m.kitchen_and_api_rule} />
                <SourcePedigreePill refIds={m.ref_ids} />
                <nav>
                  {[
                    ...m.linked_routes,
                    ...m.linked_spec_ids,
                    ...m.linked_rule_ids.filter((k) =>
                      /^(LAW|AP|BEV)-/.test(k),
                    ),
                  ].map((k) => (
                    <Link
                      key={k}
                      href={
                        k.startsWith("/")
                          ? proofLink(k, m.myth_id)
                          : appliedLink(k)
                      }
                    >
                      {k}
                    </Link>
                  ))}
                </nav>
              </div>
            </article>
          ))
        : refs.map((r) => (
            <article
              className="plate-record"
              key={r.ref_id}
              id={r.ref_id.toLowerCase()}
            >
              <aside>
                {r.ref_id}
                <small>
                  Tier {r.tier} · {r.priority_tier}
                </small>
              </aside>
              <div>
                <span className="plate-verdict">
                  {r.corpus_firewalled
                    ? "Citation only · corpus firewalled"
                    : "Citation / physical constant"}
                </span>
                <h2>
                  <a href={r.primary_url_or_doi}>{r.title}</a>
                </h2>
                <p>
                  {r.authors} · {r.publication} · {r.year}
                </p>
                <Prose text={r.replication_caveats} />
                <p>{r.computational_utility}</p>
                <nav aria-label="Applied in">
                  {r.applied_in.map((id) => (
                    <Link key={id} href={appliedLink(id)}>
                      {id}
                    </Link>
                  ))}
                </nav>
              </div>
            </article>
          ))}
    </>
  );
}

export function Operations() {
  const [group, setGroup] = useState("All"),
    [mode, setMode] = useState("All");
  return (
    <section>
      <h2>Plating operations</h2>
      <div className="plate-filters">
        <Filter
          label="Cluster"
          value={group}
          onChange={setGroup}
          values={["All", ..."ABCDEFG"]}
        />
        <Filter
          label="Mode"
          value={mode}
          onChange={setMode}
          values={["All", "home", "commercial", "clinical_iddsi"]}
        />
      </div>
      <div className="plate-ops">
        {edition.operations
          .filter(
            (o) =>
              (group === "All" || o.cluster === group) &&
              (mode === "All" || o.modes.includes(mode)),
          )
          .map((o) => (
            <details key={o.id}>
              <summary>
                <small>
                  {o.op_id} · Cluster {o.cluster}
                </small>
                {o.title}
              </summary>
              {[
                ["Control", o.controls],
                ["Acceptance", o.gates],
                ["Recovery", o.recovery],
              ].map(([label, t]) => (
                <div key={label}>
                  <h4>{label}</h4>
                  <Prose text={t} />
                </div>
              ))}
              <nav>
                {o.upstream_specs.map((k) => (
                  <Link key={k} href={appliedLink(k)}>
                    {k}
                  </Link>
                ))}
                <Link href={appliedLink(o.id)}>{o.id}</Link>
              </nav>
              <SourcePedigreePill refIds={o.ref_ids} />
            </details>
          ))}
      </div>
    </section>
  );
}
export function Rules() {
  const [category, set] = useState("All");
  return (
    <section>
      <h2>Pairing laws and failure catalog</h2>
      <Filter
        label="Failure class"
        values={[
          "All",
          ...new Set(
            edition.rules.flatMap((r) =>
              "category" in r && r.category ? [r.category] : [],
            ),
          ),
        ]}
        value={category}
        onChange={set}
      />
      {edition.rules
        .filter((r) => category === "All" || r.category === category)
        .map((r) => (
          <article className="plate-record" key={r.id} id={r.id.toLowerCase()}>
            <aside>
              {r.id}
              <small>{r.severity}</small>
            </aside>
            <div>
              <h3>{r.title}</h3>
              <Prose text={r.mechanism} />
              {r.recovery && (
                <>
                  <h4>Recovery</h4>
                  <Prose text={r.recovery} />
                </>
              )}
              <SourcePedigreePill refIds={r.ref_ids} />
              {r.related_myth_ids.map((id) => (
                <MythCalloutBadge key={id} mythId={id} />
              ))}
            </div>
          </article>
        ))}
    </section>
  );
}

export function AnchorMatrix() {
  const [q, setQ] = useState(""),
    [reverse, setReverse] = useState(false);
  const matrix = edition.tables["4.3"];
  return (
    <section>
      <h2>Anchor-to-plate lookup</h2>
      <label>
        Filter components
        <input value={q} onChange={(e) => setQ(e.target.value)} />
      </label>
      <button onClick={() => setReverse(!reverse)}>
        Sort anchor {reverse ? "↑" : "↓"}
      </button>
      <div className="plate-scroll">
        <table>
          <thead>
            <tr>
              {matrix.columns.map((c) => (
                <th key={c}>{c}</th>
              ))}
              <th>Evidence</th>
            </tr>
          </thead>
          <tbody>
            {matrix.rows
              .filter((r) =>
                r.cells.join(" ").toLowerCase().includes(q.toLowerCase()),
              )
              .sort(
                (a, b) =>
                  a.cells[0].localeCompare(b.cells[0]) * (reverse ? -1 : 1),
              )
              .map((r) => (
                <tr key={r.cells[0]}>
                  {r.cells.map((s, i) => (
                    <td key={i}>
                      <Prose text={s} />
                    </td>
                  ))}
                  <td>
                    <SourcePedigreePill refIds={r.ref_ids} />
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
