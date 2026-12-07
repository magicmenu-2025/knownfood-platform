import { productUrl } from "@/lib/sitemap";
import { SITE_NAME } from "@/lib/site";
import { notFound } from "next/navigation";
import type { Metadata } from "next";
import Link from "next/link";
import { DataSheet } from "@/components/DataSheet";
import { type Evidence, type Form } from "@/lib/api";
import { api, ApiError, sheet } from "@/lib/catalog-server";
type Props = { params: Promise<{ slug: string }> };
export const revalidate = 3600;
export function generateStaticParams() {
  return [];
}
async function get(slug: string) {
  try {
    return await sheet(slug, 3600);
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) notFound();
    throw e;
  }
}
export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const p = await get((await params).slug);
  const canonical = productUrl(p.slug);
  const description = p.short_description ||
    "Ingredient, allergen, nutrition and provenance information for " + p.canonical_name;
  return {
    title: p.canonical_name,
    description,
    alternates: { canonical },
    openGraph: { type: "website", title: p.canonical_name, description, url: canonical, siteName: SITE_NAME },
  };
}
export default async function Product({ params }: Props) {
  const p = await get((await params).slug);
  const history = await api<{ versions: Form[]; evidence: Evidence[] }>(
    "/v1/products/" + p.id + "/versions",
    3600,
  );
  const ld = {
    "@context": "https://schema.org",
    "@type": "Product",
    "@id": productUrl(p.slug) + "#product",
    url: productUrl(p.slug),
    name: p.canonical_name,
    description: p.short_description || undefined,
    brand: p.brand
      ? { "@type": "Brand", name: p.brand.canonical_name }
      : undefined,
    gtin14: p.identifiers?.find((i) => i.identifier_type === "GTIN_14")
      ?.identifier_value,
  };
  return (
    <div className="knownfood-surface">
      <section className="wrap sub" aria-labelledby="product-title">
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{
            __html: JSON.stringify(ld).replace(/</g, "\\u003c"),
          }}
        />
        <Link href="/search">← Food index</Link>
        <p className="kicker">
          {p.brand?.canonical_name || "Product record"} · {p.item_domain}
        </p>
        <h1 id="product-title">{p.canonical_name}</h1>
        <DataSheet
          product={p}
          versions={history.versions}
          evidence={[
            ...new Map(
              [...(p.evidence || []), ...history.evidence].map((e) => [e.id, e]),
            ).values(),
          ]}
        />
      </section>
    </div>
  );
}
