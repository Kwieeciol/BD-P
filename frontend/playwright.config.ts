import { defineConfig } from "@playwright/test"

const API_PORT = 8010
const APP_PORT = 3100

export default defineConfig({
  testDir: "e2e",
  workers: 1,
  timeout: 30_000,
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: `http://localhost:${APP_PORT}`,
    channel: process.env.PW_CHANNEL ?? "chrome",
    locale: "pl-PL",
    timezoneId: "Europe/Warsaw",
    screenshot: "only-on-failure",
    trace: "retain-on-failure",
  },
  webServer: [
    {
      command: "uv run --directory ../backend --with uvicorn python scripts/e2e_server.py",
      url: `http://localhost:${API_PORT}/cities`,
      env: { E2E_API_PORT: String(API_PORT), PYTHONIOENCODING: "utf-8" },
      timeout: 120_000,
    },
    {
      command: `npx next dev --port ${APP_PORT}`,
      url: `http://localhost:${APP_PORT}`,
      env: {
        API_URL: `http://localhost:${API_PORT}`,
        NEXT_DIST_DIR: ".next-e2e",
      },
      timeout: 240_000,
    },
  ],
})
