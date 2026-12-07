import Link from "next/link";
import type { Metadata } from "next";
import { Search, SlidersHorizontal, ArrowLeft, ArrowRight } from "lucide-react";
import { Card } from "@/components/Card";
import { big9, label, recallLabel, recallSource, type Results, type Recall } from "@/lib/api";
import { api, sheet } from "@/lib/catalog-server";
type Params = Record<string, string | string[] | undefined>;
export const metadata: Metadata = {
  title: "Search the food index",
  description:
    "Search retail and foodservice product records, compare ingredient and allergen evidence, and review active recall information.",
  alternates: { canonical: "/search" },
};
export default async function SearchPage({
  searchParams,
}: {
  searchParams: Promise<Params>;
}) {
  const raw = await searchParams,
    p = new URLSearchParams();
  for (const key of [
    "q",
    "channel",
    "item_domain",
    "allow_nii",
    "exclude_allergens",
    "offset",
    "view",
  ]) {
    const v = raw[key];
    if (v)
      for (const val of Array.isArray(v) ? v : [v]) if (val) p.append(key, val);
  }
  const recall = p.get("view") === "recalls",
    offset = Math.max(0, Number(p.get("offset")) || 0),
    limit = 12;
  const url = (n: number) => {
    const query = new URLSearchParams(p);
    query.set("offset", String(n));
    return "/search?" + query;
  };
  const params = new URLSearchParams(p);
  params.delete("view");
  params.set("limit", String(limit));
  params.set("offset", String(offset));
  const alerts = recall
    ? (
        await api<{ results: Recall[] }>(
          "/v1/recalls?limit=12&offset=" + offset,
        )
      ).results
    : [];
  const results = recall
    ? []
    : (await api<Results>("/v1/search?" + params)).results;
  const cards = await Promise.all(results.map((x) => sheet(x.slug)));
  return (
    <div className="knownfood-surface">
      <section className="wrap sub" aria-labelledby="food-index-title">
        <p className="kicker">KNOWING FOOD / INDEX</p>
        <h1 id="food-index-title">{recall ? "Active allergen recalls" : "Search the food index"}</h1>
        <div className="pills">
          <Link href="/search">Product search</Link>
          <Link href="/search?view=recalls">Active allergen recalls</Link>
        </div>
        {recall ? (
          <div>
            {alerts.map((r) => (
              <article className="panel" key={r.id}>
                <small>
                  {r.classification} · {r.report_date}
                </small>
                <h3>
                  {recallSource(r) ? <a href={recallSource(r)}>{recallLabel(r)}</a> : recallLabel(r)}
                </h3>
                <p>{r.reason_for_recall}</p>
              </article>
            ))}
            {!alerts.length && <p>No active recalls on this page.</p>}
          </div>
        ) : (
          <form action="/search">
            <div className="searchline">
              <Search />
              <input
                name="q"
                defaultValue={p.get("q") || ""}
                placeholder="Search product names and descriptions"
                aria-label="Search terms"
              />
              <button>Search</button>
            </div>
            <div className="searchlayout">
              <aside>
                <h3>
                  <SlidersHorizontal size={19} /> Filters
                </h3>
                {[
                  ["channel", "Channel", ["retail", "foodservice"]],
                  [
                    "item_domain",
                    "Item domain",
                    [
                      "food",
                      "beverage",
                      "supplement",
                      "non_food_disposable",
                      "non_food_chemical",
                      "non_food_equipment",
                    ],
                  ],
                ].map(([key, title, values]) => (
                  <label className="group" key={String(key)}>
                    {title}
                    <select
                      name={String(key)}
                      defaultValue={p.get(String(key)) || ""}
                    >
                      <option value="">All</option>
                      {(values as string[]).map((v) => (
                        <option key={v} value={v}>
                          {label(v)}
                        </option>
                      ))}
                    </select>
                  </label>
                ))}
                <fieldset>
                  <legend>Exclude allergens</legend>
                  {big9.map((a) => (
                    <label key={a}>
                      <input
                        type="checkbox"
                        name="exclude_allergens"
                        value={a}
                        defaultChecked={p.getAll("exclude_allergens").includes(a)}
                      />
                      {label(a)}
                    </label>
                  ))}
                </fieldset>
                <label className="toggle">
                  <input
                    type="checkbox"
                    name="allow_nii"
                    value="true"
                    defaultChecked={p.get("allow_nii") === "true"}
                  />{" "}
                  Include NII
                </label>
                <small>
                  Strict Verified Free-From is the default. Include NII also
                  accepts “Not Intentionally Included.” Cross-contact remains
                  unverified.
                </small>
                <button>Apply filters</button>
                <Link href="/search">Reset filters</Link>
              </aside>
              <section>
                <h2>
                  {p.get("q")
                    ? "Results for “" + p.get("q") + "”"
                    : "Product records"}
                </h2>
                {p.get("allow_nii") === "true" && (
                  <p className="notice">
                    NII records are included in allergen exclusions.
                  </p>
                )}
                <div className="cards results">
                  {cards.map((s) => (
                    <Card p={s} key={s.id} />
                  ))}
                </div>
                {!cards.length && (
                  <div className="panel">
                    No matching products. Adjust the query or filters.
                  </div>
                )}
              </section>
            </div>
          </form>
        )}
        <div className="pager">
          {offset > 0 && (
            <Link href={url(Math.max(0, offset - limit))}>
              <ArrowLeft /> Previous
            </Link>
          )}
          {(recall ? alerts : cards).length === limit && (
            <Link href={url(offset + limit)}>
              Next <ArrowRight />
            </Link>
          )}
        </div>
      </section>
    </div>
  );
}
