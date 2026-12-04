import { defineConfig } from "@playwright/test";

// Geometry gate for the R-1 rendering spike (ADR-0005). Run with `npm run test:geometry` (needs `npx playwright install chromium`).
export default defineConfig({
  testDir: "tests/geometry",
  reporter: "list",
  use: { baseURL: "http://127.0.0.1:5199", browserName: "chromium" },
  webServer: {
    command: "npx vite --host 127.0.0.1 --port 5199 --strictPort",
    url: "http://127.0.0.1:5199/fixtures.html",
    reuseExistingServer: false,
    timeout: 60000,
  },
});
