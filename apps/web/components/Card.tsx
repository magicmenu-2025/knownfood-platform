import Link from "next/link";
import { ArrowUpRight, Milk, Wheat, Leaf, Package, Fish } from "lucide-react";
import { label, money, type Sheet } from "@/lib/api";
export function Card({ p }: { p: Sheet }) {
  const f = p.formulation,
    b = p.price_estimates?.[0],
    states =
      f?.allergen_assessments?.filter((a) => a.state === "CONTAINS") || [];
  const Icon = p.category_path?.includes("dairy")
    ? Milk
    : /cereal|cracker/i.test(p.canonical_name)
      ? Wheat
      : /tomato/i.test(p.canonical_name)
        ? Leaf
        : /protein/i.test(p.category_path?.join("") || "")
          ? Fish
          : Package;
  return (
    <Link href={"/product/" + p.slug} className="card">
      <div className="cardtop">
        <span className="iconbox">
          <Icon />
        </span>
        <span className="tag">
          {[p.is_retail && "Retail", p.is_foodservice && "Foodservice"]
            .filter(Boolean)
            .join(" · ") || label(p.item_domain)}
        </span>
      </div>
      <small>{p.brand?.canonical_name || "Brand unreported"}</small>
      <h3>{p.canonical_name}</h3>
      <p>
        {f?.packaging_hierarchy_jsonb.pack_string_raw || "Pack size unreported"}
      </p>
      <div className="badges">
        {states.length ? (
          states.slice(0, 3).map((a) => (
            <span key={a.allergen_code} className="badge contains">
              Contains {label(a.allergen_code)}
            </span>
          ))
        ) : (
          <span className="badge unknown">See allergen evidence</span>
        )}
      </div>
      <div className="cardfoot">
        <span>
          {b ? (
            <>
              {money(b.price_low)}–{money(b.price_high)} / {b.pricing_uom}
              <small>
                Estimate · {Math.round(b.confidence_score * 100)}% confidence
              </small>
            </>
          ) : (
            "View product data sheet"
          )}
        </span>
        <ArrowUpRight size={18} />
      </div>
    </Link>
  );
}
