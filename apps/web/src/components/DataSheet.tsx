"use client";
import { useState } from "react";
import { CircleAlert, ShieldCheck, TriangleAlert, Info } from "lucide-react";
import {
  big9,
  clinical,
  label,
  money,
  recallLabel,
  recallSource,
  type Form,
  type Sheet,
  type Evidence,
} from "@/lib/api";

const fdcOrigin = "https://fdc.nal.usda.gov";
const fdcRecordUrl = (id: number) => `${fdcOrigin}/portal-data/external/${id}`;

const states = {
  CONTAINS: ["Contains", "contains"],
  MAY_CONTAIN_SHARED_EQUIPMENT: ["May contain · shared equipment", "may"],
  MAY_CONTAIN_SHARED_FACILITY: ["May contain · shared facility", "may"],
  NOT_INTENTIONALLY_INCLUDED: ["Not intentionally included", "nii"],
  VERIFIED_FREE_FROM: ["Verified free-from", "free"],
  UNKNOWN: ["Unknown", "unknown"],
} as const;
function Matrix({ form }: { form?: Form }) {
  return (
    <section className="panel">
      <div className="panelhead">
        <ShieldCheck />
        <h2>Allergen declarations</h2>
      </div>
      <p>Ingredient and cross-contact evidence for this formulation.</p>
      {[
        ["US Big 9", big9],
        ["Extended clinical allergens", clinical],
      ].map(([name, codes]) => (
        <div key={String(name)}>
          <h4>{name}</h4>
          <div className="matrix">
            {(codes as readonly string[]).map((code) => {
              const a = form?.allergen_assessments?.find(
                (x) => x.allergen_code === code,
              );
              const qualified =
                a?.verification_tier === "rd_reviewed" ||
                a?.verification_tier === "brand_attested";
              const visibleState =
                a?.state === "VERIFIED_FREE_FROM" && !qualified
                  ? "UNKNOWN"
                  : a?.state || "UNKNOWN";
              const [text, style] = states[visibleState];
              const info =
                style === "nii"
                  ? "Not listed as an ingredient; cross-contact not independently verified"
                  : style === "unknown"
                    ? "Insufficient data — do not assume allergen-free"
                    : a?.source_code_raw || text;
              return (
                <div key={code}>
                  <strong>{label(code)}</strong>
                  <span
                    title={info}
                    tabIndex={0}
                    aria-label={text + ". " + info}
                    className={"badge " + style}
                  >
                    {style === "free" ? (
                      <ShieldCheck size={13} />
                    ) : style === "unknown" || style === "contains" ? (
                      <TriangleAlert size={13} />
                    ) : (
                      <Info size={13} />
                    )}{" "}
                    {text}
                  </span>
                  {a && visibleState === "VERIFIED_FREE_FROM" && (
                    <small>{label(a.verification_tier)}</small>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      ))}
      <small>
        Unknown means insufficient data. Do not assume allergen-free.
      </small>
    </section>
  );
}
function Nutrition({ form }: { form: Form }) {
  const [basis, setBasis] = useState<"per_serving" | "per_100g">("per_serving");
  const n = form.nutrition_jsonb[basis] || {};
  const flags = [
    ...new Set([
      ...(form.nutrition_jsonb.anomaly_flags || []),
      ...(form.anomaly_flags || []),
    ]),
  ];
  const clinicalKeys = [
    "sodium_mg",
    "potassium_mg",
    "phosphorus_mg",
    "protein_g",
    "carbs_g",
    "fiber_g",
  ] as const;
  const value = (key: keyof typeof n) =>
    n[key] == null
      ? "Unreported"
      : String(Number(n[key]!.toFixed(3))) +
        " " +
        (key === "calories" ? "kcal" : key.split("_").at(-1));
  const source = form.fdc_nutrition_source;
  // Existing API responses may still point to USDA's broken browser deep link.
  const recordUrl = source && source.record_url === `${fdcOrigin}/food-details/${source.fdc_id}/nutrients`
    ? fdcRecordUrl(source.fdc_id)
    : source?.record_url;
  const serving = form.packaging_hierarchy_jsonb.case?.inner_pack?.consumer_unit?.serving;
  function citation(key: string) {
    const match = source?.fields[basis + "." + key];
    if (!source || !match) return null;
    return (
      <details>
        <summary>Source</summary>
        <a href={recordUrl}>USDA FoodData Central · {source.fdc_id} (JSON)</a>
        <p>{basis === "per_serving" ? "USDA serving field" : "USDA standardized field"} · <code>{match.field}</code></p>
        {match.derivation && <p>{match.derivation}</p>}
      </details>
    );
  }
  return (
    <section className="panel">
      <h2>Nutrition Facts</h2>
      {source && <p>
        <a href={recordUrl}>USDA FoodData Central · {source.fdc_id} (JSON)</a>
        {source.modified && <> · Source modified {source.modified}</>}
        {source.published && <> · USDA published {source.published}</>}
        {" · Retrieved "}{source.retrieved_at.slice(0, 10)}
        {basis === "per_serving" && serving && <> · Serving {serving.quantity} {serving.unit}</>}
      </p>}
      <div className="pills">
        {(["per_serving", "per_100g"] as const).map((b) => (
          <button
            type="button"
            key={b}
            aria-pressed={basis === b}
            onClick={() => setBasis(b)}
          >
            {b === "per_serving" ? "Per serving" : "Per 100 g"}
          </button>
        ))}
      </div>
      {flags.map((flag) => (
        <p key={flag} className="notice">
          <CircleAlert size={18} /> {label(flag).toLowerCase()}
        </p>
      ))}
      <div className="fact">
        <b>Calories</b>
        <strong>{value("calories")}</strong>{citation("calories")}
      </div>
      <h4>Clinical nutrients</h4>
      <div className="clinical">
        {clinicalKeys.map((k) => (
          <div key={k}>
            <small>{label(k).split(" ").slice(0, -1).join(" ")}</small>
            <strong>{value(k)}</strong>{citation(k)}
          </div>
        ))}
      </div>
      {(
        [
          "fat_g",
          "saturated_fat_g",
          "trans_fat_g",
          "cholesterol_mg",
          "total_sugars_g",
          "added_sugars_g",
          "calcium_mg",
          "iron_mg",
          "vitamin_d_mcg",
        ] as const
      ).map((k) => (
        <div className="row" key={k}>
          <span>{label(k).split(" ").slice(0, -1).join(" ")}</span>
          <b>{value(k)}</b>{citation(k)}
        </div>
      ))}
    </section>
  );
}
function Ingredients({ form }: { form: Form }) {
  const nodes = new Map(form.ingredient_nodes?.map((n) => [n.id, n]));
  function branch(parent: string | null): React.ReactNode {
    return (form.ingredient_edges || [])
      .filter((e) => e.parent_node_id === parent)
      .sort((a, b) => a.order_index - b.order_index)
      .map((e) => {
        const n = nodes.get(e.child_node_id);
        if (!n) return null;
        const item = (
          <>
            {n.name}{" "}
            {n.linked_fdc_generic_id && (
              <a href={fdcRecordUrl(n.linked_fdc_generic_id)}>
                FDC {n.linked_fdc_generic_id} (JSON) ↗
              </a>
            )}
          </>
        );
        return (
          <li key={n.id}>
            {form.ingredient_edges?.some((c) => c.parent_node_id === n.id) ? (
              <details>
                <summary>{item}</summary>
                <ul>{branch(n.id)}</ul>
              </details>
            ) : (
              item
            )}
          </li>
        );
      });
  }
  return (
    <section className="panel">
      <h2>Ingredient composition</h2>
      <p>
        {form.ingredient_statement_raw || "Ingredient statement unreported."}
      </p>
      <ul className="tree">{branch(null)}</ul>
    </section>
  );
}
function Packaging({ f }: { f: Form }) {
  const p = f.packaging_hierarchy_jsonb,
    s = f.storage_profile_jsonb,
    serving = p.case?.inner_pack?.consumer_unit?.serving;
  const fields: Record<string, unknown> = {
    "Label pack": p.pack_string_raw,
    "Inner packs per case": p.case?.inner_packs_per_case,
    "Units per inner": p.case?.inner_pack?.consumer_units_per_inner,
    Serving: serving && serving.quantity + " " + serving.unit,
    "Servings per inner": p.servings_per_inner_unit,
    "Servings per case": p.servings_per_case,
    "Pricing / sales / each UOM": [p.pricing_uom, p.sales_uom, p.each_uom]
      .map((x) => x ?? "—")
      .join(" / "),
    "Gross weight (lb)": p.gross_weight_lb,
    "Net weight (lb)": p.net_weight_lb,
    "Catch weight":
      p.is_catch_weight == null ? null : p.is_catch_weight ? "Yes" : "No",
    "Storage zone": s.zone,
    "Minimum °F": s.temp_min_f,
    "Maximum °F": s.temp_max_f,
    Handling: s.handling_flags?.join(", ") || null,
    "Storage label": s.raw_label,
  };
  return (
    <section className="panel">
      <h2>Packaging & storage</h2>
      {Object.entries(fields).map(([k, v]) => (
        <div key={k} className="row">
          <span>{k}</span>
          <b>{String(v ?? "Unreported")}</b>
        </div>
      ))}
    </section>
  );
}
export function DataSheet({
  product,
  versions,
  evidence,
}: {
  product: Sheet;
  versions: Form[];
  evidence: Evidence[];
}) {
  const [id, setId] = useState(product.formulation?.id),
    f = versions.find((x) => x.id === id) || product.formulation || undefined;
  const refs = new Set([
    f?.source_evidence_id,
    ...(f?.allergen_assessments || []).map((x) => x.evidence_id),
    ...(product.recalls || []).map((r) => r.evidence_id),
  ]);
  return (
    <>
      <div className="sheetbar">
        <b>Product data sheet</b>
        {f && (
          <label>
            Formulation{" "}
            <select value={id} onChange={(e) => setId(e.target.value)}>
              {versions.map((v) => (
                <option key={v.id} value={v.id}>
                  v{v.version_num} · {v.effective_from.slice(0, 10)}{" "}
                  {v.is_current ? "(current)" : "(historical)"}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
      {product.recalls
        ?.filter((r) =>
          ["ongoing", "active"].includes(r.status?.toLowerCase() || ""),
        )
        .map((r) => (
          <div className="notice" key={r.id}>
            <TriangleAlert />
            <span>
              <b>Active recall · {recallLabel(r)}</b>
              <br />
              {r.reason_for_recall}{" "}
              {(r.recall_number || r.fda_event_id) && (
                <a href={recallSource(r)}>openFDA record ↗</a>
              )}
            </span>
          </div>
        ))}
      {f?.diet_additive_flags_jsonb && (
        <div className="badges">
          {f.diet_additive_flags_jsonb.glp1_compatibility_score != null && (
            <span className="badge">GLP-1 score {f.diet_additive_flags_jsonb.glp1_compatibility_score} / 100</span>
          )}
          {f.diet_additive_flags_jsonb.has_inorganic_phosphate_additive && <span className="badge may">Inorganic phosphate additive</span>}
          {f.diet_additive_flags_jsonb.has_kcl_salt_substitute && <span className="badge may">Potassium chloride salt substitute</span>}
        </div>
      )}
      <Matrix form={f} />
      {f && (
        <>
          <Ingredients form={f} />
          <div className="twocol">
            <Nutrition form={f} />
            <Packaging f={f} />
          </div>
        </>
      )}
      <section className="panel">
        <h2>Estimated price bands</h2>
        <p>
          Public modeled benchmarks for the product. Actual purchase prices may
          vary.
        </p>
        {!product.price_estimates?.length && (
          <p>No comparable benchmark available.</p>
        )}
        {product.price_estimates?.map((b) => (
          <div key={b.channel + b.region_code + b.pricing_uom}>
            <h4>
              {label(b.channel)} · {b.region_code} · {b.as_of_date}
            </h4>
            <div className="clinical">
              {(["low", "mid", "high"] as const).map((k) => (
                <div key={k}>
                  <small>{k}</small>
                  <strong>
                    {money(b[("price_" + k) as "price_low"])}/{b.pricing_uom}
                  </strong>
                </div>
              ))}
            </div>
            <p>
              {b.normalized_unit_price_mid} USD/{b.normalized_uom} ·{" "}
              {b.methodology_version}
            </p>
            <label>
              Model confidence{" "}
              <meter min={0} max={1} value={b.confidence_score} />{" "}
              {Math.round(b.confidence_score * 100)}%
            </label>
          </div>
        ))}
      </section>
      <section className="panel">
        <h2>Sources & licensing</h2>
        {f && <p className="tag">{label(f.license_tier)}</p>}
        {evidence
          .filter((e) => refs.has(e.id))
          .map((e) => (
            <p key={e.id}>
              <a
                href={
                  f?.fdc_nutrition_source?.evidence_id === e.id
                    ? f.fdc_nutrition_source.record_url
                    : /^https?:\/\//i.test(e.source_url) ? e.source_url : undefined
                }
              >
                {label(e.source_system)} ↗
              </a>{" "}
              · {e.retrieved_at.slice(0, 10)}
              <small>{label(e.license_tier)}</small>
            </p>
          ))}
      </section>
    </>
  );
}
