import { api } from "./catalog-server";
import type { components } from "./contracts";
import { SITE_ORIGIN } from "./site";

const size = 25000;
export const site = () => SITE_ORIGIN;
export const productUrl = (slug: string) => site() + "/product/" + encodeURIComponent(slug);

export const manifest = () =>
  api<components["schemas"]["Manifest"]>(`/v1/sitemap/manifest?shard_size=${size}`, 3600);
export const shard = (index: number) =>
  api<components["schemas"]["SitemapShard"]>(`/v1/sitemap/shards/${index}?shard_size=${size}`, 3600);

const entities: Record<string, string> = {
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&apos;",
};
const escape = (value: string) => value.replace(/[&<>"']/g, c => entities[c]);
export const indexEntry = (loc: string) => `<sitemap><loc>${escape(loc)}</loc></sitemap>\n`;
export const urlEntry = (loc: string, lastmod: string) =>
  `<url><loc>${escape(loc)}</loc><lastmod>${escape(lastmod)}</lastmod><changefreq>weekly</changefreq></url>\n`;

// Respect downstream backpressure and avoid constructing a second shard-sized XML string.
export function xml(root: "sitemapindex" | "urlset", entries: Iterable<string>) {
  function* document() {
    yield `<?xml version="1.0" encoding="UTF-8"?>\n<${root} xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n`;
    yield* entries;
    yield `</${root}>\n`;
  }
  const rows = document();
  const encoder = new TextEncoder();
  const body = new ReadableStream<Uint8Array>({
    pull(controller) {
      let chunk = "";
      while (chunk.length < 16384) {
        const row = rows.next();
        if (row.done) break;
        chunk += row.value;
      }
      if (chunk) controller.enqueue(encoder.encode(chunk));
      else controller.close();
    },
    cancel() { rows.return(undefined); },
  });
  return new Response(body, { headers: {
    "Content-Type": "application/xml; charset=utf-8",
    "Cache-Control": "public, max-age=3600, s-maxage=3600, stale-while-revalidate=86400",
  } });
}
