import { defineConfig, devices } from "@playwright/test";

// Un fuso in cui adesso è circa mezzogiorno (#168): le notizie finte sono uscite nelle ultime ore, e poco
// dopo mezzanotte «oggi» resterebbe vuoto. Si sceglie una volta sola: server e test lo ereditano.
if (!process.env.GF_E2E_TZ) {
  const hours = 12 - new Date().getUTCHours();
  // Nei nomi Etc/GMT il segno è al contrario: Etc/GMT-3 è UTC+3.
  process.env.GF_E2E_TZ = hours ? `Etc/GMT${hours > 0 ? "-" : "+"}${Math.abs(hours)}` : "Etc/GMT";
}
process.env.TZ = process.env.GF_E2E_TZ;

// Test nel browser: avviano un sito finto e il server vero (vedi e2e/server.mjs).
// Prima serve la PWA compilata: npm run build.
export default defineConfig({
  testDir: "e2e",
  fullyParallel: false,
  workers: 1,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  use: { baseURL: "http://127.0.0.1:8097", locale: "it-IT", timezoneId: process.env.TZ, trace: "retain-on-failure" },
  webServer: {
    command: "node e2e/server.mjs",
    url: "http://127.0.0.1:8097/api/health",
    reuseExistingServer: false,
    timeout: 60_000,
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
