import { defineConfig, devices } from "@playwright/test";

const apiUrl = "http://127.0.0.1:8100";
const appUrl = "http://localhost:5180";

export default defineConfig({
  testDir: "./tests/e2e",
  // The tests share one database, so they run one at a time.
  workers: 1,
  forbidOnly: !!process.env.CI,
  reporter: "list",
  use: { baseURL: appUrl, trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: devices["Desktop Chrome"] }],
  webServer: [
    {
      command: "uv run python -m tests.e2e_server",
      cwd: "../backend",
      url: `${apiUrl}/health/ready`,
      env: { ALLOWED_ORIGINS: appUrl },
    },
    {
      command: "npx vite build && npx vite preview --port 5180",
      url: appUrl,
      env: { API_URL: apiUrl },
    },
  ],
});
