import { defineConfig, devices } from "@playwright/test";

// Тест хоёр серверийг өөрөө асаана. Эхлээд `npm run build` хийсэн байх ёстой.
const python = process.env.PYTHON ?? "python3";
export default defineConfig({
  testDir: "e2e",
  fullyParallel: true,
  workers: 4,
  use: { baseURL: "http://127.0.0.1:3100", channel: "chrome", trace: "retain-on-failure" },
  projects: [
    { name: "desktop", use: { viewport: { width: 1280, height: 900 } } },
    { name: "phone", use: { ...devices["Pixel 7"], channel: "chrome" } },
  ],
  webServer: [
    { command: `${python} -m uvicorn server:app --app-dir ../api --port 8100 --log-level warning`, url: "http://127.0.0.1:8100/api/health", timeout: 60_000 },
    { command: "npx next start -p 3100", url: "http://127.0.0.1:3100", timeout: 60_000 },
  ],
});
