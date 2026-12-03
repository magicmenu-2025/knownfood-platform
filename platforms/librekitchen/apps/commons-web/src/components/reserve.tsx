"use client";
import { useState, useEffect, useRef } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQuery, useMutation } from "@tanstack/react-query";
import { CalendarCheck, Printer, ShieldCheck, Truck } from "lucide-react";
import QRCode from "qrcode";
import { catalog, handoff, presetToken, prep } from "@/lib/api-client";
import { ingredient, presets, titleCase, type Preset } from "@/lib/domain";
import { fees, type Allocation, type Pricing, type Twin } from "@/types/api";
import { Crumb, ErrorText, useResource, useSession } from "./shell";
export function Reserve({
  twinId,
  menu,
  partnerName,
}: {
  twinId: string;
  menu?: string[];
  partnerName?: string;
}) {
  const s = useSession(),
    router = useRouter(),
    [dish, setDish] = useState(""),
    [date, setDate] = useState(""),
    [size, setSize] = useState(1),
    [model, setModel] = useState<Pricing>("ZERO_GUEST_FEE"),
    [token, setToken] = useState(""),
    [preset, setPreset] = useState<Preset | "token">(
      s.demo ? "isolated" : "token",
    );
  const list = useQuery({
      queryKey: ["menu", s.demo],
      queryFn: () => catalog(s, new URLSearchParams()),
    }),
    twins = useResource<Twin[]>("twins", s.demo || !!s.apiKey);
  const t =
      twinId === "kitchen"
        ? twins.data?.[0]
        : twins.data?.find((t) => t.id === twinId),
    id = t?.id ?? twinId;
  const dishes = list.data?.filter((d) =>
    s.demo
      ? ["wild-mushroom-risotto", "herb-roasted-chicken-farro-bowl"].includes(
          d.slug,
        )
      : !menu || menu.includes(d.revision.id),
  );
  const selected =
    dish ||
    dishes?.find((d) => d.slug === "wild-mushroom-risotto")?.revision.id ||
    dishes?.[0]?.revision.id ||
    "";
  const submit = useMutation({
    mutationFn: async () => {
      const scoped = preset === "token" ? token : await presetToken(s, preset);
      const ref = crypto.randomUUID(),
        result = await handoff(s, {
          twin_id: id,
          order_id: "guest-" + ref,
          dag_revision_id: selected,
          token: scoped,
          servings: 1,
          lead_time_budget_minutes: 90,
          reservation: {
            party_size: size,
            reservation_ref: ref,
            due_at: new Date(date).toISOString(),
            pricing_model: model,
          },
        });
      setToken("");
      router.push(
        "/reserve/" +
          encodeURIComponent(id) +
          "/prep-card/" +
          encodeURIComponent(result.id),
      );
    },
  });
  return (
    <div className="wrap">
      <Crumb section="Reservations" />
      <header className="article-head">
        <div className="kicker green">
          <CalendarCheck size={15} /> RESERVATION HANDOFF
        </div>
        <h1>A safe plate for your table.</h1>
        <p>
          {partnerName ?? t?.name ?? "Restaurant kitchen"} · Attach a scoped
          food persona to one menu dish for your reservation.
        </p>
      </header>
      <form
        className="panel stack"
        onSubmit={(e) => {
          e.preventDefault();
          submit.mutate();
        }}
      >
        <h2>Meal handoff</h2>
        <div className="field-grid">
          <label>
            Menu dish
            <select
              required
              value={selected}
              onChange={(e) => setDish(e.target.value)}
            >
              {dishes?.map((d) => (
                <option value={d.revision.id} key={d.id}>
                  {d.title}
                </option>
              ))}
            </select>
          </label>
          <label>
            Reservation time (your local time)
            <input
              required
              type="datetime-local"
              value={date}
              onChange={(e) => setDate(e.target.value)}
            />
          </label>
          <label>
            Party size
            <input
              required
              type="number"
              min={1}
              max={999}
              value={size}
              onChange={(e) => setSize(Number(e.target.value))}
            />
          </label>
        </div>
        <label>
          Food persona
          <select
            value={preset}
            onChange={(e) => setPreset(e.target.value as typeof preset)}
          >
            <option value="token">Paste scoped constraint token</option>
            {(s.demo || s.apiKey) &&
              Object.entries(presets).map(([k, p]) => (
                <option value={k} key={k}>
                  {p.label}
                </option>
              ))}
          </select>
        </label>
        {preset === "token" && (
          <label>
            Scoped constraint token
            <input
              required
              type="password"
              autoComplete="off"
              value={token}
              onChange={(e) => setToken(e.target.value)}
            />
          </label>
        )}
        <fieldset>
          <legend>Sourcing fee · guest / restaurant</legend>
          <div className="row">
            {(Object.keys(fees) as Pricing[]).map((k) => (
              <label className="check-label" key={k}>
                <input
                  type="radio"
                  name="fee"
                  checked={model === k}
                  onChange={() => setModel(k)}
                />
                {titleCase(k).toLowerCase()} · ${fees[k][0]} / ${fees[k][1]}
              </label>
            ))}
          </div>
        </fieldset>
        <button
          className="primary"
          disabled={!selected || submit.isPending || id === "kitchen"}
        >
          <ShieldCheck size={16} /> Submit persona handoff
        </button>
        <ErrorText error={submit.error || list.error || twins.error} />
        {!s.demo && id === "kitchen" && (
          <p>
            Open the restaurant-specific handoff link in your reservation
            confirmation.
          </p>
        )}
      </form>
    </div>
  );
}
function LotCode({ allocation }: { allocation: Allocation }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const payload = JSON.stringify(allocation.qr_payload);
  useEffect(() => {
    if (ref.current && payload)
      void QRCode.toCanvas(ref.current, payload, { width: 108, margin: 2 });
  }, [payload]);
  return (
    <div className="row">
      <canvas className="qr" ref={ref} aria-label="FSMA lot QR code" />
      <div>
        <strong>{allocation.sku}</strong>
        <p>
          {allocation.order_quantity_si ?? allocation.quantity_si}{" "}
          {allocation.unit_si} · {allocation.seller_id} →{" "}
          {allocation.fulfillment_carrier_id}
        </p>
        <code className="hash">{payload}</code>
      </div>
    </div>
  );
}
export function PrepCard({ twinId, id }: { twinId: string; id: string }) {
  const s = useSession(),
    query = useQuery({
      queryKey: ["prep", s.demo, id],
      queryFn: () => prep(s, id),
      retry: false,
    }),
    c = query.data;
  return (
    <div className="wrap">
      <article className="print-card">
        <Crumb section="Reservations" title="Prep card" />
        <div className="section-line">
          <div className="kicker green">
            <ShieldCheck size={15} /> KITCHEN COPY
          </div>
          <button className="no-print" onClick={() => window.print()}>
            <Printer size={15} />
            Print card
          </button>
        </div>
        <h1>Chef Safe-Plate Prep Card</h1>
        <ErrorText error={query.error} />
        {c && (
          <>
            <code className="uri">
              Order {c.order_id} · Run {c.run_graph_id}
            </code>
            <section className="panel">
              <h2>Station &amp; safety checks</h2>
              <p>
                <ShieldCheck size={15} className="inline" /> Allergen zone ·{" "}
                {c.allergen_zone}
              </p>
              <div className="badges">
                {c.required_free_from.map((a) => (
                  <span key={a} className="badge safe">
                    <ShieldCheck size={12} />
                    FREE FROM · {titleCase(a)}
                  </span>
                ))}
              </div>
              {c.swaps.map((v) => (
                <p key={v.node_id}>
                  Swap · {ingredient(v.from_concept_uri)} →{" "}
                  {ingredient(v.to_concept_uri)}
                </p>
              ))}
              <p>
                IDDSI checks ·{" "}
                {c.iddsi_checks.length
                  ? c.iddsi_checks
                      .map(
                        (v) =>
                          v.node_id +
                          " " +
                          (v.max_particle_size_mm
                            ? v.max_particle_size_mm + " mm"
                            : (v.required_capability ?? "texture check")),
                      )
                      .join(", ")
                  : "None specified"}
              </p>
            </section>
            <div className="cols">
              <section className="panel">
                <h2>Adapted steps</h2>
                <ol>
                  {c.adapted_steps.map((n) => (
                    <li key={n.id}>
                      {titleCase(n.step?.node_id ?? n.id)} ·{" "}
                      {n.station_id ?? n.zone_id}
                    </li>
                  ))}
                </ol>
              </section>
              <section className="panel">
                <h2>
                  <Truck size={18} className="inline" /> Incoming lots
                </h2>
                {c.incoming.length ? (
                  c.incoming.map((a, i) => <LotCode key={i} allocation={a} />)
                ) : (
                  <p>Available from kitchen inventory.</p>
                )}
                {c.unresolved_gaps.length > 0 && (
                  <p className="alert">
                    ⚠ Unresolved sourcing gaps ·{" "}
                    {JSON.stringify(c.unresolved_gaps)}
                  </p>
                )}
                <p>
                  {titleCase(c.pricing_model)} · guest $
                  {(c.guest_sourcing_surcharge_cents / 100).toFixed(2)} /
                  restaurant ${(c.restaurant_fee_cents / 100).toFixed(2)}
                </p>
              </section>
            </div>
            <Link className="inline no-print" href={"/reserve/" + twinId}>
              Prepare another handoff →
            </Link>
          </>
        )}
      </article>
    </div>
  );
}
