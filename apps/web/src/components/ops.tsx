"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Activity,
  Check,
  Clock,
  Radio,
  ShieldCheck,
  TriangleAlert,
} from "lucide-react";
import { request } from "@/lib/api-client";
import { holdSeconds, showNumber, titleCase } from "@/lib/domain";
import type { Audit, Dag, Observation, Reading, Run, Twin } from "@/types/api";
import { Crumb, ErrorText, Modal, useResource, useSession } from "./shell";
import { RunGraphCanvas } from "./graph";
export function Kitchen({
  twinId,
  initialRun,
}: {
  twinId: string;
  initialRun?: string;
}) {
  const s = useSession(),
    twins = useResource<Twin[]>("twins"),
    [chosen, setChosen] = useState(""),
    [runId, setRun] = useState(initialRun ?? ""),
    [draft, setDraft] = useState(initialRun ?? "");
  const [observed, setObserved] = useState<Record<string, string[]>>({});
  const observe = useCallback((r: Reading) => {
    const key = r.twin_id + "/" + r.event.station_id;
    setObserved((prev) =>
      prev[key]?.includes(r.protocol)
        ? prev
        : { ...prev, [key]: [...(prev[key] ?? []), r.protocol] },
    );
  }, []);
  const demo = useQuery({
    queryKey: ["fixture-run"],
    enabled: s.demo,
    queryFn: async () => (await import("@/lib/demo")).demoRun(),
  });
  const id = runId || demo.data || "",
    t =
      twinId === "kitchen"
        ? (twins.data?.find((t) => t.id === chosen) ?? twins.data?.[0])
        : twins.data?.find((t) => t.id === twinId);
  const graph = useResource<Run>("runs/" + encodeURIComponent(id), !!t && !!id);
  return (
    <div className="wrap">
      <Crumb section="Kitchen operations" />
      <header className="article-head">
        <div className="kicker green">
          <Radio size={15} /> KITCHEN TWIN · OPS/V1
        </div>
        <h1>{t?.name ?? "Kitchen console"}</h1>
        <p>
          Equipment assignments, live temperatures and proof of preparation.
        </p>
      </header>
      <ErrorText error={twins.error || graph.error} />
      {!s.demo && !s.apiKey && (
        <p className="notice">
          Connect your workspace key in the navigation to load its kitchens.
        </p>
      )}
      {twins.data &&
        (!t ? (
          <p>No matching kitchen in this workspace.</p>
        ) : (
          <>
            {twinId === "kitchen" && twins.data.length > 1 && (
              <label>
                Kitchen twin
                <select
                  value={t.id}
                  onChange={(e) => {
                    setChosen(e.target.value);
                    setRun("");
                    setDraft("");
                  }}
                >
                  {twins.data.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <div className="cols">
              {t.zones.map((z) => (
                <section className="panel" key={z.zone_id}>
                  <div className="kicker green">
                    {z.allergen_isolated ? (
                      <ShieldCheck size={15} />
                    ) : (
                      <Activity size={15} />
                    )}{" "}
                    {z.allergen_isolated
                      ? "CERTIFIED ISOLATED ZONE"
                      : "PREPARATION ZONE"}
                  </div>
                  <h2>{z.name}</h2>
                  {z.certified_free_from.length > 0 && (
                    <div className="badges">
                      {z.certified_free_from.map((a) => (
                        <span key={a} className="badge safe">
                          <ShieldCheck size={12} />
                          FREE FROM · {titleCase(a)}
                        </span>
                      ))}
                    </div>
                  )}
                  {t.equipment
                    .filter((eq) => eq.zone_id === z.zone_id)
                    .map((eq) => (
                      <p key={eq.station_id}>
                        <strong>{eq.station_id}</strong> ·{" "}
                        {eq.capabilities.join(", ")}
                        {observed[t.id + "/" + eq.station_id]?.map(
                          (protocol) => (
                            <span className="badge" key={protocol}>
                              <Radio size={12} />
                              {titleCase(protocol)}
                            </span>
                          ),
                        )}
                      </p>
                    ))}
                </section>
              ))}
            </div>
            <p className="media-note">
              Supported telemetry adapters · OPC UA 30200 combi ovens · NAFEM
              NDP chillers and hold cabinets · Matter 1.3 ovens · MQTT wireless
              probes
            </p>
            {!s.demo && (
              <form
                className="panel row"
                onSubmit={(e) => {
                  e.preventDefault();
                  setRun(draft);
                }}
              >
                <label>
                  Run UUID
                  <input
                    required
                    value={draft}
                    onChange={(e) => setDraft(e.target.value)}
                  />
                </label>
                <button>Load run</button>
              </form>
            )}
            {graph.data &&
              (graph.data.twin_id === t.id ? (
                <RunConsole
                  key={id}
                  twin={t}
                  run={graph.data}
                  observe={observe}
                />
              ) : (
                <p role="alert">This run belongs to a different kitchen.</p>
              ))}
            <Link className="btn" href={"/reserve/" + t.id}>
              Open reservation handoff →
            </Link>
          </>
        ))}
    </div>
  );
}
function RunConsole({
  twin,
  run,
  observe,
}: {
  twin: Twin;
  run: Run;
  observe: (r: Reading) => void;
}) {
  const s = useSession(),
    qc = useQueryClient(),
    [order, setOrder] = useState(
      run.orders.find((o) => o.order_id === "B")?.order_id ??
        run.orders[0]?.order_id ??
        "",
    ),
    [modal, setModal] = useState(false),
    [promotion, setPromotion] = useState<string[]>([]);
  const audit = useQuery({
    queryKey: ["audit", run.id],
    queryFn: () => request<Audit>(s, "runs/" + run.id + "/compliance"),
    refetchInterval: s.demo ? false : 5000,
  });
  const ended = useRef(audit.data?.status);
  const status = audit.data?.status;
  useEffect(() => {
    const prev = ended.current;
    ended.current = status;
    if (status !== "COMPLETED" || prev !== "RUNNING") return;
    let active = true;
    void Promise.all(
      [...new Set(run.orders.map((o) => o.recipe_uri))].map(async (uri) => {
        const [canonical, semver] = uri.split("@");
        const slug = canonical.split(":").at(-1);
        const d = await request<Dag>(
          s,
          "dags/" + slug + (semver ? "?semver=" + semver : ""),
        );
        return run.orders.some((o) => o.dag_revision_id === d.revision.id) &&
          d.revision.trust_tier === 2
          ? d.title
          : "";
      }),
    )
      .then((titles) => {
        if (active) setPromotion(titles.filter(Boolean));
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [status, run.orders, s]);
  return (
    <>
      <section className="panel">
        <div className="section-line">
          <h2>Merged run graph</h2>
          <span className="badge">
            {status ?? run.status} · {run.orders.length} orders
          </span>
        </div>
        <code className="uri">{run.id}</code>
        <RunGraphCanvas run={run} />
      </section>
      <LiveTelemetryChart
        observe={observe}
        twin={twin}
        run={run}
        complete={() => qc.invalidateQueries({ queryKey: ["audit", run.id] })}
      />
      {promotion.length > 0 && (
        <p className="notice" role="status">
          <ShieldCheck size={16} className="inline" /> Tier 2 · Telemetry-proven
          · {promotion.join(", ")}
        </p>
      )}
      <section className="panel">
        <div className="section-line">
          <h2>Compliance proofs</h2>
          <div className="row">
            <label>
              Order
              <select value={order} onChange={(e) => setOrder(e.target.value)}>
                {run.orders.map((o) => (
                  <option key={o.order_id}>{o.order_id}</option>
                ))}
              </select>
            </label>
            <button
              disabled={status !== "COMPLETED" || !order}
              onClick={() => setModal(true)}
            >
              View FHIR observation
            </button>
          </div>
        </div>
        <ErrorText error={audit.error} />
        {audit.data?.assertions.map((a) => (
          <div key={a.assertion_id} className="proof">
            <span className={"badge " + (a.passed ? "safe" : "warn")}>
              {a.passed ? <Check size={14} /> : <TriangleAlert size={14} />}{" "}
              {a.assertion_type} · {a.status}
            </span>
            <small>{a.node_id}</small>
            <code className="uri">{a.proof_hash_sha256}</code>
          </div>
        ))}
      </section>
      <JitSourcingPanel run={run} />
      {modal && (
        <FhirIntakeModal
          run={run.id}
          order={order}
          close={() => setModal(false)}
        />
      )}
    </>
  );
}
function LiveTelemetryChart({
  observe,
  twin,
  run,
  complete,
}: {
  twin: Twin;
  run: Run;
  complete: () => void;
  observe: (r: Reading) => void;
}) {
  const s = useSession(),
    [readings, setReadings] = useState<Reading[]>([]),
    [state, setState] = useState("Waiting for readings"),
    [station, select] = useState(""),
    [sensor, setSensor] = useState(""),
    [busy, setBusy] = useState(false);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);
  useEffect(
    () => () => {
      if (timer.current) clearInterval(timer.current);
    },
    [],
  );
  useEffect(() => {
    if (s.demo || !s.apiKey) return;
    const controller = new AbortController();
    let retry: ReturnType<typeof setTimeout>,
      delay = 1000;
    async function connect() {
      try {
        const r = await fetch("/api/telemetry/" + twin.id, {
          headers: { "X-API-Key": s.apiKey },
          signal: controller.signal,
        });
        if (!r.ok || !r.body) throw Error("Stream unavailable");
        const reader = r.body.getReader(),
          decoder = new TextDecoder();
        let tail = "";
        setState("Connected · awaiting readings");
        for (;;) {
          const { value, done } = await reader.read();
          if (done) break;
          tail += decoder.decode(value, { stream: true });
          const lines = tail.split("\n");
          tail = lines.pop() ?? "";
          for (const line of lines) {
            const sample = JSON.parse(line);
            if (sample.type === "ACCESS_DENIED") {
              setState("Kitchen stream access denied");
              return;
            }
            if (sample.type === "STREAM_OVERFLOW") {
              setReadings([]);
              setState("Stream gap · hold timer reset");
              continue;
            }
            if (
              sample.twin_id === twin.id &&
              sample.event?.run_graph_id?.replace(/^lk:/, "kf:") === "kf:run:" + run.id &&
              sample.event.metric === "TEMPERATURE"
            ) {
              delay = 1000;
              observe(sample);
              setReadings((prev) => [...prev.slice(-599), sample]);
              setState("Receiving telemetry");
            }
          }
        }
      } catch {
        /* Reconnect after transient stream or network interruptions. */
      }
      if (!controller.signal.aborted) {
        setState("Reconnecting to kitchen stream");
        retry = setTimeout(connect, delay);
        delay = Math.min(15000, delay * 2);
      }
    }
    void connect();
    return () => {
      controller.abort();
      clearTimeout(retry);
    };
  }, [s.demo, s.apiKey, twin.id, run.id, observe]);
  const ramp = async () => {
    setBusy(true);
    setReadings([]);
    const fixture = await import("@/lib/demo"),
      data = fixture.demoReadings();
    let i = 0;
    setState("Replaying recorded thermal ramp");
    timer.current = setInterval(() => {
      const sample = data[i++];
      observe(sample);
      setReadings((prev) => [...prev, sample]);
      if (i === data.length) {
        clearInterval(timer.current!);
        timer.current = null;
        fixture.finishRamp();
        complete();
        setState("Demo ramp complete");
        setBusy(false);
      }
    }, 65);
  };
  const ids = [...new Set(readings.map((r) => r.event.node_id))],
    node = station || ids[0],
    samples = readings.filter((r) => r.event.node_id === node),
    sensors = [
      ...new Set(
        samples.filter((r) => r.measurement === "core").map((r) => r.sensor_id),
      ),
    ],
    core = samples.filter(
      (r) => r.measurement === "core" && r.sensor_id === (sensor || sensors[0]),
    );
  const points = new Map<
    string,
    { time: string; core?: number; chamber?: number }
  >();
  for (const r of samples) {
    if (r.measurement === "core" && !core.includes(r)) continue;
    const time = r.event.observed_at;
    points.set(time, {
      ...points.get(time),
      time: new Date(time).toISOString().slice(11, 19),
      [r.measurement]: r.event.value,
    });
  }
  return (
    <section className="panel">
      <div className="section-line">
        <h2>Live telemetry</h2>
        {s.demo && (
          <button className="primary" disabled={busy} onClick={ramp}>
            <Activity size={15} /> Run Demo Thermal Ramp
          </button>
        )}
      </div>
      <p role="status">{state}</p>
      <div className="row">
        <span className="badge">
          <Clock size={13} />
          Core hold · {holdSeconds(core)} s / 15 s
        </span>
        <span className="badge">HACCP limit · 74.0 °C</span>
        {ids.length > 1 && (
          <label>
            Run node
            <select
              value={node}
              onChange={(e) => {
                select(e.target.value);
                setSensor("");
              }}
            >
              {ids.map((id) => (
                <option key={id}>{id}</option>
              ))}
            </select>
          </label>
        )}
        {sensors.length > 1 && (
          <label>
            Core probe
            <select
              value={sensor || sensors[0]}
              onChange={(e) => setSensor(e.target.value)}
            >
              {sensors.map((id) => (
                <option key={id}>{id}</option>
              ))}
            </select>
          </label>
        )}
      </div>
      <div className="chart">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={[...points.values()]}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="time" tick={{ fontSize: 10 }} />
            <YAxis unit="°C" domain={[0, "auto"]} />
            <Tooltip />
            <ReferenceLine
              y={74}
              stroke="#a34c30"
              strokeDasharray="6 3"
              label="74.0 °C"
            />
            <Line
              name="Core °C"
              dataKey="core"
              stroke="#337c56"
              strokeWidth={3}
              isAnimationActive={false}
              connectNulls
            />
            <Line
              name="Chamber °C"
              dataKey="chamber"
              stroke="#ae7030"
              isAnimationActive={false}
              connectNulls
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
function FhirIntakeModal({
  run,
  order,
  close,
}: {
  run: string;
  order: string;
  close: () => void;
}) {
  const f = useResource<Observation>(
    `runs/${run}/fhir-intake?order_id=${encodeURIComponent(order)}`,
  );
  return (
    <Modal title="HL7 FHIR R4 Observation" close={close}>
      <p>
        This Observation records verified meal preparation, nutrient quantities
        and compliance proofs. FHIR R5 NutritionIntake can represent a
        separately documented intake event.
      </p>
      <ErrorText error={f.error} />
      {f.data && <pre>{JSON.stringify(f.data, null, 2)}</pre>}
    </Modal>
  );
}
type Route = {
  id: string;
  corridor: string;
  dispatch_at: string;
  delivery_fee_cents: number;
  fulfillment_carrier_id: string;
  stops: { twin_id: string; delivery_fee_cents: number }[];
  finalized: boolean;
};
function JitSourcingPanel({ run }: { run: Run }) {
  const s = useSession(),
    twins = useResource<Twin[]>("twins"),
    [date, setDate] = useState(""),
    [extra, setExtra] = useState<string[]>([]);
  const routes = useMutation({
    mutationFn: () =>
      request<{ routes: Route[] }>(s, "sourcing/consolidate-prep-window", {
        twin_ids: [run.twin_id, ...extra],
        ...(date ? { service_date: date } : {}),
      }),
  });
  return (
    <section className="panel stack">
      <h2>JIT sourcing &amp; courier loop</h2>
      {run.sourcing_plan.allocations
        .filter((a) => a.source === "OFFER")
        .map((a, i) => (
          <div className="proof" key={i}>
            <h3>{a.sku}</h3>
            <div className="badges">
              <span className="badge">Seller · {a.seller_id}</span>
              <span className="badge">
                Carrier · {a.fulfillment_carrier_id}
              </span>
            </div>
            <small>
              {a.channel_type} · {a.lead_time_minutes} min ·{" "}
              {showNumber(a.quantity_si)} {a.unit_si}
            </small>
          </div>
        ))}
      <p>
        <Clock size={16} className="inline" /> 1:30 PM local cutoff · 2:00 PM
        consolidated dispatch. The courier fee is split across stops.
      </p>
      <p>
        Guest / restaurant · Zero guest fee $0 / $12 · Hybrid split $7 / $5 ·
        Prepaid $14 / $0
      </p>
      <label>
        Service date
        <input
          type="date"
          value={date}
          onChange={(e) => setDate(e.target.value)}
        />
      </label>
      {twins.data
        ?.filter((t) => t.id !== run.twin_id)
        .map((t) => (
          <label className="check-label" key={t.id}>
            <input
              type="checkbox"
              checked={extra.includes(t.id)}
              onChange={() =>
                setExtra(
                  extra.includes(t.id)
                    ? extra.filter((x) => x !== t.id)
                    : [...extra, t.id],
                )
              }
            />
            {t.name}
          </label>
        ))}
      <button onClick={() => routes.mutate()} disabled={routes.isPending}>
        Consolidate prep window
      </button>
      <ErrorText error={routes.error} />
      {routes.data?.routes.length === 0 && (
        <p>No eligible same-corridor gaps.</p>
      )}
      {routes.data?.routes.map((r) => (
        <div key={r.id}>
          <strong>
            {r.corridor} · {r.finalized ? "Finalized" : "Preview"}
          </strong>
          <p>
            {r.fulfillment_carrier_id} · {r.dispatch_at}
          </p>
          {r.stops.map((stop) => (
            <p key={stop.twin_id}>
              {stop.twin_id} · ${(stop.delivery_fee_cents / 100).toFixed(2)}
            </p>
          ))}
        </div>
      ))}
    </section>
  );
}
