import type { MetadataRoute } from "next";
import { site } from "@/lib/sitemap";

// SITE_URL is supplied to the deployed image at runtime.
export const dynamic = "force-dynamic";
export default function robots(): MetadataRoute.Robots {
  return {
    rules: { userAgent: "*", allow: ["/", "/product/", "/search", "/developers"],
      disallow: ["/api/", "/search?*", "/product/*?*"] },
    sitemap: site() + "/sitemap.xml",
  };
}
