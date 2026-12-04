"use client";
import Link from "next/link";
import { useState } from "react";
import { ArrowRight, Search } from "lucide-react";
type Entry = {
  id: string;
  title: string;
  family: string;
  count: number;
  keywords?: string;
  configs?: string[];
};
export function Library({
  entries,
  stack = 1,
}: {
  entries: Entry[];
  stack?: 1 | 2;
}) {
  const [query, setQuery] = useState("");
  const [family, setFamily] = useState("");
  const terms = query.toLowerCase().trim().split(/\s+/);
  const matches = entries.filter(
    (x) =>
      (!family || family === x.family) &&
      terms.every((term) =>
        [x.id, x.title, x.family, x.keywords, ...(x.configs || [])]
          .join(" ")
          .toLowerCase()
          .includes(term.replace(/\.\d+$/, "")),
      ),
  );
  const families = [...new Set(entries.map((x) => x.family))].sort();
  return (
    <section id="library" className="sp-section">
      <h2>Specification library</h2>
      <div className="sp-filters">
        <label>
          Search specifications
          <span className="sp-search">
            <Search size={18} />
            <input
              type="search"
              placeholder={
                stack === 1
                  ? "Try chicken, allergen or KFS-3110"
                  : "Try chicken, sampling or KFS-3101-0001"
              }
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </span>
        </label>
        <label>
          Filter by family
          <select value={family} onChange={(e) => setFamily(e.target.value)}>
            <option value="">All families</option>
            {families.map((f) => (
              <option key={f}>{f}</option>
            ))}
          </select>
        </label>
      </div>
      <div className="sp-count">
        <span role="status">
          {matches.length} of {entries.length} specifications
        </span>
        {(family || query) && (
          <button
            onClick={() => {
              setQuery("");
              setFamily("");
            }}
          >
            Clear filters
          </button>
        )}
      </div>
      {matches.length ? (
        <ul className="sp-list">
          {matches.map((x) => (
            <li key={x.id}>
              <Link
                prefetch={false}
                href={
                  "/specs/stack" +
                  stack +
                  "/" +
                  x.id.toLowerCase() +
                  (x.configs?.some(
                    (id) => id.toLowerCase() === query.trim().toLowerCase(),
                  )
                    ? "#" + query.trim().toUpperCase()
                    : "")
                }
              >
                <span className="sp-id">{x.id}</span>
                <span>
                  <strong>{x.title}</strong>
                  <small>
                    {x.family} · {x.count}{" "}
                    {stack === 1 ? "clauses" : "sections"}
                    {x.configs?.length
                      ? " · " + x.configs.length + " configurations"
                      : ""}
                  </small>
                </span>
                <ArrowRight size={18} />
              </Link>
            </li>
          ))}
        </ul>
      ) : (
        <p className="sp-note">
          No matches. Try a shorter term or choose another family.
        </p>
      )}
    </section>
  );
}
