import path from "node:path";

import { defineConfig, devices } from "../apps/web/node_modules/@playwright/test";

const root = path.resolve(__dirname, "..");

export default defineConfig({
  testDir: "../apps/web/tests/e2e",
  testMatch: "planning-integration.spec.ts",
  outputDir: "../apps/web/test-results/planning-integration",
  fullyParallel: false,
  workers: 1,
  timeout: 90000,
  expect: { timeout: 15000 },
  use: { baseURL: "http://127.0.0.1:3101", trace: "retain-on-failure", reducedMotion: "reduce" },
  webServer: [
    {
      command: "node infra/scripts/planning-e2e-api.mjs",
      cwd: root,
      url: "http://127.0.0.1:8101/__health",
      reuseExistingServer: false,
    },
    {
      command: "node infra/scripts/planning-e2e-web.mjs",
      cwd: root,
      url: "http://127.0.0.1:3101/login",
      timeout: 120000,
      reuseExistingServer: false,
      env: { WEB_AUTH_API_URL: "http://127.0.0.1:8101" },
    },
  ],
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    { name: "mobile", use: { ...devices["iPhone 13"], defaultBrowserType: "chromium" } },
  ],
});
