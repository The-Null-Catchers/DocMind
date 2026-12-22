import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 120_000,
  expect: { timeout: 20_000 },
  retries: 1,
  reporter: [["list"]],
  use: {
    baseURL: process.env.WEB_BASE_URL ?? "http://localhost:3000",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
    // E2E_RECORD=1 (local only, never CI) records every test and slows each action so the steps are visible.
    ...(process.env.E2E_RECORD === "1"
      ? { video: { mode: "on" as const, size: { width: 1280, height: 720 } }, launchOptions: { slowMo: 1000 } }
      : {}),
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
});
