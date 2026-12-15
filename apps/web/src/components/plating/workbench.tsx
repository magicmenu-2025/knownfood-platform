"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useSession } from "@/components/shell";
import { request } from "@/lib/api-client";
import { API_ORIGIN } from "@/lib/site";
import { edition } from "./edition";
import { Filter, Prose } from "./library";
import { MythCalloutBadge, SourcePedigreePill } from "./pedigree";

type Json = Record<string, unknown>;
const modes = ["home", "commercial", "clinical_iddsi"];
const templates = ["asymmetric", "diagonal", "radial", "plinth", "clinical"];
const anchors = [
  "Seared chicken",
  "Braised short rib",
  "Tagliatelle and maitake",
  "Crispy-skin salmon",
  "Smooth turkey puree",
];
const anchor = (i: number, mode: string) => ({
  component_id: "anchor",
  slot: 1,
  name: anchors[i],
  upstream_uo_nodes: [
    ["UO-05", "UO-09"],
    ["UO-10"],
    ["UO-12"],
    ["UO-05"],
    ["UO-23"],
  ][i],
  mass_g: 150,
  sensory_vector: {
    acidity_ph: 5.6,
    lipid_load_pct: [8, 23, 6, 14, 8][i],
    protein_density_g_per_100g: 20,
    umami_index: 0.7,
    aromatic_weight: 0.65,
  },
  physical_profile: {
    cie_lab: [
      [34, 13, 15],
      [28, 12, 14],
      [75, 3, 25],
      [48, 22, 18],
      [74, 2.5, 14],
    ][i],
    morphology: "anchor",
    aw: i === 3 ? 0.48 : 0.91,
    temp_c: 70,
    marine_pufa: i === 3,
    texture_tier: mode === "clinical_iddsi" ? "T3" : i === 3 ? "T1" : "T5",
  },
  compounds: ["herbal"],
});
function pairingBody(i: number, mode: string, grammar: string) {
  return {
    mode,
    cuisine_grammar: grammar,
    service_tier:
      mode === "home"
        ? "home"
        : mode === "clinical_iddsi"
          ? "clinical_iddsi"
          : "bistro",
    primary_anchor: anchor(i, mode),
    dietary_constraints: mode === "clinical_iddsi" ? { iddsi_level: 4 } : {},
    include_extensions: { beverage_pairing: true, include_zero_proof: true },
  };
}
function planFields(mode: string, i: number) {
  return {
    vessel_inventory: edition.vessels.map((v) => ({
      sku: v.sku,
      cie_lab: v.cie_lab,
      material: v.sku === "Black slate" ? "slate" : "porcelain",
      finish: "matte",
      diameter_cm: 25.4,
      rim_cm: 2,
      temp_c: 55,
    })),
    table_cie_lab: [90, 0, 0],
    ambient_lighting_profile: { cct_k: 3100, cri: 96, r9: 82, glare: false },
    footprint_cm2: mode === "clinical_iddsi" ? 250 : 200,
    template:
      mode === "clinical_iddsi" ? "clinical" : templates[[0, 2, 2, 3, 4][i]],
    shape: ["fanned", "compact", "compact", "fanned", "dome"][i],
  };
}
const pretty = (v: unknown) => JSON.stringify(v, null, 2);
function command(path: string, body: string) {
  return (
    "curl --request POST '" + API_ORIGIN + "/v1/" +
    path +
    "' -H 'Content-Type: application/json' -H \"X-API-Key: $KNOWINGFOOD_API_KEY\" --data-binary " +
    "'" +
    body.replaceAll("'", "'\\''") +
    "'"
  );
}

export function LiveRequest({
  path,
  body,
  cost = 1,
  onResult,
  onInvalidate,
}: {
  path: string;
  body: Json;
  cost?: number;
  onResult?: (r: Json, submitted: Json) => void;
  onInvalidate?: () => void;
}) {
  const session = useSession(),
    [input, setInput] = useState(pretty(body)),
    [busy, setBusy] = useState(false),
    [result, setResult] = useState<Json | null>(null),
    [error, setError] = useState(""),
    [copied, setCopied] = useState(false);
  async function run() {
    onInvalidate?.();
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const value = JSON.parse(input);
      const r = await request<Json>({ ...session, demo: false }, path, value);
      setResult(r);
      onResult?.(r, value);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed");
    } finally {
      setBusy(false);
    }
  }
  async function attachFrame(field: string, file?: File) {
    if (!file) return;
    if (file.size > (field === "mask_base64" ? 375000 : 1000000)) {
      setError("Frame exceeds station size limit");
      return;
    }
    const reader = new FileReader();
    reader.onerror = () => setError("Could not read the selected frame");
    reader.onload = () => {
      const encoded = String(reader.result).split(",")[1];
      try {
        const value = JSON.parse(input);
        value.camera_calibration = {
          clean_rim_lab: null,
          height_to_width_ratio: null,
          calibrated_srgb: false,
          contour_aligned: null,
          free_liquid_halo: null,
          grease_pool: null,
          ...value.camera_calibration,
          [field]: encoded,
        };
        setInput(pretty(value));
        setResult(null);
        setCopied(false);
        setError("");
        onInvalidate?.();
      } catch {
        setError("Correct the request JSON before attaching a frame");
      }
    };
    reader.readAsDataURL(file);
  }
  const proof = (result?.provenance as { ref_ids?: string[] } | undefined)
    ?.ref_ids;
  const curve = result?.curve as
    { seconds: number; temp_c: number }[] | undefined;
  const compare = result?.comparison as
    | Record<
        string,
        { curve: NonNullable<typeof curve>; time_to_57_2c_sec: number | null }
      >
    | undefined;
  const laws = result?.six_law_balance_vector as
    Record<string, boolean> | undefined;
  const violations = result?.anti_pairing_violations as
    | {
        id: string;
        component_ids: string[];
        mechanism: string;
        recovery: string;
        ref_ids: string[];
      }[]
    | undefined;
  const beverage = (
    result?.extensions as
      | {
          beverage_pairing?: {
            styles: { style: string; matched: boolean; failed: string[] }[];
            plate_sensory_vector: Json;
          };
        }
      | undefined
  )?.beverage_pairing;
  const coords = result?.spatial_coordinate_map as number[][] | undefined;
  const rows = result?.rows as
    | {
        food: string;
        vessel: string;
        food_to_plate_de00: number;
        food_to_plate_delta_lrv: number;
        clinical_contrast: boolean;
      }[]
    | undefined;
  return (
    <div className="plate-run">
      {path === "plating/audit" && (
        <details>
          <summary>Attach a station photo and mask</summary>
          <p>
            Use co-registered frames up to 512 pixels per side. In the request
            JSON, record the clean rim CIELAB, measured height-to-width ratio,
            observed liquid and gloss, and calibration status before running the
            audit.
          </p>
          <label>
            Overhead photograph
            <input
              type="file"
              accept="image/png,image/jpeg"
              onChange={(e) => attachFrame("image_base64", e.target.files?.[0])}
            />
          </label>
          <label>
            Grayscale label mask
            <input
              type="file"
              accept="image/png"
              onChange={(e) => attachFrame("mask_base64", e.target.files?.[0])}
            />
          </label>
        </details>
      )}
      <details>
        <summary>Edit request JSON</summary>
        <textarea
          disabled={busy}
          rows={12}
          value={input}
          onChange={(e) => {
            onInvalidate?.();
            setInput(e.target.value);
            setResult(null);
            setCopied(false);
          }}
          aria-label={path + " request"}
        />
      </details>
      <div className="plate-actions">
        <button disabled={busy} onClick={run}>
          {busy ? "Calculating…" : "Run " + path.split("/").at(-1)} · {cost}{" "}
          {cost === 1 ? "credit" : "credits"}
        </button>
        <button
          onClick={async () => {
            try {
              await navigator.clipboard.writeText(command(path, input));
              setCopied(true);
            } catch {
              setError("Clipboard unavailable");
            }
          }}
        >
          {copied ? "Copied" : "Copy curl"}
        </button>
      </div>
      {error && (
        <p role="alert">
          {error}
          {error.includes("API-Key") &&
            " · Connect a Knowing Food key in the site header."}
        </p>
      )}
      {result && (
        <div aria-live="polite">
          {proof && <SourcePedigreePill refIds={proof} />}
          {typeof result.score === "number" && (
            <strong className="plate-score">{result.score}/100</strong>
          )}{" "}
          {typeof result.status === "string" && <b>{result.status}</b>}
          {typeof result.plate_pairing_score === "number" && (
            <p className="plate-score">{result.plate_pairing_score}/50</p>
          )}
          {typeof result.time_to_57_2c_sec === "number" && (
            <p className="plate-score">{result.time_to_57_2c_sec} s</p>
          )}
          {laws && (
            <div>
              <h4>Six pairing laws</h4>
              <dl>
                {Object.entries(laws).map(([id, passed]) => (
                  <div key={id}>
                    <dt>
                      <Link href={"/pairing#" + id.toLowerCase()}>{id}</Link>
                    </dt>
                    <dd>{passed ? "Pass" : "Review"}</dd>
                  </div>
                ))}
              </dl>
            </div>
          )}
          {violations?.map((v) => (
            <article key={v.id}>
              <strong>
                {v.id} · {v.component_ids.join(", ")}
              </strong>
              <p>{v.mechanism}</p>
              <p>{v.recovery}</p>
              <SourcePedigreePill refIds={v.ref_ids} />
            </article>
          ))}
          {beverage && (
            <div>
              <h4>Beverage matches</h4>
              <ul>
                {beverage.styles.map((b) => (
                  <li key={b.style}>
                    {b.style} · {b.matched ? "Match" : b.failed.join(", ")}
                  </li>
                ))}
              </ul>
              <details>
                <summary>Composite sensory vector</summary>
                <pre>{pretty(beverage.plate_sensory_vector)}</pre>
              </details>
            </div>
          )}
          {compare && (
            <p>
              Cold vessel (21°C, brown) ·{" "}
              {compare["21"].time_to_57_2c_sec ?? "beyond 1,200"} s. Warm vessel
              (55°C, green) ·{" "}
              {compare["55"].time_to_57_2c_sec ?? "beyond 1,200"} s. Horizontal
              line · 57.2°C.
            </p>
          )}
          {curve && (
            <svg
              className="plate-chart"
              viewBox="0 0 600 150"
              role="img"
              aria-label="Food temperature from zero to twenty minutes"
            >
              <line x1="0" x2="600" y1="64.2" y2="64.2" stroke="tomato" />
              <polyline
                points={curve
                  .map((p) => p.seconds / 2 + "," + (150 - 1.5 * p.temp_c))
                  .join(" ")}
                fill="none"
                stroke="currentColor"
                strokeWidth="3"
              />
              {compare &&
                Object.entries(compare).map(([t, c]) => (
                  <polyline
                    key={t}
                    points={c.curve
                      .map((p) => p.seconds / 2 + "," + (150 - 1.5 * p.temp_c))
                      .join(" ")}
                    fill="none"
                    stroke={t === "21" ? "#905837" : "#327351"}
                    strokeWidth="3"
                  />
                ))}
            </svg>
          )}
          {coords && (
            <svg
              className="plate-chart"
              viewBox="-105 -105 210 210"
              role="img"
              aria-label="Plate well and slot positions"
            >
              <circle r="98" fill="none" stroke="currentColor" />
              <circle
                r="86"
                fill="none"
                stroke="currentColor"
                strokeDasharray="2 4"
              />
              {coords.map(([r, theta], i) => (
                <g
                  key={i}
                  transform={
                    "rotate(" +
                    -theta +
                    ") translate(" +
                    86 * r +
                    " 0) rotate(" +
                    theta +
                    ")"
                  }
                >
                  <circle r="9" fill={["#765341", "#c9a063", "#67875c"][i]} />
                  <text textAnchor="middle" y="3" fill="white" fontSize="9">
                    {i + 1}
                  </text>
                </g>
              ))}
            </svg>
          )}
          {rows && (
            <div className="plate-scroll">
              <p>
                Memory care requires ΔLRV ≥30 at both the food–plate and
                plate–table boundaries. Red cells fall below the threshold.
              </p>
              <table>
                <thead>
                  <tr>
                    <th>Food</th>
                    {edition.vessels.map((v) => (
                      <th key={v.sku}>{v.sku}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {edition.pigments.map((p) => (
                    <tr key={p.name}>
                      <th>{p.name}</th>
                      {rows
                        .filter((r) => r.food === p.name)
                        .map((r) => (
                          <td
                            key={r.vessel}
                            style={{
                              background: r.clinical_contrast
                                ? "#daead960"
                                : "#eeaaaa60",
                            }}
                          >
                            ΔE {r.food_to_plate_de00.toFixed(1)}
                            <br />
                            ΔLRV {r.food_to_plate_delta_lrv.toFixed(1)}
                          </td>
                        ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {Array.isArray(result.terminal_plating_dag) && (
            <ol>
              {(
                result.terminal_plating_dag as {
                  op_id: string;
                  spec_id: string;
                  action: string;
                }[]
              ).map((n) => (
                <li key={n.op_id}>
                  <Link href={"/specs/stack2/" + n.spec_id.toLowerCase()}>
                    {n.op_id}
                  </Link>{" "}
                  · {n.action}
                </li>
              ))}
            </ol>
          )}
          <details open={!curve && !coords && !rows}>
            <summary>API response</summary>
            <pre>{pretty(result)}</pre>
          </details>
        </div>
      )}
    </div>
  );
}

export type TerminalStep = {
  op_id: string;
  action: string;
  spec_id: string;
  depends_on: string[];
};
export function Composer({
  initial = 0,
  withPlan = false,
  recipeTitle,
  upstreamOperations,
  onSteps,
}: {
  initial?: number;
  withPlan?: boolean;
  recipeTitle?: string;
  upstreamOperations?: string[];
  onSteps?: (steps: TerminalStep[]) => void;
}) {
  const [i, index] = useState(initial),
    [mode, setMode] = useState(
      initial === 4 ? "clinical_iddsi" : initial === 3 ? "commercial" : "home",
    ),
    [grammar, setGrammar] = useState("western"),
    [plate, setPlate] = useState<Json | null>(null),
    [spec, setSpec] = useState<string | null>(null);
  const [exclude, setExclude] = useState(""),
    [sodium, setSodium] = useState(""),
    [spice, setSpice] = useState(0),
    [acid, setAcid] = useState(5.6),
    [fat, setFat] = useState(12),
    [sweet, setSweet] = useState(0),
    [umami, setUmami] = useState(0.7);
  const body = pairingBody(i, mode, grammar);
  const payload = {
    ...body,
    primary_anchor: {
      ...body.primary_anchor,
      ...(recipeTitle ? { name: recipeTitle,upstream_uo_nodes:upstreamOperations??[] } : {}),
      sensory_vector: {
        ...body.primary_anchor.sensory_vector,
        acidity_ph: acid,
        lipid_load_pct: fat,
        sweetness_brix: sweet,
        umami_index: umami,
        chemesthesis_shu: spice,
      },
    },
    dietary_constraints: {
      ...body.dietary_constraints,
      allergens_excluded: exclude
        .split(",")
        .map((v) => v.trim())
        .filter(Boolean),
      ...(sodium ? { max_sodium_mg_per_svg: Number(sodium) } : {}),
    },
  };
  const fingerprint = pretty(payload);
  const [editionKey, setEditionKey] = useState("");
  const [submitted, setSubmitted] = useState<Json | null>(null);
  const valid = editionKey === fingerprint ? plate : null;
  const slots = valid?.recommended_plate_slots as Json[] | undefined;
  const combined = {
    mode: submitted?.mode,
    cuisine_grammar: submitted?.cuisine_grammar,
    service_tier: submitted?.service_tier,
    dietary_constraints: submitted?.dietary_constraints,
    components: [submitted?.primary_anchor, ...(slots ?? [])],
  };
  return (
    <section id="composer">
      <h2>
        {withPlan ? "Compose sides & plating spec" : "Five-role plate composer"}
      </h2>
      {recipeTitle&&<p>Cooking operations come from this revision. Edit the sample anchor measurements for the dish before requesting a specification.</p>}
      <div className="plate-filters">
        <Filter
          label="Anchor"
          values={anchors}
          value={anchors[i]}
          onChange={(v) => {
            index(anchors.indexOf(v));
            if (v === anchors[4]) setMode("clinical_iddsi");
          }}
        />
        <Filter
          label="Service mode"
          value={mode}
          values={modes}
          onChange={setMode}
        />
        <Filter
          label="Cuisine grammar"
          value={grammar}
          values={["western", "east_asian", "indian"]}
          onChange={setGrammar}
        />
      </div>
      <details>
        <summary>Dietary constraints and beverage profile</summary>
        <div className="plate-filters">
          <label>
            Excluded allergens
            <input
              value={exclude}
              onChange={(e) => setExclude(e.target.value)}
            />
          </label>
          <label>
            Sodium limit (mg)
            <input
              type="number"
              value={sodium}
              onChange={(e) => setSodium(e.target.value)}
            />
          </label>
          {(
            [
              ["Dish pH", acid, setAcid],
              ["Lipid %", fat, setFat],
              ["Sweetness °Bx", sweet, setSweet],
              ["Umami index", umami, setUmami],
              ["Heat (SHU)", spice, setSpice],
            ] as const
          ).map(([name, value, set]) => (
            <label key={name}>
              {name}
              <input
                type="number"
                step="any"
                value={value}
                onChange={(e) => set(Number(e.target.value))}
              />
            </label>
          ))}
        </div>
      </details>
      <LiveRequest
        key={fingerprint}
        path="pairings/compose"
        cost={3}
        body={payload}
        onInvalidate={() => {
          setPlate(null);
          setSpec(null);
          onSteps?.([]);
        }}
        onResult={(r, s) => {
          setSubmitted(s);
          setPlate(r);
          setEditionKey(fingerprint);
          setSpec(null);
        }}
      />
      {slots && slots.length > 0 && (
        <>
          <h3>Candidate plate audit</h3>
          <LiveRequest
            key={"audit" + pretty(combined)}
            path="pairings/audit"
            body={combined}
            cost={2}
          />
          <h3>Terminal plating specification</h3>
          <LiveRequest
            key={"spec" + pretty(combined)}
            path="plating/specify"
            body={{
              ...combined,
              ...planFields(String(submitted?.mode ?? mode), i),
            }}
            cost={3}
            onInvalidate={() => {
              setSpec(null);
              onSteps?.([]);
            }}
            onResult={(r) => {
              setSpec(String(r.spec_request_id));
              onSteps?.((r.terminal_plating_dag ?? []) as TerminalStep[]);
            }}
          />
          {spec && (
            <>
              <h3>Pass observations</h3>
              <LiveRequest
                key={spec}
                path="plating/audit"
                body={{
                  spec_request_id: spec,
                  ir_pass_temp_c: null,
                  bedside: {},
                }}
                cost={5}
              />
            </>
          )}
        </>
      )}
      <SourcePedigreePill
        refIds={["REF-P28", "REF-P29", "REF-P32", "REF-P33", "REF-P34"]}
      />
      <MythCalloutBadge mythId="MYTH-P08" />{" "}
      <MythCalloutBadge mythId="MYTH-P09" />
    </section>
  );
}

export function Cases() {
  const [i, index] = useState(0),
    [after, setAfter] = useState(false);
  useEffect(() => {
    function selectHash() {
      const n = /^#case-([1-5])$/.exec(location.hash);
      if (n) index(Number(n[1]) - 1);
    }
    selectHash();
    window.addEventListener("hashchange", selectHash);
    return () => window.removeEventListener("hashchange", selectHash);
  }, []);
  const c = edition.cases[i],
    vector = after ? c.engineered_vector : c.baseline_vector,
    blocked = !after && c.baseline_blocked;
  const titles = [
    "Seared chicken dinner",
    "Braised short rib",
    "Tagliatelle and maitake",
    "Crispy-skin salmon",
    "Memory care · Level 4 puree",
  ];
  return (
    <section id="cases">
      <h2>Before and after the pass</h2>
      <Filter
        label="Case study"
        values={titles}
        value={titles[i]}
        onChange={(v) => index(titles.indexOf(v))}
      />
      <div className="plate-actions">
        {["Before", "After"].map((s, n) => (
          <button
            key={s}
            aria-pressed={Boolean(n) === after}
            onClick={() => setAfter(Boolean(n))}
          >
            {s}
          </button>
        ))}
      </div>
      <article id={c.id}>
        <p className="eyebrow">Monograph case study · recorded rubric</p>
        <strong className="plate-score">
          {after ? c.engineered_score : c.baseline_score}/100
        </strong>{" "}
        {blocked && <b>Clinical hard block · raw rubric 27</b>}
        <div className="plate-rubric">
          {Object.entries(vector).map(([k, v], j) => (
            <label key={k}>
              {k} · {v}
              <meter
                min="0"
                max={[12, 10, 10, 10, 8, 12, 10, 8, 10, 10][j]}
                value={v}
              />
            </label>
          ))}
        </div>
        <Prose text={after ? c.engineered : c.baseline} />
        {after && c.contrast_caveat && (
          <p>
            <strong>Measured contrast</strong> · {c.contrast_caveat}
          </p>
        )}
        {!after && <Prose text={c.failures} />}
        <nav>
          {c.operations.map((op) => (
            <Link key={op} href={"/specs/stack2/kps-33" + op.slice(-2)}>
              {op}
            </Link>
          ))}
        </nav>
        <SourcePedigreePill refIds={c.ref_ids} />
      </article>
      <Composer key={i} initial={i} withPlan />
    </section>
  );
}

export function Labs() {
  const [kind, setKind] = useState("color"),
    [pigment, setPigment] = useState(8),
    [vessel, setVessel] = useState(0),
    [material, setMaterial] = useState("porcelain"),
    [shape, setShape] = useState("compact"),
    [temp, setTemp] = useState(21),
    [stress, setStress] = useState(25),
    [finish, setFinish] = useState("swoosh"),
    [mode, setMode] = useState("home"),
    [dia, setDia] = useState(25.4),
    [rim, setRim] = useState(2),
    [template, setTemplate] = useState("asymmetric");
  const options = [
    "color",
    "matrix",
    "thermal",
    "rheology",
    "geometry",
    "lighting",
  ];
  useEffect(() => {
    function chooseLab() {
      const match =
        /^#lab-(color|matrix|thermal|rheology|geometry|lighting)$/.exec(
          location.hash,
        );
      if (match) setKind(match[1]);
    }
    chooseLab();
    window.addEventListener("hashchange", chooseLab);
    return () => window.removeEventListener("hashchange", chooseLab);
  }, []);
  const inputs: Record<string, Json> = {
    color: {
      kind,
      food: edition.pigments[pigment].cie_lab,
      palette: {
        colors: [edition.pigments[pigment].cie_lab, [80, 2, 12], [40, -25, 22]],
        area_pct: [70, 20, 10],
        gloss_varies: false,
      },
      vessel: edition.vessels[vessel].cie_lab,
      table: [90, 0, 0],
    },
    matrix: { kind, table: [90, 0, 0] },
    thermal: { kind, material, shape, vessel_temp_c: temp, compare: true },
    rheology: {
      kind,
      mode,
      iddsi_level: mode === "clinical_iddsi" ? 4 : null,
      yield_stress_pa: stress,
      viscosity_50: 4,
      flow_index_n: 0.4,
      finish,
    },
    geometry: {
      kind,
      diameter_cm: dia,
      rim_cm: rim,
      footprint_cm2: 200,
      template,
    },
    lighting: {
      kind,
      cri: 95,
      r9: 80,
      cct_k: 3100,
      glare: false,
      fine_dining: true,
    },
  };
  const bands = [
    { label: "Nappé", lo: 0.1, hi: 5 },
    { label: "Swoosh", lo: 18, hi: 35 },
    { label: "Dots", lo: 20, hi: 55 },
    { label: "Level 4", lo: 80, hi: 150 },
  ];
  const axis = (pa: number) => 100 + 110 * (Math.log10(Math.max(0.1, pa)) + 1);
  const myths: Record<string, number[]> = {
    color: [2, 4, 10],
    matrix: [2, 4],
    thermal: [11, 12],
    rheology: [13],
    geometry: [1, 5, 6, 7],
    lighting: [14],
  };
  return (
    <section id="labs">
      <h2>Measurement labs</h2>
      <div className="plate-actions">
        {options.map((k) => (
          <button id={"lab-" + k} key={k} onClick={() => setKind(k)} aria-pressed={kind === k}>
            {k === "matrix" ? "Contrast matrix" : k}
          </button>
        ))}
      </div>
      <div className="plate-filters">
        {kind === "color" && (
          <>
            <Filter
              label="Pigment"
              value={edition.pigments[pigment].name}
              values={edition.pigments.map((p) => p.name)}
              onChange={(v) =>
                setPigment(edition.pigments.findIndex((p) => p.name === v))
              }
            />
            <Filter
              label="Vessel"
              value={edition.vessels[vessel].sku}
              values={edition.vessels.map((p) => p.sku)}
              onChange={(v) =>
                setVessel(edition.vessels.findIndex((p) => p.sku === v))
              }
            />
          </>
        )}
        {kind === "thermal" && (
          <>
            <Filter
              label="Material"
              value={material}
              values={[
                "porcelain",
                "stoneware",
                "slate",
                "melamine",
                "oak",
                "cast_iron",
              ]}
              onChange={setMaterial}
            />
            <Filter
              label="Geometry"
              value={shape}
              values={["compact", "fanned", "swoosh", "dome"]}
              onChange={setShape}
            />
            <Filter
              label="Vessel start °C"
              value={String(temp)}
              values={["21", "55"]}
              onChange={(v) => setTemp(Number(v))}
            />
          </>
        )}
        {kind === "rheology" && (
          <>
            <Filter
              label="Mode"
              values={modes}
              value={mode}
              onChange={setMode}
            />
            <Filter
              label="Deposition"
              values={[
                "pool",
                "dots",
                "swoosh",
                "oil",
                "dam",
                "plinth",
                "foam",
                "rigid_gel",
              ]}
              value={finish}
              onChange={setFinish}
            />
            <label>
              Yield stress · {stress} Pa
              <input
                type="range"
                min="0"
                max="150"
                value={stress}
                onChange={(e) => setStress(Number(e.target.value))}
              />
            </label>
          </>
        )}
        {kind === "geometry" && (
          <>
            <Filter
              label="Layout template"
              value={template}
              values={templates}
              onChange={setTemplate}
            />
            <label>
              Diameter · {dia} cm
              <input
                type="range"
                min="18"
                max="36"
                step=".1"
                value={dia}
                onChange={(e) => setDia(Number(e.target.value))}
              />
            </label>
            <label>
              Rim · {rim} cm
              <input
                type="range"
                min=".5"
                max="5"
                step=".1"
                value={rim}
                onChange={(e) => setRim(Number(e.target.value))}
              />
            </label>
          </>
        )}
      </div>
      {kind === "rheology" && (
        <figure>
          <figcaption>Yield-stress envelopes · log scale, Pa</figcaption>
          <svg
            viewBox="0 0 505 122"
            role="img"
            aria-label="Reference yield-stress ranges"
            className="plate-chart"
          >
            {bands.map((b, i) => (
              <g key={b.label}>
                <text x="0" y={18 + 27 * i} fontSize="13">
                  {b.label}
                </text>
                <line
                  x1={axis(b.lo)}
                  x2={axis(b.hi)}
                  y1={13 + 27 * i}
                  y2={13 + 27 * i}
                  stroke="#507754"
                  strokeWidth="6"
                />
                <text x={axis(b.hi) + 3} y={18 + 27 * i} fontSize="12">
                  {b.hi} Pa
                </text>
              </g>
            ))}
            <line
              x1={axis(stress)}
              x2={axis(stress)}
              y1="0"
              y2="113"
              stroke="#ad4d31"
            />
          </svg>
          <SourcePedigreePill refIds={["REF-P18", "REF-P20"]} />
        </figure>
      )}
      <LiveRequest
        key={pretty(inputs[kind])}
        path="plating/simulate"
        body={inputs[kind]}
      />
      {myths[kind].map((n) => (
        <MythCalloutBadge
          key={n}
          mythId={"MYTH-P" + String(n).padStart(2, "0")}
        />
      ))}
    </section>
  );
}
