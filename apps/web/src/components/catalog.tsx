"use client";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import Image from "next/image";
import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  ChevronRight,
  GitFork,
  Network,
  Search,
  SlidersHorizontal,
  Star,
  Wheat,
} from "lucide-react";
import { catalog } from "@/lib/api-client";
import { declaresTexture, matchesBounds, titleCase } from "@/lib/domain";
import {
  Allergen,
  ErrorText,
  TrustTierBadge,
  useResource,
  useSession,
} from "./shell";
import type { Diet } from "@/types/api";
const descriptors: Record<string, [string, string]> = {
  "herb-roasted-chicken-farro-bowl": ["Grain bowl", "greens"],
  "wild-mushroom-risotto": ["Rice dish", "herbs"],
  "citrus-thyme-reduction": ["Sub-recipe", "citrus"],
  "pepita-herb-chicken-bowl": ["Community fork", "harvest"],
};
export function Catalog() {
  const session = useSession(),
    [q, search] = useState(""),
    [tier, setTier] = useState("0"),
    [diet, setDiet] = useState(""),
    [level, setLevel] = useState(""),
    [free, setFree] = useState<string[]>([]);
  const protocols = useResource<Diet[]>("diets"),
    query = new URLSearchParams({ min_trust_tier: tier });
  if (q) query.set("q", q);
  free.forEach((a) => query.append("free_from_allergens", a));
  const rows = useQuery({
    queryKey: ["catalog", session.demo, query.toString()],
    queryFn: () => catalog(session, query),
    retry: false,
  });
  const d = protocols.data?.find((d) => d.slug === diet);
  const cards = (rows.data ?? [])
    .filter(
      (r) =>
        (!diet || (!!d && matchesBounds(r, d))) &&
        (!level || declaresTexture(r.revision.graph, Number(level))),
    )
    .sort(
      (a, b) =>
        b.revision.trust_tier - a.revision.trust_tier ||
        a.title.localeCompare(b.title),
    );
  function reset() {
    search("");
    setTier("0");
    setDiet("");
    setLevel("");
    setFree([]);
  }
  return (
    <div className="wrap home">
      <section className="hero">
        <div className="hero-copy">
          <div className="kicker">
            <span className="hairline" /> KNOWING RECIPES · LIBREKITCHEN
          </div>
          <h1>
            The recipe
            <br />
            <em>commons.</em>
          </h1>
          <p>
            Good recipes deserve a shared future. Explore ingredients, methods
            and connected preparation steps—with clear versions and respect for their sources.
          </p>
          <div className="links">
            <a href="https://spec.librekitchen.org">
              Read the standards <ArrowUpRight />
            </a>
            <a href="https://api.librekitchen.org/docs">
              API docs <ArrowUpRight />
            </a>
            <Link href="/food">Food knowledge <ArrowUpRight /></Link>
          </div>
        </div>
        <div className="hero-visual">
          <Image
            priority
            src="/harvest.jpg"
            alt="A bowl of vegetables, greens and seeds"
            fill
            sizes="(max-width: 700px) 100vw, 48vw"
          />
          <div className="hero-note">
            <Network size={19} />
            <div>
              <strong>Universal Recipe DAG</strong>
              <small>Ingredients → processes → service</small>
            </div>
          </div>
        </div>
      </section>
      <div className="standard-strip">
        <span>
          <Network />
          Recipe DAG <code>dag/v1</code>
        </span>
        <span>
          <SlidersHorizontal />
          Food Persona <code>persona/v1</code>
        </span>
        <span>
          <Wheat />
          Kitchen Ops <code>ops/v1</code>
        </span>
      </div>
      <section className="catalog-head">
        <div>
          <div className="kicker green">
            <BookOpen size={15} /> PUBLIC LIBRARY
          </div>
          <h2>Recipe catalog</h2>
        </div>
        <label className="search">
          <Search size={19} />
          <input
            aria-label="Search recipes"
            placeholder="Search the recipe catalog…"
            value={q}
            onChange={(e) => search(e.target.value)}
          />
        </label>
      </section>
      <div className="catalog-layout">
        <aside className="filters">
          <div className="section-line">
            <h3>
              <SlidersHorizontal size={16} /> Filters
            </h3>
            <button className="text-btn" onClick={reset}>
              Reset
            </button>
          </div>
          <label>
            Minimum trust tier
            <select value={tier} onChange={(e) => setTier(e.target.value)}>
              {[
                "All trust tiers",
                "Tier 1 · Lint verified",
                "Tier 2 · Telemetry-proven",
                "Tier 3 · Attested",
              ].map((n, i) => (
                <option key={n} value={i}>
                  {n}
                </option>
              ))}
            </select>
          </label>
          <label>
            Diet preset
            <select value={diet} onChange={(e) => setDiet(e.target.value)}>
              <option value="">All protocols</option>
              {protocols.data?.map((d) => (
                <option key={d.id} value={d.slug}>
                  {d.slug.startsWith("fimc") ? "FIMC " : ""}
                  {d.title}
                </option>
              ))}
            </select>
          </label>
          {diet && <small>Matches published per-meal nutrient bounds.</small>}
          <label>
            IDDSI level
            <select value={level} onChange={(e) => setLevel(e.target.value)}>
              <option value="">All texture levels</option>
              {Array.from({ length: 8 }, (_, i) => (
                <option key={i} value={i}>
                  Level {i}
                </option>
              ))}
            </select>
          </label>
          <fieldset>
            <legend>Strict free-from</legend>
            <div className="chips">
              {[
                "tree_nuts",
                "milk",
                "gluten",
                "eggs",
                "peanuts",
                "soybeans",
                "sesame",
                "wheat",
                "fish",
                "crustacean_shellfish",
                "molluscs",
                "mustard",
                "lupin",
                "celery",
                "sulfites",
              ].map((a) => (
                <button
                  key={a}
                  aria-pressed={free.includes(a)}
                  onClick={() =>
                    setFree(
                      free.includes(a)
                        ? free.filter((v) => v !== a)
                        : [...free, a],
                    )
                  }
                >
                  {titleCase(a)}
                </button>
              ))}
            </div>
          </fieldset>
        </aside>
        <div>
          <p className="result-count" aria-live="polite">
            {rows.isPending
              ? "Searching…"
              : cards.length + " recipe" + (cards.length === 1 ? "" : "s")}
          </p>
          <ErrorText error={rows.error || protocols.error} />
          <div className="recipe-grid">
            {cards.map((r) => {
              const info = descriptors[r.slug];
              return (
                <article className="recipe" key={r.id}>
                  <Link href={"/dags/" + r.slug} className="recipe-photo">
                    <Image
                      src={"/" + (info?.[1] ?? "herbs") + ".jpg"}
                      alt=""
                      fill
                      sizes="(max-width: 750px) 100vw, 30vw"
                    />
                    <span>{info?.[0] ?? "Recipe DAG"}</span>
                  </Link>
                  <div className="recipe-body">
                    <div className="section-line">
                      <TrustTierBadge tier={r.revision.trust_tier} />
                      <span className="stars">
                        <Star size={14} />
                        {r.revision.avg_rating
                          ? Number(r.revision.avg_rating).toFixed(1)
                          : "Unrated"}
                      </span>
                    </div>
                    <h3>
                      <Link href={"/dags/" + r.slug}>{r.title}</Link>
                    </h3>
                    <code className="uri">
                      {r.canonical_uri}@{r.revision.semver}
                    </code>
                    <div className="badges">
                      {["tree_nuts", "milk"].map((a) => (
                        <Allergen
                          key={a}
                          name={a}
                          state={r.revision.allergens[a] ?? "UNKNOWN"}
                        />
                      ))}
                    </div>
                    <details>
                      <summary>All allergen states</summary>
                      <div className="badges">
                        {Object.entries(r.revision.allergens).map(([a, v]) => (
                          <Allergen key={a} name={a} state={v} />
                        ))}
                      </div>
                    </details>
                    <div className="card-actions">
                      <Link href={"/dags/" + r.slug}>
                        Open graph <ArrowRight size={15} />
                      </Link>
                      <Link href={"/dags/" + r.slug + "?action=fork"}>
                        <GitFork size={14} /> Fork
                      </Link>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
          {!rows.isPending && !cards.length && (
            <div className="empty">
              <Search />
              <h3>No matching recipes</h3>
              <p>Try a broader search or clear your filters.</p>
              <button onClick={reset}>
                Clear filters <ChevronRight size={15} />
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
