"use client";
import { API_ORIGIN } from "@/lib/site";
import Link from "next/link";
import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { BookOpen, TriangleAlert } from "lucide-react";
import type { Conflict, Diet } from "@/types/api";
import { bounds, titleCase, unit } from "@/lib/domain";
import { request } from "@/lib/api-client";
import {
  Crumb,
  ErrorText,
  EvidenceGradeBadge,
  TrustTierBadge,
  useResource,
  useSession,
} from "./shell";
export function DietDirectory({ slug }: { slug?: string }) {
  const session = useSession();
  const rows = useResource<Diet[]>(session.demo ? "diets" : "diets?edition=v1"),
    single = useResource<Diet>(
      "diets/" + encodeURIComponent(slug ?? "") + (session.demo ? "" : "?edition=v1"),
      !!slug,
    ),
    d = single.data;
  return (
    <div className="wrap">
      <Crumb section="Diet protocols" title={d?.title} />
      <header className="article-head">
        <div className="kicker green">
          <BookOpen size={15} /> DIET/V1
        </div>
        <h1>
          {slug ? (d?.title ?? "Diet protocol") : "Diet protocol commons"}
        </h1>
        {d ? (
          <code className="uri">{d.canonical_uri}</code>
        ) : (
          <p>
            Explore clinical nutrition standards and flourishing protocols, then
            compare their per-meal constraints.
          </p>
        )}
      </header>
      <ErrorText error={rows.error || single.error} />
      {d && (
        <section className="panel stack">
          <div className="badges">
            <TrustTierBadge tier={d.trust_tier} />
            <EvidenceGradeBadge grade={d.evidence_grade} />
          </div>
          <p>
            {titleCase(d.track)} · {d.issuing_body}
          </p>
          <h3>Protocol rules</h3>
          <BoundTable merged={bounds([d])} />
          {Object.entries(d.rules)
            .filter(
              ([k, v]) =>
                k !== "per_meal_nutrient_envelope" &&
                v != null &&
                (typeof v !== "object" || Object.keys(v).length),
            )
            .map(([k, v]) => (
              <p key={k}>
                {titleCase(k)} ·{" "}
                {Array.isArray(v)
                  ? v.map(String).join(", ")
                  : typeof v === "object"
                    ? JSON.stringify(v)
                    : String(v)}
              </p>
            ))}
          <h3>Citations</h3>
          <ul className="plain-list">
            {d.citations.map((c) => (
              <li key={c.uri}>
                <a href={c.uri} rel="noreferrer">
                  {c.title} ↗
                </a>
              </li>
            ))}
          </ul>
          {d.fhir_mappings && (
            <>
              <h3>HL7 FHIR R4 mappings</h3>
              {[
                ...(d.fhir_mappings.from_fhir_r4 ?? []),
                ...(d.fhir_mappings.to_fhir_r4 ?? []),
              ].map((c, i) => (
                <p key={i}>
                  <code>{c.code}</code> · {c.fhir_path} · {c.code_system_uri}
                </p>
              ))}
            </>
          )}
        </section>
      )}
      {rows.data && <ProtocolConflictTester diets={rows.data} initial={slug} />}
      <Link className="link" href="/developers">Building Food-as-Medicine or Medically Tailored Meals? Explore protocol checks at {new URL(API_ORIGIN).host} →</Link>
      {!slug && (
        <div className="cols">
          {(["CLINICAL_REMEDIATION", "PROACTIVE_FLOURISHING"] as const).map(
            (track, i) => (
              <section className="panel" key={track}>
                <h2>{i ? "Proactive flourishing" : "Clinical remediation"}</h2>
                <p className="muted">
                  {i
                    ? "Evidence-graded dietary patterns"
                    : "Medically tailored meal protocols"}
                </p>
                {rows.data
                  ?.filter((d) => d.track === track)
                  .map((d) => (
                    <Link
                      className="protocol-link"
                      key={d.id}
                      href={"/diets/" + d.slug}
                    >
                      <h3>{d.title} ↗</h3>
                      <div className="badges">
                        <TrustTierBadge tier={d.trust_tier} />
                        <EvidenceGradeBadge grade={d.evidence_grade} />
                      </div>
                    </Link>
                  ))}
              </section>
            ),
          )}
        </div>
      )}

    </div>
  );
}
function BoundTable({ merged }: { merged: ReturnType<typeof bounds> }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Nutrient</th>
            <th>Minimum</th>
            <th>Maximum</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(merged).map(([n, b]) => (
            <tr key={n}>
              <th>{titleCase(n)}</th>
              <td>{b.minimum ?? "—"}</td>
              <td>{b.maximum ?? "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function ProtocolConflictTester({
  diets,
  initial,
}: {
  diets: Diet[];
  initial?: string;
}) {
  const session = useSession(),
    [selected, setSelected] = useState<string[]>(initial ? [initial] : []);
  const merge = useMutation({
    mutationFn: async () => {
      const protocols = diets.filter((d) => selected.includes(d.slug)),
        merged = bounds(protocols);
      const result =
        session.demo || session.apiKey
          ? await request<{ conflicts: Conflict[] }>(
              session,
              "diets/check-conflicts",
              { linked_diet_uris: protocols.map((d) => d.canonical_uri) },
            )
          : {
              conflicts: Object.entries(merged)
                .filter(([, b]) => (b.minimum ?? 0) > (b.maximum ?? Infinity))
                .map(([nutrient, b]) => ({
                  nutrient,
                  unit: unit(nutrient),
                  min_source: b.min_source!,
                  min_value: b.minimum!,
                  max_source: b.max_source!,
                  max_value: b.maximum!,
                })),
            };
      return { ...result, merged };
    },
  });
  return (
    <section className="panel stack">
      <h2>Protocol conflict tester</h2>
      <p>
        Choose two or more protocols to compare their tightest per-meal bounds.
      </p>
      <div className="chips">
        {diets.map((d) => (
          <button
            disabled={merge.isPending}
            key={d.id}
            aria-pressed={selected.includes(d.slug)}
            onClick={() => {
              merge.reset();
              setSelected(
                selected.includes(d.slug)
                  ? selected.filter((k) => k !== d.slug)
                  : [...selected, d.slug],
              );
            }}
          >
            {d.title}
          </button>
        ))}
      </div>
      <button
        className="primary"
        onClick={() => merge.mutate()}
        disabled={merge.isPending || selected.length < 2}
      >
        Check constraints
      </button>
      <ErrorText error={merge.error} />
      {merge.data && (
        <>
          {merge.data.conflicts.length ? (
            <div className="alert" role="alert">
              <h3>
                <TriangleAlert size={16} className="inline" /> NEEDS_RD_REVIEW
              </h3>
              {merge.data.conflicts.map((c) => (
                <p key={c.nutrient}>
                  {titleCase(c.nutrient)} · {c.min_value} {c.unit} minimum (
                  {c.min_source}) vs {c.max_value} {c.unit} maximum (
                  {c.max_source})
                </p>
              ))}
            </div>
          ) : (
            <p className="notice">✓ No conflicting nutrient bounds</p>
          )}
          <BoundTable merged={merge.data.merged} />
        </>
      )}
    </section>
  );
}
