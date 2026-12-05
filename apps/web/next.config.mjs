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
      { source: "/specs/stack1/:path*", destination: "/specs", permanent: true },
      { source: "/specs/stack3/:path*", destination: "/specs", permanent: true },
      { source: "/specifications/stack1/:path*", destination: "/specs", permanent: true },
      { source: "/specifications/stack3/:path*", destination: "/specs", permanent: true },
    ];
  },
  async headers() {
    return [
      { source: "/product/:slug", headers: [{ key: "Cache-Control", value: "public, s-maxage=3600, stale-while-revalidate=86400" }] },
      { source: "/robots.txt", headers: [{ key: "Cache-Control", value: "public, max-age=3600, s-maxage=3600, stale-while-revalidate=86400" }] },
    ];
  },
  poweredByHeader: false,
};

