import { defineConfig } from "@playwright/test";

// Screenshot della documentazione (#55), con dati inventati (vedi screenshots/server.mjs).
// Prima serve la PWA compilata: npm run build. Poi, una lingua per volta (#116):
//   npx playwright test -c playwright.screenshots.config.js                 → docs/img/screenshot/it/
//   SHOT_LANG=en npx playwright test -c playwright.screenshots.config.js    → docs/img/screenshot/en/
// npm run screenshots fa tutte e due.
const LANG = process.env.SHOT_LANG === "en" ? "en" : "it";
const PORT = LANG === "en" ? 8297 : 8197;

export default defineConfig({
  testDir: "screenshots",
  fullyParallel: false,
  workers: 1,
  timeout: 120_000,
  expect: { timeout: 15_000 },
  reporter: "list",
  use: { baseURL: `http://127.0.0.1:${PORT}`, trace: "off" },
  webServer: {
    command: "node screenshots/server.mjs",
    url: `http://127.0.0.1:${PORT}/api/health`,
    env: { SHOT_LANG: LANG },
    reuseExistingServer: false,
    timeout: 60_000,
  },
  projects: [{ name: "chromium", use: { browserName: "chromium" } }],
});
