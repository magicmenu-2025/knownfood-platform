"use client";
import Link from "next/link";
import { useState } from "react";
import { ArrowRight, Search } from "lucide-react";
type Item = {
  id: string;
  title: string;
  kind: string;
  url: string;
  search: string;
};
export function Stack3Search({ items }: { items: Item[] }) {
  const [query, setQuery] = useState("");
  const [type, setType] = useState("");
  const terms = query.trim().toLowerCase().split(/\s+/);
  const matches = items.filter(
    (i) =>
      (type
        ? i.kind === type
        : query.trim() || i.kind === "Work package" || i.kind === "Appendix") &&
      terms.every((t) => i.search.includes(t)),
  );
  return (
    <section className="sp-section" id="library">
      <h2>Explore the compendium</h2>
      <div className="sp-filters">
        <label>
          Search Stack 3
          <span className="sp-search">
            <Search size={18} />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Try oats, KFS-1200 or sampling"
            />
          </span>
        </label>
        <label>
          Show
          <select value={type} onChange={(e) => setType(e.target.value)}>
            <option value="">Browse or search all</option>
            {[
              "Work package",
              "Section",
              "Numbering example",
              "Specification draft",
              "Compendium reference",
              "Appendix",
            ].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </label>
      </div>
      <div className="sp-count">
        <span role="status">
          {matches.length} {matches.length === 1 ? "result" : "results"}
        </span>
        {(query || type) && (
          <button
            onClick={() => {
              setQuery("");
              setType("");
            }}
          >
            Clear filters
          </button>
        )}
      </div>
      <ul className="sp-list">
        {matches.map((i) => (
          <li key={i.id}>
            <Link prefetch={false} href={i.url}>
              <span className="sp-id">{i.id}</span>
              <span>
                <strong>{i.title}</strong>
                <small>{i.kind}</small>
              </span>
              <ArrowRight size={16} />
            </Link>
          </li>
        ))}
      </ul>
      {!matches.length && (
        <p className="sp-note">
          No matches. Try an identifier, a shorter phrase or another type.
        </p>
      )}
    </section>
  );
}
