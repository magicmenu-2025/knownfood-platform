"use client";
import { Search, ArrowRight } from "lucide-react";
import { useState, useEffect } from "react";
import Link from "next/link";
import type { Hit } from "@/lib/api";
export function SearchBox({
  initial = "",
  channel = "",
  instant = false,
}: {
  initial?: string;
  channel?: string;
  instant?: boolean;
}) {
  const [q, setQ] = useState(initial),
    [suggestions, setSuggestions] = useState<{
      query: string;
      channel: string;
      hits: Hit[];
    } | null>(null),
    [open, setOpen] = useState(false);
  const hits = instant && suggestions?.query === q && suggestions.channel === channel
    ? suggestions.hits
    : [];
  useEffect(() => {
    if (!instant || !q.trim()) return;
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const p = new URLSearchParams({ q, limit: "4" });
        if (channel) p.set("channel", channel);
        const r = await fetch("/api/catalog/search?" + p, {
          signal: controller.signal,
        });
        if (r.ok) {
          const data = await r.json();
          if (!controller.signal.aborted) {
            setSuggestions({ query: q, channel, hits: data.results });
          }
        }
      } catch {
        // Suggestions are optional; the search form remains available.
      }
    }, 180);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [q, channel, instant]);
  return (
    <div
      className="searchbox"
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) setOpen(false);
      }}
    >
      <form action="/search" className="searchline">
        <Search size={21} />
        <input
          aria-label="Search food products"
          type="search"
          name="q"
          placeholder="Search food products and descriptions…"
          value={q}
          onFocus={() => setOpen(true)}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Escape") setOpen(false);
          }}
        />
        {channel && <input type="hidden" name="channel" value={channel} />}
        <button>
          Search <ArrowRight size={16} />
        </button>
      </form>
      {open && hits.length > 0 && (
        <div className="suggest">
          {hits.map((h) => (
            <Link key={h.id} href={"/product/" + h.slug}>
              {h.name}
              <ArrowRight size={14} />
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
