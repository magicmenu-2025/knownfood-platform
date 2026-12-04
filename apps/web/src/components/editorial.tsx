import type { ReactNode } from "react";

export function Arrow({ size = 18 }: { size?: number }) {
  return (
    <svg className="arr" width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path d="M3 10h13M11 4.5 16.5 10 11 15.5" stroke="currentColor" strokeWidth="2.2" strokeLinecap="square" />
    </svg>
  )
}

/** A drawing plate: one brand icon shown large, framed and captioned like a technical figure. */
export function Plate({ children, fig, caption }: { children: ReactNode; fig: string; caption: string }) {
  return (
    <figure className="plate">
      <div className="plate-art">{children}</div>
      <figcaption className="t-mono flex items-baseline justify-between gap-3 border-t border-ink px-3 py-2">
        <span>{fig}</span>
        <span className="text-right text-mute">{caption}</span>
      </figcaption>
    </figure>
  )
}

export function SectionHead({
  eyebrow,
  title,
  children,
  id,
}: {
  eyebrow?: string
  title: ReactNode
  children?: ReactNode
  id?: string
}) {
  return (
    <header id={id} className="flex flex-col gap-4" style={{ scrollMarginTop: "5.5rem" }}>
      {eyebrow && <p className="eyebrow">{eyebrow}</p>}
      <h2 className="t-h2 max-w-[20ch]">{title}</h2>
      {children && <div className="t-lede text-mute">{children}</div>}
    </header>
  )
}

