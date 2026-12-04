import { itemUrl, stack3 } from "@/lib/stack3";
import { stack2Records, stack2Url } from "@/lib/stack2";
import { definitions, recordUrl } from "@/lib/specs";
import { ApiError } from "@/lib/api";
import { productUrl, shard, site, urlEntry, xml } from "@/lib/sitemap";

const missing = () => new Response(null, { status: 404, headers: { "Cache-Control": "no-store" } });

export async function GET(_request: Request, { params }: { params: Promise<{ name: string }> }) {
  const { name } = await params;
  if (name === "static.xml") {
    return xml("urlset", ["/", "/food", "/search", "/recipes", "/kitchens", "/about", "/transparency", "/contribute", "/developers", "/diets", "/specs", "/specs/stack1", "/specs/stack2", "/specs/stack3", ...definitions.map(r => recordUrl(r.id)), "/specs/stack2/resources", ...stack2Records.map(r => stack2Url(r.id)), ...[...stack3.packages, ...stack3.references].map(r => itemUrl(r.id))].map(path =>
      urlEntry(site() + path, process.env.KNOWNFOOD_WEB_BUILD_DATE!)));
  }
  const match = /^products-(0|[1-9]\d*)\.xml$/.exec(name);
  if (!match || !Number.isSafeInteger(Number(match[1]))) return missing();
  try {
    const { items } = await shard(Number(match[1]));
    function* entries() {
      for (const item of items) yield urlEntry(productUrl(item.slug), item.updated_at);
    }
    return xml("urlset", entries());
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return missing();
    throw error;
  }
}
