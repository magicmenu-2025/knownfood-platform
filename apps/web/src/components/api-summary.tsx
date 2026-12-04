"use client";
import { useState } from "react";
import Link from "next/link";

export type Endpoint = [method: string, path: string, access: string, description: string];
export function ApiBlock({base, endpoints, examples}: {
  base: string; endpoints: Endpoint[]; examples: [string, string][];
}) {
  const [selected, setSelected] = useState(0);
  return <div className="grid gap-6 lg:grid-cols-2">
    <div className="label min-w-0">
      <p className="eyebrow">Endpoint reference</p>
      <ul>{endpoints.map(([method, path, access, description]) =>
        <li className="border-b border-line py-3" key={method + path}>
          <div className="flex flex-wrap items-baseline justify-between gap-2"><code>{method} {path}</code><span className="chip">{access}</span></div>
          <p className="t-small mt-2 text-mute">{description}</p>
        </li>)}</ul>
    </div>
    <div className="min-w-0">
      <div role="group" aria-label="Request examples" className="flex flex-wrap gap-2">
        {examples.map(([name], i) => <button key={name} className="chip" type="button" aria-pressed={i === selected} onClick={() => setSelected(i)}>{name}</button>)}
      </div>
      <pre className="code mt-3" tabIndex={0} aria-label="Example request"><code>{`curl '${base}${examples[selected][1]}'`}</code></pre>
      <Link className="link mt-5" href="/developers">Open the developer console →</Link>
    </div>
  </div>;
}
