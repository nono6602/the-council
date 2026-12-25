import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: false,
  workers: 1,
  timeout: 45_000,
  expect: { timeout: 12_000 },
  retries: 0,
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: "http://127.0.0.1:5173",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 1000 } },
      testIgnore: /safari\.spec\.ts/,
    },
    {
      name: "webkit",
      use: { ...devices["Desktop Safari"], viewport: { width: 1440, height: 1000 } },
      testMatch: /safari\.spec\.ts/,
    },
  ],
  webServer: [
    {
      command:
        "rm -rf /tmp/council-e2e-v2 && COUNCIL_DATA_DIR=/tmp/council-e2e-v2 COUNCIL_DEMO_DELAY=0.12 ./.venv/bin/uvicorn server.app.main:app --host 127.0.0.1 --port 8791",
      url: "http://127.0.0.1:8791/api/health",
      reuseExistingServer: false,
      timeout: 30_000,
    },
    {
      command:
        "npm run build && VITE_API_PROXY_TARGET=http://127.0.0.1:8791 npm run preview -- --port 5173",
      url: "http://127.0.0.1:5173",
      reuseExistingServer: false,
      timeout: 40_000,
    },
  ],
});

