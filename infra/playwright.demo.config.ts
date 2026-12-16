import path from "node:path";

import { defineConfig, devices } from "../apps/web/node_modules/@playwright/test";

export default defineConfig({
  testDir: "../apps/web/tests/e2e",
  testMatch: "planning-demo.spec.ts",
  outputDir: "../apps/web/test-results/planning-demo",
  workers: 1,
  timeout: 90000,
  expect: { timeout: 15000 },
  use: { baseURL: "http://127.0.0.1:3101", trace: "retain-on-failure", reducedMotion: "reduce" },
  webServer: {
    command: "node infra/scripts/planning-e2e-web.mjs",
    cwd: path.resolve(__dirname, ".."),
    url: "http://127.0.0.1:3101/documentacao/app",
    timeout: 120000,
    reuseExistingServer: false,
    env: { WEB_AUTH_API_URL: "http://127.0.0.1:1" },
  },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    { name: "mobile", use: { ...devices["iPhone 13"], defaultBrowserType: "chromium" } },
  ],
});
