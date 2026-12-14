"use client";
import Link from "next/link";
import { useState, useSyncExternalStore } from "react";
import { ArrowDown, ArrowRight, LayoutGrid, List, Search, X } from "lucide-react";
import { families, resultExcerpt, searchEntries, type SearchEntry } from "@/lib/spec-search";
const subscribe = (callback: () => void) => {
  window.addEventListener("popstate", callback);
  window.addEventListener("spec-filters", callback);
  return () => { window.removeEventListener("popstate", callback); window.removeEventListener("spec-filters", callback); };
};
const snapshot = () => window.location.search;
const serverSnapshot = () => "";
function Highlight({ text, query }: { text: string; query: string }) {
  const terms = query.trim().split(/\s+/).filter(Boolean).map((term) => term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  if (!terms.length) return <>{text}</>;
  return <>{text.split(new RegExp("(" + terms.join("|") + ")", "gi")).map((part, i) => i % 2 ? <mark key={i}>{part}</mark> : part)}</>;
}
export function SpecExplorer({ entries }: { entries: SearchEntry[] }) {
  const params = new URLSearchParams(useSyncExternalStore(subscribe, snapshot, serverSnapshot));
  const query = params.get("q") || "";
  const family = params.get("family") || "";
  const sort = params.get("sort") || "id";
  const view = params.get("view") === "list" ? "list" : "grid";
  const [limit, setLimit] = useState(24);
  function update(values: Record<string, string>) {
    const url = new URL(window.location.href);
    for (const [key, value] of Object.entries(values)) {
      if (value) url.searchParams.set(key, value); else url.searchParams.delete(key);
    }
    window.history.replaceState(null, "", url.pathname + url.search + url.hash);
    window.dispatchEvent(new Event("spec-filters"));
    setLimit(24);
  }
  const matches = searchEntries(entries, query, family, sort);
  return <section id="library" className="sp-explorer" aria-labelledby="library-heading">
    <div className="sp-section-heading"><div><p className="sp-label">The working library</p><h2 id="library-heading">Find your specification.</h2></div><span className="sp-edition">v0.1 / Rev NC</span></div>
    <div className="sp-explorer-layout">
      <nav className="sp-families" aria-label="Specification families">
        <p className="sp-label">Browse by family</p>
        <button onClick={() => update({ family: "" })} aria-pressed={!family}><span>All specifications</span><span className="sp-family-count">{entries.length}</span></button>
        {Object.entries(families).map(([code, item]) => <button key={code} onClick={() => update({ family: code })} aria-pressed={family === code}><span><span className="sp-family-code">{code}</span>{item.label}</span><span className="sp-family-count">{entries.filter((e) => e.id.startsWith(code + "-")).length}</span></button>)}
        <Link className="sp-family-resource" href="/specs/stack2/resources">Schemas & downloads <ArrowRight size={16} /></Link>
      </nav>
      <div className="sp-results">
        <div className="sp-search-tools">
          <label className="sp-explorer-search"><span className="sr-only">Search specifications</span><Search size={21} aria-hidden="true" /><input type="search" placeholder="Search a food, requirement or document ID…" value={query} onChange={(event) => update({ q: event.target.value })} aria-describedby="search-help" /></label>
          <div className="sp-search-options"><label>Sort by <select value={sort} onChange={(event) => update({ sort: event.target.value })}><option value="id">Document ID</option><option value="title">Title A–Z</option></select></label><div className="sp-view-toggle" role="group" aria-label="Display results"><button aria-label="Card view" aria-pressed={view === "grid"} onClick={() => update({ view: "" })}><LayoutGrid size={18} /></button><button aria-label="List view" aria-pressed={view === "list"} onClick={() => update({ view: "list" })}><List size={18} /></button></div></div>
        </div>
        <p id="search-help" className="sp-search-help">Search the full text of all {entries.length} documents, including configuration numbers.</p>
        <div className="sp-count"><span role="status" aria-live="polite">{matches.length} of {entries.length} specifications</span>{(family || query) && <button onClick={() => update({ q: "", family: "" })}><X size={14} /> Clear filters</button>}</div>
        {matches.length ? <ul className={"sp-result-list sp-view-" + view}>{matches.slice(0, limit).map((entry) => {
          const code = entry.id.split("-")[0];
          const config = entry.configs.find((id) => id.toLowerCase() === query.trim().toLowerCase());
          return <li key={entry.id}><Link prefetch={false} className={"sp-result-card sp-tone-" + families[code]?.tone} href={"/specs/stack2/" + entry.id.toLowerCase() + (config ? "#" + config : "")}><div className="sp-result-meta"><span className="sp-id"><Highlight text={entry.id} query={query} /></span><span className="sp-draft">Draft</span></div><h3><Highlight text={entry.title} query={query} /></h3><p className="sp-result-summary"><Highlight text={resultExcerpt(entry, query)} query={query} /></p><div className="sp-result-bottom"><span>{entry.sections} sections{entry.configs.length ? " · " + entry.configs.length + " configurations" : ""}</span><ArrowRight size={19} aria-hidden="true" /></div></Link></li>;
        })}</ul> : <div className="sp-empty"><Search size={30} /><h3>No specifications found</h3><p>Try a broader term, a document number, or clear the family filter.</p><button className="sp-action" onClick={() => update({ q: "", family: "" })}>Reset search</button></div>}
        {matches.length > limit && <button className="sp-load-more" onClick={() => setLimit(limit + 24)}>Show more specifications <span>({matches.length - limit} remaining)</span><ArrowDown size={17} /></button>}
      </div>
    </div>
  </section>;
}
