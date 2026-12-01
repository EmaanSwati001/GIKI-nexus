import { defineConfig, devices } from '@playwright/test';

/**
 * Browser tests run against the real app: FastAPI serving the built frontend
 * (`npm run build` first) on a throwaway SQLite database in test-results/.
 */
const PORT = Number(process.env.E2E_PORT || 8799);
const DB = 'frontend/test-results/e2e.db';

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [['list'], ['html', { open: 'never' }]] : 'list',
  timeout: 30_000,
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    trace: 'retain-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: {
    // Run from the repo root; start from a fresh database every time
    command:
      `cd .. && mkdir -p frontend/test-results && rm -f ${DB} && ` +
      `DATABASE_URL=sqlite:///${DB} RATE_LIMIT_ENABLED=false GOOGLE_CLIENT_ID= GEMINI_API_KEY= GROQ_API_KEY= ` +
      `${process.env.PYTHON || 'python3'} -m uvicorn backend.app.main:app --host 127.0.0.1 --port ${PORT}`,
    url: `http://127.0.0.1:${PORT}/health`,
    timeout: 120_000,
    reuseExistingServer: false,
  },
});
