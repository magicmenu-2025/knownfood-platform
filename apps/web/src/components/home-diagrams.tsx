"use client";
import { useLayoutEffect, useRef, useState } from "react"
import Link from "next/link";
import { Arrow } from "./editorial";
import { DivisionIcon, FoundationEmblem } from "./brand-icons";
import { LIBRARIES } from "./libraries";

type LibId = "food" | "recipes" | "kitchens"

/* The emblem's cube, drawn large: each face carries one library's color and icon.
   Geometry is the emblem's own (64-unit box, hexagon 32,7 … 10.35,19.5, centre 32,32). */
const S = 21.65 / 64
const T = 12.5 / 64
const V = 25 / 64
const FACES: { id: LibId; points: string; matrix: string }[] = [
  { id: "food", points: "32,7 53.65,19.5 32,32 10.35,19.5", matrix: `matrix(${S} ${-T} ${S} ${T} 10.35 19.5)` },
  { id: "recipes", points: "10.35,19.5 32,32 32,57 10.35,44.5", matrix: `matrix(${S} ${T} 0 ${V} 10.35 19.5)` },
  { id: "kitchens", points: "32,32 53.65,19.5 53.65,44.5 32,57", matrix: `matrix(${S} ${-T} 0 ${V} 32 32)` },
]

function CubeArt() {
  return (
    <g>
      {FACES.map((f) => (
        <a key={f.id} href={`/${f.id}`} className={`cube-face d-${f.id}`} aria-label={`Open Knowing ${f.id[0].toUpperCase() + f.id.slice(1)}`}>
          <polygon points={f.points} fill="color-mix(in srgb, var(--div) 20%, var(--surface))" />
          <g transform={f.matrix}>
            <g transform="translate(32 32) scale(0.66) translate(-32 -32)" style={{ color: "var(--ink)" }}>
              <DivisionIcon id={f.id} size={64} />
            </g>
          </g>
        </a>
      ))}
      <polygon pointerEvents="none" points="32,7 53.65,19.5 53.65,44.5 32,57 10.35,44.5 10.35,19.5" stroke="var(--ink)" strokeWidth="1.25" strokeLinejoin="miter" fill="none" />
      <path pointerEvents="none" d="M32 32 L10.35 19.5 M32 32 L53.65 19.5 M32 32 L32 57" stroke="var(--ink)" strokeWidth="1.25" fill="none" />
    </g>
  )
}

function Callout({ id, style, className = "" }: { id: LibId; style?: React.CSSProperties; className?: string }) {
  const l = LIBRARIES.find((x) => x.id === id)!
  return (
    <Link href={`/${id}`} className={`${l.cls} group block pt-3 ${className}`} style={{ borderTop: "4px solid var(--div)", ...style }}>
      <span className="flex items-center gap-3">
        <DivisionIcon id={id} size={36} />
        <span className="flex flex-1 flex-col">
          <span className="t-h3 text-[1.45rem]">{l.name}</span>
          <span className="t-mono text-mute">{l.short}</span>
        </span>
        <Arrow size={18} />
      </span>
      <span className="mt-2 block text-mute">{l.holds}.</span>
    </Link>
  )
}

export function Facets() {
  const W = 1136
  const H = 480
  const pct = (n: number, of: number) => `${(n / of) * 100}%`
  return (
    <div>
      {/* Wide screens: the cube with a line from each face to its description */}
      <div id="libraries" className="relative hidden lg:block" style={{ aspectRatio: `${W} / ${H}`, scrollMarginTop: "6rem" }}>
        <svg viewBox={`0 0 ${W} ${H}`} className="absolute inset-0 h-full w-full" role="group" aria-label="Explore the three libraries">
          <g transform="translate(344 26) scale(7)">
            <CubeArt />
          </g>
          <g pointerEvents="none" fill="none" strokeWidth="4" strokeLinejoin="miter">
            <path d="M644 119 L704 76 H796" stroke="var(--leaf)" />
            <path d="M416 250 L376 290 H340" stroke="var(--gold)" />
            <path d="M720 250 L760 290 H796" stroke="var(--steel)" />
          </g>
          <g pointerEvents="none">
            <circle cx="644" cy="119" r="7" fill="var(--leaf)" />
            <circle cx="416" cy="250" r="7" fill="var(--gold)" />
            <circle cx="720" cy="250" r="7" fill="var(--steel)" />
          </g>
        </svg>
        <h2 className="t-h2 absolute left-0 top-0" style={{ width: pct(340, W) }}>
          Facets of culinary knowledge
        </h2>
        <Callout id="food" className="absolute" style={{ left: pct(796, W), width: pct(340, W), top: pct(74, H) }} />
        <Callout id="recipes" className="absolute" style={{ left: 0, width: pct(340, W), top: pct(288, H) }} />
        <Callout id="kitchens" className="absolute" style={{ left: pct(796, W), width: pct(340, W), top: pct(288, H) }} />
      </div>

      {/* Phones and tablets: cube, then one line per facet */}
      <div className="lg:hidden">
        <h2 className="t-h2 max-w-[14ch]">Facets of culinary knowledge</h2>
        <div className="mt-8 grid items-center gap-8 md:grid-cols-[17rem_1fr]">
          <svg viewBox="7 4 50 56" className="mx-auto block w-full max-w-[17rem]" role="group" aria-label="Explore the three libraries">
            <CubeArt />
          </svg>
          <div className="flex flex-col gap-6">
            {(["food", "recipes", "kitchens"] as LibId[]).map((id) => (
              <Callout key={id} id={id} />
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

const AUDIENCES: [string, string][] = [
  ["Cooks and kitchens", "Tested recipes in real batch sizes, and credit for the ones they share."],
  ["Dietitians", "Nutrition and allergen facts with a source they can cite."],
  ["Educators", "Technique taught with measured outcomes alongside tradition."],
  ["Researchers", "Comparable data on food, yield and waste from many kitchens."],
  ["Food manufacturers", "Product facts and recipes delivered in one standard form."],
  ["Software builders", "Stable identifiers and an open format to build on."],
]

function HubMark({ size = 116 }: { size?: number }) {
  return (
    <span className="hub-mark" style={{ width: size, height: size }} aria-hidden="true">
      <FoundationEmblem size={Math.round(size * 0.5)} />
    </span>
  )
}

export function SharedData() {
  const left = AUDIENCES.slice(0, 3)
  const right = AUDIENCES.slice(3)
  const box = useRef<HTMLDivElement>(null)
  const [paths, setPaths] = useState<string[]>([])

  // Draw each connector from the shared source to the dot beside each reader, in real pixels.
  useLayoutEffect(() => {
    const el = box.current
    if (!el) return
    const draw = () => {
      const b = el.getBoundingClientRect()
      const hub = el.querySelector(".hub-mark")?.getBoundingClientRect()
      if (!hub || b.width === 0) return
      const cx = hub.left + hub.width / 2 - b.left
      const cy = hub.top + hub.height / 2 - b.top
      const r = hub.width / 2 + 9
      const out: string[] = []
      el.querySelectorAll<HTMLElement>(".aud").forEach((li) => {
        const lb = li.getBoundingClientRect()
        const isLeft = li.classList.contains("aud-left")
        const x = (isLeft ? lb.right : lb.left) - b.left
        const y = lb.top - b.top + 13
        const sx = cx + (isLeft ? -r : r)
        // Run level from the source, then bend only in the last stretch so lines clear the label.
        const bend = x + (isLeft ? 46 : -46)
        const c = x + (isLeft ? 20 : -20)
        out.push(`M${sx} ${cy} L${bend} ${cy} C ${c} ${cy}, ${c} ${y}, ${x} ${y}`)
      })
      setPaths(out)
    }
    draw()
    const ro = new ResizeObserver(draw)
    ro.observe(el)
    return () => ro.disconnect()
  }, [])
  return (
    <section className="bg-wash">
      <div className="editorial-wrap py-16 md:py-24">
        <div className="flex flex-col gap-4">
          <h2 className="t-h2 max-w-[18ch]">One shared source helps everyone who feeds people.</h2>
          <p className="t-lede text-mute">
            When kitchens, clinics, classrooms and software all start from the same checked facts, each can do its own
            work better.
          </p>
        </div>

        {/* Wide screens: the shared source at the centre, three readers on each side */}
        <div ref={box} className="relative mt-14 hidden lg:grid lg:grid-cols-[1fr_21rem_1fr] lg:items-center">
          <svg className="pointer-events-none absolute inset-0 h-full w-full overflow-visible" aria-hidden="true">
            {paths.map((d) => (
              <path key={d} d={d} fill="none" stroke="color-mix(in srgb, var(--muted) 40%, var(--wash))" strokeWidth="1.5" />
            ))}
          </svg>
          <ul className="relative flex flex-col gap-10 text-right">
            {left.map(([who, what]) => (
              <li key={who} className="aud aud-left">
                <h3 className="t-h4 text-[1.12rem]">{who}</h3>
                <p className="t-small mt-1 text-mute">{what}</p>
              </li>
            ))}
          </ul>
          <div className="relative flex flex-col items-center gap-3 text-center">
            <HubMark />
            <p className="t-h3">Shared knowledge</p>
            <p className="t-mono text-mute">checked · standardized · shared</p>
          </div>
          <ul className="relative flex flex-col gap-10">
            {right.map(([who, what]) => (
              <li key={who} className="aud aud-right">
                <h3 className="t-h4 text-[1.12rem]">{who}</h3>
                <p className="t-small mt-1 text-mute">{what}</p>
              </li>
            ))}
          </ul>
        </div>

        {/* Phones and tablets: the source, then a single thread through each reader */}
        <div className="mt-10 lg:hidden">
          <div className="flex items-center gap-4">
            <HubMark size={64} />
            <div>
              <p className="t-h3">Shared knowledge</p>
              <p className="t-mono text-mute">checked · standardized · shared</p>
            </div>
          </div>
          <ul className="thread mt-2">
            {AUDIENCES.map(([who, what]) => (
              <li key={who}>
                <h3 className="t-h4 text-[1.08rem]">{who}</h3>
                <p className="t-small mt-[2px] text-mute">{what}</p>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  )
}
