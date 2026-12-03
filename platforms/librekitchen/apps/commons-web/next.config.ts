import type { NextConfig } from "next";
const config: NextConfig = {
  outputFileTracingRoot: process.cwd(),
  output: "standalone",
  poweredByHeader: false,
  reactStrictMode: true,
};
export default config;
