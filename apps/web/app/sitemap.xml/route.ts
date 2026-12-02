import { indexEntry, manifest, site, xml } from "@/lib/sitemap";

export async function GET() {
  const { total_shards } = await manifest();
  const base = site() + "/sitemaps/";
  function* entries() {
    yield indexEntry(base + "static.xml");
    for (let i = 0; i < total_shards; i++) yield indexEntry(base + `products-${i}.xml`);
  }
  return xml("sitemapindex", entries());
}
