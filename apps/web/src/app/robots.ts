import type { MetadataRoute } from "next";
import { site } from "@/lib/sitemap";

// SITE_URL is supplied to the deployed image at runtime.
export const revalidate = 3600;
export default function robots(): MetadataRoute.Robots {
  return {
    rules: { userAgent: "*", allow: "/",
      disallow: ["/api/", "/ops/", "/reserve/", "/search?*", "/product/*?*"] },
    sitemap: site() + "/sitemap.xml",
  };
}
