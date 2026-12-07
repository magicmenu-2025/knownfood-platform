"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { LibraryHero } from "./library-landing";
import { recallLabel, recallSource, type Stats, type Recall } from "@/lib/api";
import { SITE_NAME } from "@/lib/site";

type PublicRecall = Recall & { undeclared_allergens?: string[] };

// A pre-cutover image can be built while the catalog is offline. Recover missing
// sections from the configured same-origin relay on the first browser visit.
function useMissingFeed<T>(path: string, missing: boolean) {
  const [data, setData] = useState<T | null>(null);
  useEffect(() => {
    if (!missing) return;
    const controller = new AbortController();
    fetch("/api/catalog/" + path, { signal: controller.signal })
      .then(async response => {
        if (response.ok) setData(await response.json() as T);
      }).catch(() => {});
    return () => controller.abort();
  }, [missing, path]);
  return data;
}

export function FoodHero({ initial }: { initial: Stats | null }) {
  const live = useMissingFeed<Stats>("stats", !initial);
  const stats = initial ?? live;
  const facts: [string, string][] = [];
  if (stats) {
    if (Number.isFinite(stats.indexed_skus)) facts.push(["Indexed products", stats.indexed_skus.toLocaleString("en-US")]);
    if (Number.isFinite(stats.active_recalls)) facts.push(["Active allergen recalls", stats.active_recalls.toLocaleString("en-US")]);
  }
  facts.push(["Allergens assessed", "15 per product"]);
  return (
      <LibraryHero
        index="1"
        name={SITE_NAME}
        question="Food products and ingredients"
        lede={`${SITE_NAME} is the public index of what is sold through stores and foodservice distributors: what each product is, what it contains, how it is packed, and where every fact came from.`}
        facts={facts}
      />
  );
}

export function FoodRecalls({ initial }: { initial: PublicRecall[] | null }) {
  const live = useMissingFeed<{ results: PublicRecall[] }>("recalls?limit=4&offset=0", !initial);
  const recalls = initial ?? live?.results ?? [];
  if (!recalls.length) return <section id="recalls" className="editorial-wrap py-8">
    <h2 className="t-h3">Recall alerts</h2>
    <p>{initial || live ? "The current feed reports no active allergen recalls." : "The recall feed is temporarily unavailable."}</p>
  </section>;
  return <section id="recalls" className="band">
        <div className="editorial-wrap py-16 md:py-24">
          <p className="eyebrow">Recall alerts</p><h2 className="t-h2 mt-3">Active allergen recalls</h2>
          <ul className="mt-8">{recalls.map(r => <li key={r.id} className="border-t border-bandline py-4">
            <p className="t-mono text-bandmute">{[r.report_date, r.classification].filter(Boolean).join(" · ")}</p>
            <h3 className="t-h3 mt-2">{recallSource(r) ? <a className="underline" href={recallSource(r)}>{recallLabel(r)}</a> : recallLabel(r)}</h3>
            <p className="mt-2">{r.reason_for_recall}</p>
            {r.undeclared_allergens?.length ? <ul aria-label="Undeclared allergens" className="mt-3 flex flex-wrap gap-2">
              {r.undeclared_allergens.map(allergen => <li className="chip border-bandmute text-bandink" key={allergen}>{allergen.replaceAll("_", " ")}</li>)}
            </ul> : null}
          </li>)}</ul><Link className="link mt-6" href="/search?view=recalls">View recall information →</Link>
        </div>
      </section>;
}
