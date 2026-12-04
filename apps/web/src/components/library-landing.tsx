import Link from "next/link";
import { LIBRARIES } from "./libraries";
import { DivisionIcon } from "./brand-icons";
import { Arrow, Plate } from "./editorial";
type LibraryId = (typeof LIBRARIES)[number]["id"];
/** Opening block shared by the three library pages. */
export function LibraryHero({
  index,
  name,
  question,
  lede,
  facts,
  note,
}: {
  index: string
  name: string
  question: string
  lede: string
  facts: [string, string][]
  note?: string
}) {
  const id = index === "1" ? "food" : index === "2" ? "recipes" : "kitchens"
  const caption = { food: "Pear, cross-section", recipes: "Balance scale", kitchens: "Steam-jacketed kettle" }[id]
  return (
    <section className="editorial-wrap pt-10 pb-12 md:pt-16 md:pb-16">
      <div className="grid gap-8 lg:grid-cols-12 lg:gap-12">
        <div className="lg:col-span-8">
          <div className="flex items-center gap-3 rise">
            <DivisionIcon id={id} size={36} />
            <p className="eyebrow" style={{ color: "var(--ink)" }}>
              Library {index} of 3 · {name}
            </p>
          </div>
          <h1 className="t-h1 mt-5 max-w-[15ch] rise rise-2">{question}</h1>
          <div className="mt-3 h-[9px] w-full max-w-[26rem] bg-div grow-x" />
          <p className="t-lede mt-8 rise rise-3">{lede}</p>
        </div>
        <div className="flex flex-col gap-5 lg:col-span-4 rise rise-4">
          <div className="hidden lg:block">
            <Plate fig={`Fig. ${index}`} caption={caption}>
              <DivisionIcon id={id} size={176} />
            </Plate>
          </div>
          <dl>
            {facts.map(([k, v]) => (
              <div key={k} className="label-row" style={{ borderColor: "var(--line)" }}>
                <dt className="eyebrow">{k}</dt>
                <dd className="text-right">
                  <b>{v}</b>
                </dd>
              </div>
            ))}
          </dl>
          {note && <p className="t-mono -mt-2 text-mute">{note}</p>}
        </div>
      </div>
    </section>
  )
}

/** Closing block on each library page: the other two libraries. */
export function OtherLibraries({ current }: { current: LibraryId }) {
  const rest = LIBRARIES.filter((l) => l.id !== current)
  return (
    <section className="editorial-wrap pb-20 pt-4">
      <div className="rule-heavy pt-6">
        <p className="eyebrow">The other two libraries</p>
        <div className="mt-5 grid gap-5 md:grid-cols-2">
          {rest.map((l) => (
            <Link
              key={l.id}
              href={`/${l.id}`}
              className={`${l.cls} group flex flex-col gap-3 border border-line bg-surface p-5 transition-colors hover:border-ink`}
            >
              <span className="flex items-center gap-2.5">
                <DivisionIcon id={l.id} size={26} />
                <span className="t-h4">{l.name}</span>
              </span>
              <span className="t-h3">{l.question}</span>
              <span className="link self-start text-[0.95rem]">
                Open {l.name} <Arrow size={16} />
              </span>
            </Link>
          ))}
        </div>
      </div>
    </section>
  )
}
export function PageNav({ items }: { items: [string, string][] }) {
  return (
    <nav aria-label="On this page" className="editorial-wrap -mt-4 pb-10">
      <div className="flex flex-wrap items-center gap-2 border-t border-ink pt-4">
        <span className="eyebrow mr-2">On this page</span>
        {items.map(([label, id]) => (
          <a href={`/${id}`} key={id} className="chip min-h-[2.2rem] cursor-pointer px-3 hover:bg-wash">
            {label}
          </a>
        ))}
      </div>
    </nav>
  )
}

export function Anchor({ id }: { id: string }) {
  return <span id={id} className="block" style={{ scrollMarginTop: "5.5rem" }} />
}


export function ToolLink({href, title, children}: {href: string; title: string; children: string}) {
  return <Link className="block border-t-4 border-div bg-surface p-5" href={href}>
    <span className="link">{title}<Arrow /></span>
    <p className="t-small mt-2 text-mute">{children}</p>
  </Link>;
}
