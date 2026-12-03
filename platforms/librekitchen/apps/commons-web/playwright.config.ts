import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests",
  testMatch: "**/*.e2e.spec.ts",
  fullyParallel: true,
  workers: 3,
  timeout: 45000,
  use: {
    baseURL: "http://127.0.0.1:3415",
    trace: "retain-on-failure",
    launchOptions: {
      executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE,
    },
  },
  webServer: {
    command: "node scripts/test-server.mjs",
    url: "http://127.0.0.1:3415/api/health",
    timeout: 60000,
    env: { NEXT_PUBLIC_MOCK_MODE: "true" },
  },
});
