"use client";

import Link from "next/link";
import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import handbook from "../../public/specifications/stack2/specs/KHB/KHB-0005.json";
import { DIET_PROTOCOL_CODE_SYSTEM } from "@/lib/site";
import { request } from "@/lib/api-client";
import { useSession, ErrorText } from "./shell";

const protocols = handbook.data.protocols;
const lenses = handbook.data.divergence;
const presets = [
  {
    name: "Active loss, diabetes, CKD and HF",
    slugs: [
      "glp1-phase-b-active-loss",
      "t2d",
      "ckd-stage-3-5-nd",
      "heart-failure",
    ],
  },
  {
    name: "Purée, dialysis, Kosher and peanut allergy",
    slugs: ["iddsi-level-4-pureed", "renal-eskd-hd", "kosher"],
  },
  {
    name: "Pregnancy, GDM, celiac and vegetarian",
    slugs: ["pregnancy-lactation", "gdm", "celiac", "lacto-ovo-vegetarian"],
  },
  {
    name: "Low-FODMAP, vegan and endurance",
    slugs: ["ibs-low-fodmap-phase-1", "vegan", "sports-endurance"],
  },
  {
    name: "Warfarin, HF and GLP-1 off-ramp",
    slugs: ["drug-warfarin", "heart-failure", "glp1-phase-d-off-ramp"],
  },
];
type Result = {
  bounds?: {
    key: string;
    min: number | null;
    max: number | null;
    exclusive: boolean;
    scope: string;
    unit: string;
    period: string;
  }[];
  conflicts?: {
    kind: string;
    code?: string;
    nutrient_key?: string;
    blocked?: string;
    winner?: string;
  }[];
  culinary_mitigations?: string[];
  coding_tags?: { code: string }[];
  nutrition_order_r4?: unknown;
  GLP1CompatibilityScore?: number | null;
  subscores?: Record<string, number | null>;
  blocking_reasons?: { rule: string; detail: string }[];
  clinical_governance: {
    requires_rd_supervision: boolean;
    clinical_disclaimer: string;
    evidence_citations: string[];
    calculation_trace: string[];
  };
};
const readable = (s: string) => s.replaceAll("-", " ").replaceAll("_", " ");
export function DietWorkbench({
  view = "directory",
  slug,
}: {
  view?: "directory" | "stack" | "score";
  slug?: string;
}) {
  const session = useSession();
  return <DietForm key={session.kitchenMode} view={view} slug={slug} />;
}
function DietForm({
  view,
  slug,
}: {
  view: "directory" | "stack" | "score";
  slug?: string;
}) {
  const session = useSession();
  const [lens, setLens] = useState<keyof typeof lenses>("US_FED_DGA_2025");
  const [category, setCategory] = useState("");
  const [selected, setSelected] = useState<string[]>([]);
  const [peanut, setPeanut] = useState(false);
  const [kg, setKg] = useState(""),
    [age, setAge] = useState(""),
    [vitK, setVitK] = useState("");
  const [phase, setPhase] = useState("glp1-phase-b-active-loss"),
    [product, setProduct] = useState("");
  const [preview, setPreview] = useState(false);
  const mode = session.kitchenMode || "home";
  const selection = protocols.find((p) => p.slug === slug);
  const submit = useMutation({
    mutationFn: async () => {
      if (session.demo)
        throw new Error(
          "Use an API key in live mode to evaluate clinical protocols.",
        );
      const stack = {
        protocol_slugs: view === "score" ? [phase, ...selected] : selected,
        authority_profile_code: lens,
        kitchen_mode: mode,
        patient_context: {
          ...(kg ? { reference_body_weight_kg: Number(kg) } : {}),
          ...(age ? { age_years: Number(age) } : {}),
          ...(vitK ? { daily_vit_k_target_ug: Number(vitK) } : {}),
          allergen_kas_codes: peanut ? ["KAS-001"] : [],
        },
      };
      if (view === "score")
        return request<Result>(session, "diets/evaluate-product", {
          ...stack,
          ...(/^\d+$/.test(product)
            ? { gtin: product }
            : { canonical_product_id: product }),
        });
      if (preview && mode === "commercial")
        return request<Result>(session, "diets/fhir/nutrition-order", {
          ...stack,
          fhir_nutrition_order: {
            resourceType: "NutritionOrder",
            status: "draft",
            intent: "proposal",
            patient: { reference: "Patient/example" },
            dateTime: "2026-12-14T00:00:00Z",
            oralDiet: {
              type: selected.map((code) => ({
                coding: [
                  {
                    system: DIET_PROTOCOL_CODE_SYSTEM,
                    code,
                  },
                ],
              })),
            },
          },
        });
      return request<Result>(session, "diets/resolve-stack", stack);
    },
  });
  const result = submit.data;
  const name = selection
    ? readable(selection.slug)
    : view === "stack"
      ? "Multi-diet conflict tester"
      : view === "score"
        ? "GLP-1 compatibility inspector"
        : "Diet protocols";
  return (
    <div className="wrap">
      <header className="article-head">
        <h1>{name}</h1>
        <nav className="chips">
          <Link href="/diets">Directory</Link>
          <Link href="/diets/conflict-tester">Conflict tester</Link>
          <Link href="/diets/glp-1">GLP-1 inspector</Link>
        </nav>
      </header>
      {view === "directory" && (
        <>
          <section className="panel stack">
            <label>
              Authority lens{" "}
              <select
                value={lens}
                onChange={(e) => setLens(e.target.value as keyof typeof lenses)}
              >
                {Object.keys(lenses).map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
            </label>
            <p>
              Daily reference limits under this lens are{" "}
              {lenses[lens].sodium_mg.toLocaleString()} mg sodium and{" "}
              {lenses[lens].sat_fat_pct_kcal}% of energy from saturated fat.
              Dairy guidance is {lenses[lens].dairy}.
            </p>
            {selection ? (
              <>
                <p>
                  {selection.code} · {selection.category} · Precedence tier{" "}
                  {selection.tier}
                </p>
                <ul>
                  {selection.bounds.map((b, i) => (
                    <li key={i}>
                      {readable(b.key)} · {b.scope} · {b.min ?? "—"} to{" "}
                      {b.max ?? "—"}
                    </li>
                  ))}
                </ul>
                <p>
                  Exclusions:{" "}
                  {selection.exclude.map(readable).join(", ") ||
                    "None specified"}
                </p>
                <p>
                  Required checks:{" "}
                  {selection.require.map(readable).join(", ") ||
                    "See nutrient bounds"}
                </p>
              </>
            ) : (
              <>
                <Link className="protocol-link" href="/diets/glp-1">
                  <h2>GLP-1 compatibility</h2>
                  <p>Inspect a product by phase and symptom modifier ↗</p>
                </Link>
                <label>
                  Category{" "}
                  <select
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                  >
                    <option value="">All categories</option>
                    {[...new Set(protocols.map((p) => p.category))].map((c) => (
                      <option key={c}>{c}</option>
                    ))}
                  </select>
                </label>
                <div className="cols">
                  {protocols
                    .filter((p) => !category || p.category === category)
                    .map((p) => (
                      <Link
                        className="protocol-link"
                        href={"/diets/" + p.slug}
                        key={p.code}
                      >
                        {readable(p.slug)} <small>{p.code}</small>
                      </Link>
                    ))}
                </div>
              </>
            )}
          </section>
          <p>
            KnownFood DIET/V2 implementation policy, December 2026. Clinical
            decisions require a review of patient-specific evidence.
          </p>
        </>
      )}
      {view !== "directory" && (
        <form
          className="panel stack"
          onChange={() => submit.reset()}
          onSubmit={(e) => {
            e.preventDefault();
            submit.mutate();
          }}
        >
          {view === "stack" ? (
            <>
              <h2>Worked stacks</h2>
              <div className="chips">
                {presets.map((p, i) => (
                  <button
                    type="button"
                    key={p.name}
                    onClick={() => {
                      setSelected(p.slugs);
                      setPeanut(i === 1);
                      setVitK(i === 4 ? "100" : "");
                      submit.reset();
                    }}
                  >
                    {p.name}
                  </button>
                ))}
              </div>
            </>
          ) : (
            <>
              <label>
                Product UUID or GTIN{" "}
                <input
                  required
                  value={product}
                  onChange={(e) => setProduct(e.target.value.trim())}
                />
              </label>
              <div className="chips">
                {protocols
                  .filter((p) => p.slug.startsWith("glp1-phase-"))
                  .map((p) => (
                    <button
                      type="button"
                      key={p.code}
                      aria-pressed={phase === p.slug}
                      onClick={() => {
                        setPhase(p.slug);
                        submit.reset();
                      }}
                    >
                      {readable(p.slug)}
                    </button>
                  ))}
              </div>
            </>
          )}
          <label>
            {view === "stack" ? "Protocols and modifiers" : "Symptom modifiers"}{" "}
            <select
              multiple
              size={8}
              value={selected}
              onChange={(e) =>
                setSelected([...e.target.selectedOptions].map((o) => o.value))
              }
            >
              {protocols
                .filter(
                  (p) => view === "stack" || p.slug.startsWith("glp1-mod-"),
                )
                .map((p) => (
                  <option key={p.code} value={p.slug}>
                    {readable(p.slug)}
                  </option>
                ))}
            </select>
          </label>
          {view === "stack" && (
            <>
              <label>
                Authority lens{" "}
                <select
                  value={lens}
                  onChange={(e) =>
                    setLens(e.target.value as keyof typeof lenses)
                  }
                >
                  {Object.keys(lenses).map((v) => (
                    <option key={v}>{v}</option>
                  ))}
                </select>
              </label>
              <div className="cols">
                {[
                  ["Reference body weight (kg)", kg, setKg],
                  ["Age in years", age, setAge],
                  ["Prescribed daily vitamin K1 (µg)", vitK, setVitK],
                ].map(([label, v, fn]) => (
                  <label key={String(label)}>
                    {String(label)}
                    <input
                      type="number"
                      min="0"
                      step="any"
                      value={String(v)}
                      onChange={(e) => (fn as typeof setKg)(e.target.value)}
                    />
                  </label>
                ))}
              </div>
              <label>
                <input
                  type="checkbox"
                  checked={peanut}
                  onChange={(e) => setPeanut(e.target.checked)}
                />{" "}
                Strict peanut exclusion
              </label>
              {mode === "commercial" && (
                <label>
                  <input
                    type="checkbox"
                    checked={preview}
                    onChange={(e) => setPreview(e.target.checked)}
                  />{" "}
                  Show R4 order preview for example patient
                </label>
              )}
            </>
          )}
          <button
            className="primary"
            disabled={
              submit.isPending || (!selected.length && view === "stack")
            }
          >
            {view === "score" ? "Score product" : "Resolve stack"}
          </button>
          <ErrorText error={submit.error} />
        </form>
      )}
      {result && (
        <section className="panel stack">
          <h2>{view === "score" ? "Compatibility score" : "Resolved stack"}</h2>
          {result.clinical_governance.requires_rd_supervision && (
            <p role="status" className="alert">
              Registered dietitian review required
            </p>
          )}
          {view === "score" && (
            <>
              <strong>
                {result.GLP1CompatibilityScore ?? "Unknown"} / 100
              </strong>
              {Object.entries(result.subscores || {}).map(([k, v]) => (
                <div key={k}>
                  {k} · {v ?? "Unknown"}{" "}
                  {v != null && <meter min={0} max={100} value={v} />}
                </div>
              ))}
            </>
          )}
          {result.bounds && (
            <table>
              <thead>
                <tr>
                  <th>Nutrient</th>
                  <th>Basis</th>
                  <th>Minimum</th>
                  <th>Maximum</th>
                </tr>
              </thead>
              <tbody>
                {result.bounds.map((b, i) => (
                  <tr key={i}>
                    <th>{readable(b.key)}</th>
                    <td>
                      {b.period} {b.scope}
                    </td>
                    <td>{b.min ?? "—"}</td>
                    <td>
                      {b.exclusive ? "< " : ""}
                      {b.max ?? "—"} {b.unit}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          {result.conflicts?.map((c, i) => (
            <p key={i}>
              {readable(c.kind)} · {c.code || c.nutrient_key || c.blocked}{" "}
              {c.winner && " → " + c.winner}
            </p>
          ))}
          {result.culinary_mitigations?.map((m) => (
            <p key={m}>{m}</p>
          ))}
          {result.blocking_reasons?.map((r, i) => (
            <p key={i}>
              {r.rule} · {r.detail}
            </p>
          ))}
          {mode === "commercial" && result.coding_tags?.length ? (
            <p>{result.coding_tags.map((t) => t.code).join(" · ")}</p>
          ) : null}
          {!!result.nutrition_order_r4 && (
            <pre>{JSON.stringify(result.nutrition_order_r4, null, 2)}</pre>
          )}
          <p>{result.clinical_governance.clinical_disclaimer}</p>
          <details>
            <summary>Evidence and calculations</summary>
            <ul>
              {[
                ...result.clinical_governance.evidence_citations,
                ...result.clinical_governance.calculation_trace,
              ].map((s, i) => (
                <li key={i}>{s}</li>
              ))}
            </ul>
          </details>
        </section>
      )}
    </div>
  );
}
export const hasDietProtocol = (slug: string) =>
  protocols.some((p) => p.slug === slug);
