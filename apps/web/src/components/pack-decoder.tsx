"use client";
import { useState } from "react";
const UNITS: Record<string, string> = { LB: "lb", OZ: "oz", QT: "qt", GAL: "gal", CT: "ct", EA: "ea" }

function decode(raw: string) {
  const s = raw.trim().toUpperCase()
  const m = s.match(/^(?:(\d+)\s*\/\s*)?(#\s*\d+|\d+(?:\.\d+)?)\s*([A-Z]+)$/)
  if (!m) return null
  const inner = m[1] ? Number(m[1]) : 1
  const size = m[2].replace(/\s/g, "")
  const unit = m[3]
  if (size.startsWith("#")) {
    if (unit !== "CN") return null
    return { inner, each: `No. ${size.slice(1)} can`, total: `${inner} × No. ${size.slice(1)} can`, single: !m[1] }
  }
  const u = UNITS[unit]
  if (!u) return null
  const n = Number(size)
  const tot = Math.round(n * inner * 100) / 100
  let total = `${tot} ${u}`
  if (unit === "OZ" && tot >= 16) total += ` (${Math.round((tot / 16) * 100) / 100} lb)`
  if (unit === "QT" && tot >= 4) total += ` (${Math.round((tot / 4) * 100) / 100} gal)`
  return { inner, each: `${n} ${u}`, total, single: !m[1] }
}

export function PackDecoder() {
  const [raw, setRaw] = useState("6/#10 CN")
  const d = decode(raw)
  return (
    <div className="label">
      <p className="t-mono">packaging_hierarchy</p>
      <label htmlFor="pack" className="label-title mt-2 block text-[clamp(1.6rem,5vw,2.1rem)]">
        Pack string decoder
      </label>
      <input
        id="pack"
        value={raw}
        onChange={(e) => setRaw(e.target.value)}
        className="t-mono mt-3 min-h-[2.75rem] w-full border-2 border-ink bg-paper px-3 text-[1rem]"
        spellCheck={false}
      />
      <div className="mt-2 flex flex-wrap gap-2">
        {["12/1 QT", "4/5 LB", "6/#10 CN", "36/1.55 OZ", "40 LB"].map((x) => (
          <button key={x} className={`chip min-h-[2rem] cursor-pointer px-2 ${raw === x ? "chip-solid" : "hover:bg-wash"}`} onClick={() => setRaw(x)}>
            {x}
          </button>
        ))}
      </div>
      <div className="mt-4 rule-heavy" />
      {d ? (
        <ol aria-live="polite">
          {(
            [
              ["Case", d.single ? "1 unit" : `${d.inner} inner packs`],
              ["Inner pack", d.each],
              ["Consumer unit", "From the specification"],
              ["Serving", "From the label, in g, ml or ea"],
            ] as [string, string][]
          ).map(([k, v], i) => (
            <li
              key={k}
              className="flex items-baseline gap-3 border-ink py-2 font-display text-[0.97rem]"
              style={{ borderTopWidth: i ? 1 : 0, paddingLeft: `${i * 0.9}rem` }}
            >
              <span className="t-mono text-mute" aria-hidden="true">
                {i ? "└" : "■"}
              </span>
              <span className="font-[780]">{k}</span>
              <span className="ml-auto text-right">{v}</span>
            </li>
          ))}
          <li className="label-row" style={{ borderTopWidth: 4 }}>
            <b>Total in case</b>
            <b className="num">{d.total}</b>
          </li>
        </ol>
      ) : (
        <p className="pt-3 text-mute">Use a form like 12/1 QT, 4/5 LB or 6/#10 CN.</p>
      )}
      <p className="t-small mt-3 text-mute">The original string is always kept beside the parsed hierarchy.</p>
    </div>
  )
}
