"use client";
import Link from "next/link";
import { useState } from "react";
import { ArrowRight, Search } from "lucide-react";
type Entry = { id: string; title: string; family: string; count: number };
export function Library({ entries }: { entries: Entry[] }) {
  const [query, setQuery] = useState("");
  const [family, setFamily] = useState("");
  const terms = query.toLowerCase().trim().split(/\s+/);
  const matches = entries.filter(
    (x) =>
      (!family || family === x.family) &&
      terms.every((term) =>
        (x.id + " " + x.title + " " + x.family)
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
              placeholder="Try chicken, allergen or KFS-3110"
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
                href={"/specs/stack1/" + x.id.toLowerCase()}
              >
                <span className="sp-id">{x.id}</span>
                <span>
                  <strong>{x.title}</strong>
                  <small>
                    {x.family} · {x.count} clauses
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
