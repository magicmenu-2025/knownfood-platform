"use client";
import { useId, useState, type KeyboardEvent } from "react";
import Link from "next/link";

export type Endpoint = [method: string, path: string, access: string, description: string];
export function ApiBlock({base, endpoints, examples}: {
  base: string; endpoints: Endpoint[]; examples: [string, string][];
}) {
  const [selected, setSelected] = useState(0);
  const groupId = useId();
  const focusExample = (event: KeyboardEvent<HTMLButtonElement>, index: number) => {
    const last = examples.length - 1;
    const destinations: Record<string, number> = {
      ArrowRight: (index + 1) % examples.length,
      ArrowLeft: (index + last) % examples.length,
      Home: 0, End: last,
    };
    const next = destinations[event.key];
    if (next === undefined) return;
    event.preventDefault();
    setSelected(next);
    document.getElementById(`${groupId}-tab-${next}`)?.focus();
  };
  return <div className="grid gap-6 lg:grid-cols-2">
    <div className="label min-w-0">
      <p className="eyebrow">Planned gateway endpoints</p>
      <ul>{endpoints.map(([method, path, access, description]) =>
        <li className="border-b border-line py-3" key={method + path}>
          <div className="flex flex-wrap items-baseline justify-between gap-2"><code>{method} {path}</code><span className="chip">{access}</span></div>
          <p className="t-small mt-2 text-mute">{description}</p>
        </li>)}</ul>
    </div>
    <div className="min-w-0">
      <div role="tablist" aria-label="Request examples" className="flex flex-wrap gap-2">
        {examples.map(([name], i) => <button key={name} className="chip" type="button" role="tab" aria-selected={i === selected}
          id={`${groupId}-tab-${i}`} aria-controls={`${groupId}-panel`} tabIndex={i === selected ? 0 : -1}
          onKeyDown={e => focusExample(e, i)} onClick={() => setSelected(i)}>{name}</button>)}
      </div>
      <pre className="code mt-3" role="tabpanel" id={`${groupId}-panel`} tabIndex={0} aria-labelledby={`${groupId}-tab-${selected}`}><code>{`curl '${base}${examples[selected][1]}'`}</code></pre>
      <Link className="link mt-5" href="/developers">Open the developer console →</Link>
    </div>
  </div>;
}
