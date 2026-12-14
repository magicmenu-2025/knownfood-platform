"use client";
import { useEffect, useState } from "react";
import { Curve, RecipeDiagram } from "./diagram";
import Link from "next/link";
import { API_ORIGIN } from "@/lib/site";

type Node = {
  node_id: string;
  type: string;
  uo_id?: string;
  params?: { completion_gate?: string };
};
type Graph = {
  dag_id?: string;
  nodes: Node[];
  edges: { from_node_id: string; to_node_id: string }[];
};
type Issue = {
  node_id: string;
  rule_id: string;
  criticality: string;
  physics_math: string;
  auto_repair_action: string;
  spec_ref: string;
};
type Audit = {
  passed: boolean;
  violations: Issue[];
  missing_evidence: string[];
  node_states: Record<string, Record<string, unknown>>;
};
export type Report = Partial<Audit> & {
  dag?: Graph;
  repaired_dag?: Graph;
  dag_v1_1?: Graph;
  repair_audit?: Audit;
  physics_audit?: Audit;
  status?: string;
  verification_trace?: Array<{
    iteration: number;
    passed: boolean;
    violations?: Issue[];
    error?: string;
  }>;
};
type Operation = { id: string; title: string; href: string };
const dishes = [
  ["chicken-pan-sauce", "Chicken with pan sauce"],
  ["braised-chuck", "Braised chuck"],
  ["mushroom-risotto", "Mushroom risotto"],
  ["roasted-brussels-sprouts", "Roasted Brussels sprouts"],
  ["tomato-basil-soup", "Tomato-basil soup"],
];
const pans = [
  "cast_iron_10in",
  "clad_ss_3ply_12in",
  "aluminum_10in",
  "carbon_steel_12in",
  "enameled_ci_6qt",
  "copper_lined_10in",
  "nonstick_ptfe_10in",
  "pyrex_glass_9x13",
];
const labs: Record<
  string,
  { name: string; inputs: Record<string, string | number> }
> = {
  pan_collapse: {
    name: "Pan heat reserve",
    inputs: { preheat_temp_c: 230, surface_water_g: 24 },
  },
  elevation_bp: { name: "Elevation and boiling point", inputs: {} },
  fsis_lethality: {
    name: "Pasteurization dwell",
    inputs: { product: "chicken_5pct_fat", core_temp_f: 150 },
  },
  collagen_arrhenius: { name: "Collagen hydrolysis", inputs: { temp_c: 90.6 } },
  yamaguchi_euc: {
    name: "Umami synergy",
    inputs: { glu_mg_100g: 100, imp_mg_100g: 10, gmp_mg_100g: 0 },
  },
  stokes_emulsion: {
    name: "Emulsion creaming",
    inputs: { droplet_radius_um: 5, viscosity_cp: 10 },
  },
  ethanol_retention: {
    name: "Ethanol retention",
    inputs: { method: "simmer", minutes: 15 },
  },
  salt_converter: {
    name: "Salt by weight",
    inputs: { salt: "diamond_crystal_kosher", teaspoons: 1 },
  },
};
const choices: Record<string, string[]> = {
  product: ["chicken_5pct_fat", "beef_pork"],
  method: ["simmer", "flambe", "stirred_off_heat", "overnight_cold"],
  salt: [
    "diamond_crystal_kosher",
    "morton_kosher",
    "fine_table_salt",
    "maldon_flake",
  ],
};
const label = (s: string) => s.replaceAll("_", " ");
function download(name: string, value: string, type: string) {
  const url = URL.createObjectURL(new Blob([value], { type }));
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 100);
}
async function api(path: string, body?: unknown) {
  const r = await fetch(API_ORIGIN + path, {
    method: body === undefined ? "GET" : "POST",
    headers: body === undefined ? {} : { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(35000),
  });
  const data = await r.json();
  if (!r.ok)
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : `Request failed (HTTP ${r.status}). ${JSON.stringify(data.detail ?? "").slice(0, 300)}`,
    );
  if (r.status === 202 && data.job_id && data.job_token) {
    const url =
      API_ORIGIN + "/v1/physics/jobs/" + encodeURIComponent(data.job_id);
    for (let i = 0; i < 110; i++) {
      await new Promise((resolve) => setTimeout(resolve, 2000));
      const status = await fetch(url, {
        headers: { "X-Job-Token": data.job_token },
        cache: "no-store",
      });
      const result = await status.json();
      if (!status.ok || result.status === "FAILED")
        throw new Error(result.detail ?? "Model job failed");
      if (!["RUNNING", "QUEUED"].includes(result.status)) return result;
    }
    throw new Error("Model job exceeded its execution deadline.");
  }
  return data;
}
function Developer({
  path,
  tool,
  body,
}: {
  path: string;
  tool: string;
  body: unknown;
}) {
  const json = JSON.stringify(body, null, 2);
  const curl = `curl --json '${json.replaceAll("'", "'\\''")}' '${API_ORIGIN}${path}'`;
  const mcp = JSON.stringify(
    {
      jsonrpc: "2.0",
      id: 1,
      method: "tools/call",
      params: { name: tool, arguments: body },
    },
    null,
    2,
  );
  return (
    <details>
      <summary>Developer request</summary>
      {[
        ["curl", curl],
        ["MCP", mcp],
      ].map(([name, cmd]) => (
        <div key={name}>
          <button onClick={() => navigator.clipboard.writeText(cmd)}>
            Copy {name}
          </button>
          <pre>{cmd}</pre>
        </div>
      ))}
    </details>
  );
}
function GraphView({
  graph,
  audit,
  previous,
}: {
  graph: Graph;
  audit?: Partial<Audit>;
  previous?: Graph;
}) {
  const [selected, select] = useState("");
  const active =
    graph.nodes.find((n) => n.node_id === selected) ?? graph.nodes[0];
  if (!active) return null;
  return (
    <div className="graph-view">
      <h3>Recipe graph</h3>
      <RecipeDiagram
        nodes={graph.nodes}
        edges={graph.edges}
        selected={active.node_id}
        onSelect={select}
        flagged={new Set(audit?.violations?.map((v) => v.node_id))}
        changed={
          previous
            ? new Set(
                graph.nodes
                  .filter(
                    (n) =>
                      JSON.stringify(n) !==
                      JSON.stringify(
                        previous.nodes.find((old) => old.node_id === n.node_id),
                      ),
                  )
                  .map((n) => n.node_id),
              )
            : undefined
        }
      />
      <h4>{label(active.node_id)}</h4>
      <p>{active.params?.completion_gate}</p>
      <p>
        Inputs ·{" "}
        {graph.edges
          .filter((e) => e.to_node_id === active.node_id)
          .map((e) => e.from_node_id)
          .join(", ") || "Recipe input"}
      </p>
      {Object.entries(audit?.node_states?.[active.node_id] ?? {})
        .filter(([, v]) => v !== null)
        .map(([k, v]) => (
          <span className="state-value" key={k}>
            {label(k)} · {String(v)}
          </span>
        ))}
    </div>
  );
}
const dietOptions = [
  "Dairy-Free",
  "Alcohol-Free",
  "Plant-Based",
  "Gluten-Free",
];
export function PhysicsWorkbench({
  operations,
  initialDag,
  initialReport,
}: {
  operations: Operation[];
  initialDag?: string;
  initialReport?: Report;
}) {
  const [mode, setMode] = useState("Catalog DAG"),
    [identifier, id] = useState(
      initialDag || "kf:dag:wild-mushroom-risotto@1.0.0",
    ),
    [dish, setDish] = useState(dishes[0][0]),
    [variant, setVariant] = useState("Flawed"),
    [recipe, text] = useState(""),
    [intent, setIntent] = useState("Roasted Brussels sprouts with garlic"),
    [servings, setServings] = useState(4);
  const [elevation, elevate] = useState(0),
    [pan, setPan] = useState("clad_ss_3ply_12in"),
    [diets, setDiets] = useState<string[]>([]),
    [repair, setRepair] = useState(false);
  const [ingredients, setIngredients] = useState(""),
    [prior, setPrior] = useState("auto"),
    [exportLicense, setExportLicense] = useState("CC-BY-SA-4.0");
  const [report, showReport] = useState<Report | undefined>(initialReport),
    [busy, working] = useState(false),
    [error, setError] = useState(""),
    [selectedBody, setBody] = useState<unknown>();
  const [calc, setCalc] = useState("pan_collapse"),
    [values, setValues] = useState(labs.pan_collapse.inputs),
    [labOutput, setLabOutput] = useState<Record<string, unknown>>(),
    [labError, setLabError] = useState("");
  const [symptom, setSymptom] = useState("flat"),
    [weight, setWeight] = useState(1000),
    [salt, setSalt] = useState(0.6),
    [ph, setPh] = useState(6),
    [temp, setTemp] = useState(55),
    [tasteResult, setTaste] = useState<Record<string, unknown>>(),
    [tasteError, setTasteError] = useState("");
  const [filter, setFilter] = useState(""),
    [mechanism, setMechanism] = useState("All mechanisms");
  const env = { elevation_ft: elevation, cookware_id: pan };
  const generate = mode === "Generate";
  const reqPath = generate ? "/v1/dags/synthesize" : "/v1/physics/audit";
  const source =
    mode === "Catalog DAG"
      ? { dag_id: identifier }
      : mode === "Paste recipe"
        ? { recipe_text: recipe }
        : {};
  const request = generate
    ? {
        intent,
        servings,
        available_ingredients: ingredients
          .split(",")
          .map((x) => x.trim())
          .filter(Boolean),
        flavor_prior: prior,
        output_license: exportLicense,
        demo: true,
        kitchen_context: env,
        diet_preferences: diets,
      }
    : { ...source, kitchen_context: env, repair, diet_preferences: diets };
  const labBody = {
    calculator: calc,
    ...(["pan_collapse", "elevation_bp"].includes(calc) ? env : {}),
    ...values,
  };
  const encodedLab = JSON.stringify(labBody);
  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const reply = await fetch(
          API_ORIGIN + "/v1/physics/simulate?curve=true",
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: encodedLab,
            signal: controller.signal,
          },
        );
        if (!reply.ok) throw new Error("Check the calculator inputs.");
        setLabOutput(await reply.json());
        setLabError("");
      } catch (e) {
        if (!controller.signal.aborted) {
          setLabOutput(undefined);
          setLabError(String(e));
        }
      }
    }, 350);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [encodedLab]);
  const tasteBody = {
    symptom,
    dish_weight_g: weight,
    salinity_pct: salt,
    ph,
    serving_temp_c: temp,
  };
  async function run() {
    working(true);
    setError("");
    showReport(undefined);
    try {
      const body =
        mode === "Case studies"
          ? {
              ...request,
              dag: await api(
                `/v1/physics/cases/${dish}?flawed=${variant === "Flawed"}`,
              ),
            }
          : request;
      setBody(body);
      showReport(await api(reqPath, body));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
    } finally {
      working(false);
    }
  }
  const audit = report?.physics_audit ?? report;
  const groups = [
    "Diffusion",
    "Protein chemistry",
    "Geometry",
    "Heat transfer",
    "Moist heat",
    "Extraction",
    "Evaporation",
    "Emulsification",
    "Gelatinization",
    "Seasoning",
    "Shear",
    "Acidification",
  ];
  const grouping = [
    0, 0, 0, 1, 2, 3, 3, 3, 3, 3, 3, 3, 3, 4, 4, 4, 4, 4, 5, 6, 5, 7, 7, 7, 8,
    1, 3, 9, 10, 11,
  ];
  return (
    <>
      <section className="physics-tool">
        <h2>Recipe auditor &amp; generator</h2>
        <div className="tool-tabs" aria-label="Recipe source">
          {["Catalog DAG", "Case studies", "Paste recipe", "Generate"].map(
            (v) => (
              <button
                disabled={busy}
                aria-pressed={mode === v}
                key={v}
                onClick={() => {
                  setMode(v);
                  showReport(undefined);
                  setBody(undefined);
                  setError("");
                }}
              >
                {v}
              </button>
            ),
          )}
        </div>
        <div className="physics-columns">
          <div className="tool-form">
            {mode === "Catalog DAG" && (
              <label>
                Catalog identifier
                <input
                  value={identifier}
                  onChange={(e) => id(e.target.value)}
                />
              </label>
            )}
            {mode === "Case studies" && (
              <>
                <label>
                  Monograph case
                  <select
                    value={dish}
                    onChange={(e) => setDish(e.target.value)}
                  >
                    {dishes.map(([k, v]) => (
                      <option key={k} value={k}>
                        {v}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Version
                  <select
                    value={variant}
                    onChange={(e) => setVariant(e.target.value)}
                  >
                    <option>Flawed</option>
                    <option>Corrected</option>
                  </select>
                </label>
              </>
            )}
            {mode === "Paste recipe" && (
              <label>
                Recipe text
                <textarea
                  rows={6}
                  maxLength={12000}
                  value={recipe}
                  onChange={(e) => text(e.target.value)}
                />
              </label>
            )}
            {generate && (
              <>
                <label>
                  Dish intent
                  <textarea
                    value={intent}
                    onChange={(e) => setIntent(e.target.value)}
                  />
                </label>
                <label>
                  Available ingredients (comma separated)
                  <input
                    value={ingredients}
                    onChange={(e) => setIngredients(e.target.value)}
                  />
                </label>
                <label>
                  Generated revision license
                  <select value={exportLicense} onChange={(e) => setExportLicense(e.target.value)}>
                    <option value="CC-BY-SA-4.0">CC BY-SA 4.0</option>
                    <option value="CC0-1.0">CC0 1.0</option>
                  </select>
                </label>
                <label>
                  Flavor pairing
                  <select
                    value={prior}
                    onChange={(e) => setPrior(e.target.value)}
                  >
                    <option value="auto">Automatic</option>
                    <option value="western_harmonic">Western harmonic</option>
                    <option value="east_south_asian_contrast">
                      East and South Asian contrast
                    </option>
                  </select>
                </label>
                <label>
                  Servings
                  <input
                    type="number"
                    min="1"
                    max="100"
                    value={servings}
                    onChange={(e) => setServings(+e.target.value)}
                  />
                </label>
              </>
            )}
            <label>
              Cookware
              <select value={pan} onChange={(e) => setPan(e.target.value)}>
                {pans.map((p) => (
                  <option key={p} value={p}>
                    {label(p)}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Elevation · {elevation.toLocaleString()} ft
              <input
                type="range"
                min="0"
                max="10000"
                step="10"
                value={elevation}
                onChange={(e) => elevate(+e.target.value)}
              />
            </label>
            <button className="text-button" onClick={() => elevate(5280)}>
              Use Denver · 5,280 ft
            </button>
            <fieldset>
              <legend>Dietary constraints</legend>
              {dietOptions.map((d) => (
                <label key={d}>
                  <input
                    type="checkbox"
                    checked={diets.includes(d)}
                    onChange={() =>
                      setDiets(
                        diets.includes(d)
                          ? diets.filter((x) => x !== d)
                          : [...diets, d],
                      )
                    }
                  />
                  {d}
                </label>
              ))}
            </fieldset>
            {!generate && (
              <label className="inline">
                <input
                  type="checkbox"
                  checked={repair}
                  onChange={(e) => setRepair(e.target.checked)}
                />
                Propose a repair
              </label>
            )}
            <button
              className="btn"
              disabled={busy || (!recipe.trim() && mode === "Paste recipe")}
              onClick={run}
            >
              {busy
                ? "Evaluating…"
                : generate
                  ? "Generate recipe"
                  : "Audit recipe"}
            </button>
            {error && <p role="alert">{error}</p>}
            <Developer
              path={reqPath}
              tool={
                generate
                  ? "knowing_food_synthesize_dag"
                  : "knowing_food_audit_recipe"
              }
              body={selectedBody ?? request}
            />
          </div>
          <div className="audit-panel" aria-live="polite">
            {!report ? (
              <>
                <p className="eyebrow">Audit output</p>
                <h3>Node-by-node physics</h3>
                <p>
                  Run a recipe to see state changes, calculations and
                  specification citations.
                </p>
              </>
            ) : (
              <>
                <p className="eyebrow">
                  {audit?.passed ? "Tier 1P · Plan verified" : "Audit result"}
                </p>
                <h3>
                  {audit?.passed
                    ? "Physics checks passed"
                    : `${audit?.violations?.length ?? 0} physics findings`}
                </h3>
                {audit?.violations?.map((v, i) => (
                  <article key={i}>
                    <Link
                      href={"/specs/stack2/ksp-0007#R-" + v.rule_id.slice(4)}
                    >
                      {v.rule_id}
                    </Link>{" "}
                    · {v.node_id} · {v.criticality}
                    <p>{v.physics_math}</p>
                    <p>{v.auto_repair_action}</p>
                  </article>
                ))}
                {audit?.missing_evidence?.map((s, i) => (
                  <p key={i}>{s}</p>
                ))}
                {report.verification_trace?.map((t) => (
                  <p key={t.iteration}>
                    Draft {t.iteration} ·{" "}
                    {t.passed
                      ? "Passed"
                      : (t.error ??
                        (t.violations?.map((v) => v.rule_id).join(", ") ||
                          "More evidence required"))}
                  </p>
                ))}
                {report.dag && (
                  <>
                    <GraphView graph={report.dag} audit={audit} />
                    <button
                      onClick={() =>
                        download(
                          "recipe.dag.json",
                          JSON.stringify(report.dag_v1_1 ?? report.dag, null, 2),
                          "application/json",
                        )
                      }
                    >
                      Export JSON
                    </button>{" "}
                    <button
                      onClick={() =>
                        download(
                          "chef-prep-card.txt",
                          report
                            .dag!.nodes.map((n) =>
                              [n.node_id, n.uo_id, n.params?.completion_gate]
                                .filter(Boolean)
                                .join(" · "),
                            )
                            .join("\n"),
                          "text/plain",
                        )
                      }
                    >
                      Export chef prep card
                    </button>
                  </>
                )}
                {report.repaired_dag && (
                  <>
                    <h4>Proposed repair</h4>
                    <GraphView
                      graph={report.repaired_dag}
                      audit={report.repair_audit}
                      previous={report.dag}
                    />
                  </>
                )}
              </>
            )}
          </div>
        </div>
      </section>
      <section className="physics-tool">
        <h2>Engineering lab</h2>
        <div className="physics-columns">
          <div className="tool-form">
            <label>
              Calculator
              <select
                value={calc}
                onChange={(e) => {
                  setCalc(e.target.value);
                  setValues(labs[e.target.value].inputs);
                  setLabOutput(undefined);
                }}
              >
                {Object.entries(labs).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v.name}
                  </option>
                ))}
              </select>
            </label>
            {Object.entries(values).map(([k, v]) => (
              <label key={k}>
                {label(k)}
                {choices[k] ? (
                  <select
                    value={v}
                    onChange={(e) =>
                      setValues({ ...values, [k]: e.target.value })
                    }
                  >
                    {choices[k].map((o) => (
                      <option key={o} value={o}>
                        {label(o)}
                      </option>
                    ))}
                  </select>
                ) : (
                  <input
                    type="number"
                    step="any"
                    value={v}
                    onChange={(e) =>
                      setValues({ ...values, [k]: Number(e.target.value) })
                    }
                  />
                )}
              </label>
            ))}
            <button
              className="btn"
              onClick={async () => {
                try {
                  setLabError("");
                  setLabOutput(
                    await api("/v1/physics/simulate?curve=true", labBody),
                  );
                } catch (e) {
                  setLabError(String(e));
                }
              }}
            >
              Calculate
            </button>
            {labError && <p role="alert">{labError}</p>}
            <Developer
              path="/v1/physics/simulate"
              tool="knowing_food_simulate_physics"
              body={labBody}
            />
          </div>
          <div className="audit-panel">
            <h3>{labs[calc].name}</h3>
            {labOutput ? (
              <Results data={labOutput} />
            ) : (
              <p>Choose the operating conditions and calculate the result.</p>
            )}
          </div>
        </div>
      </section>
      <section className="physics-tool">
        <h2>Tasting debugger</h2>
        <div className="physics-columns">
          <div className="tool-form">
            <label>
              Palate symptom
              <select
                value={symptom}
                onChange={(e) => setSymptom(e.target.value)}
              >
                {[
                  "flat",
                  "salty_hollow",
                  "watery",
                  "sharp",
                  "heavy_cloying",
                  "muddy",
                  "one_dimensional",
                  "greasy_broken",
                  "harsh_bitter",
                ].map((s) => (
                  <option key={s} value={s}>
                    {label(s)}
                  </option>
                ))}
              </select>
            </label>
            {(
              [
                ["Dish weight (g)", weight, setWeight],
                ["Salt (% by mass)", salt, setSalt],
                ["pH", ph, setPh],
                ["Serving temperature (°C)", temp, setTemp],
              ] as const
            ).map(([k, v, fn]) => (
              <label key={k}>
                {k}
                <input
                  type="number"
                  step="any"
                  value={v}
                  onChange={(e) => fn(+e.target.value)}
                />
              </label>
            ))}
            <button
              className="btn"
              onClick={async () => {
                try {
                  setTasteError("");
                  setTaste(await api("/v1/physics/diagnose-taste", tasteBody));
                } catch (e) {
                  setTasteError(String(e));
                }
              }}
            >
              Calculate tasting trial
            </button>
            {tasteError && <p role="alert">{tasteError}</p>}
            <Developer
              path="/v1/physics/diagnose-taste"
              tool="knowing_food_diagnose_taste"
              body={tasteBody}
            />
          </div>
          <div className="audit-panel">
            <h3>Test portion</h3>
            {tasteResult && <Results data={tasteResult} />}
          </div>
        </div>
      </section>
      <section className="physics-tool">
        <h2>Unit operations</h2>
        <div className="operation-filters">
          <label>
            Find an operation
            <input value={filter} onChange={(e) => setFilter(e.target.value)} />
          </label>
          <label>
            Physical mechanism
            <select
              value={mechanism}
              onChange={(e) => setMechanism(e.target.value)}
            >
              {["All mechanisms", ...groups].map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </label>
        </div>
        <div className="operations">
          {operations
            .filter(
              (o, i) =>
                (mechanism === "All mechanisms" ||
                  groups[grouping[i]] === mechanism) &&
                (o.title + o.id).toLowerCase().includes(filter.toLowerCase()),
            )
            .map((o) => (
              <Link key={o.id} href={o.href}>
                <small>{o.id}</small>
                <strong>{o.title}</strong>
              </Link>
            ))}
        </div>
      </section>
    </>
  );
}
function Results({ data }: { data: Record<string, unknown> }) {
  const curves = data.curves as
    | {
        title: string;
        points: { x: number; y: number }[];
        xUnit: string;
        yUnit: string;
      }[]
    | undefined;
  return (
    <>
      {curves?.map((curve) => (
        <Curve key={curve.title} {...curve} />
      ))}
      {typeof data.max_surface_water_g === "number" &&
        typeof data.water_load_g === "number" && (
          <figure className="water-budget">
            <figcaption>
              Surface water load · {data.water_load_g} g of{" "}
              {data.max_surface_water_g} g reserve
            </figcaption>
            <meter
              aria-label="Water load relative to heat reserve"
              max={Math.max(1, data.water_load_g, data.max_surface_water_g)}
              high={data.max_surface_water_g}
              value={data.water_load_g}
            />
          </figure>
        )}
      <dl className="lab-results">
        {Object.entries(data)
          .filter(([k, v]) => v !== null && k !== "curves")
          .map(([k, v]) => (
            <div key={k}>
              <dt>{label(k)}</dt>
              <dd>
                {k === "source" ? (
                  <a href={String(v)}>Source table →</a>
                ) : Array.isArray(v) ? (
                  v.join(" – ")
                ) : (
                  String(v)
                )}
              </dd>
            </div>
          ))}
      </dl>
    </>
  );
}
