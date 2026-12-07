import { fileURLToPath } from "node:url";
const root = fileURLToPath(new URL(".", import.meta.url));
export default {
  agentRules: false,
  devIndicators: false,
  output: "standalone",
  outputFileTracingRoot: root,
  turbopack: { root },
  env: { KNOWNFOOD_WEB_BUILD_DATE: new Date().toISOString() },
  async redirects() {
    return [
      // Preserve links shared before the library navigation used page fragments.
      { source: "/index", destination: "/food#index", permanent: true },
      { source: "/states", destination: "/food#states", permanent: true },
      { source: "/recalls", destination: "/search?view=recalls", permanent: true },
      { source: "/sheet", destination: "/food#sheet", permanent: true },
      { source: "/rights", destination: "/food#rights", permanent: true },
      { source: "/catalog", destination: "/recipes#catalog", permanent: true },
      { source: "/protocols", destination: "/recipes#protocols", permanent: true },
      { source: "/trust", destination: "/recipes#trust", permanent: true },
      { source: "/sources", destination: "/recipes#sources", permanent: true },
      { source: "/twin", destination: "/kitchens#twin", permanent: true },
      { source: "/run", destination: "/kitchens#run", permanent: true },
      { source: "/proof", destination: "/kitchens#proof", permanent: true },
      { source: "/receiving", destination: "/kitchens#receiving", permanent: true },
      { source: "/shared", destination: "/kitchens#shared", permanent: true },
      { source: "/api", destination: "/developers", permanent: true },
      { source: "/specs/stack1/:path*", destination: "/specs", permanent: true },
      { source: "/specs/stack3/:path*", destination: "/specs", permanent: true },
      { source: "/specifications/stack1/:path*", destination: "/specs", permanent: true },
      { source: "/specifications/stack3/:path*", destination: "/specs", permanent: true },
    ];
  },
  async headers() {
    return [
      ...["/api/:path*", "/developers/:path*", "/contribute/:path*", "/brands/:path*", "/search", "/specs/stack2/comment"].map(source => ({
        source, headers: [{ key: "Cache-Control", value: "private, no-store" }],
      })),
      ...["/diets", "/recipes", "/dags/:slug/compare"].map(source => ({
        source, headers: [{ key: "Cache-Control", value: "public, s-maxage=60, stale-while-revalidate=60" }],
      })),
      { source: "/product/:slug", headers: [{ key: "Cache-Control", value: "public, s-maxage=3600, stale-while-revalidate=86400" }] },
      { source: "/robots.txt", headers: [{ key: "Cache-Control", value: "public, max-age=3600, s-maxage=3600, stale-while-revalidate=86400" }] },
    ];
  },
  poweredByHeader: false,
};

