import {defineConfig} from '@playwright/test';

/**
 * Demo test: plays the golden path against the running stack (docker compose up --build -d),
 * whose AI service runs in replay with no keys.
 *
 * E2E_BASE_URL  front end to test (default http://localhost:3000, the Compose service)
 * E2E_CHANNEL   browser channel (default msedge, already on Windows; set "chromium" to use the
 *               Playwright browser where it is installed)
 * E2E_SKIP_RESET=1  do not reset the database before the run
 */
export default defineConfig({
  testDir: './e2e',
  timeout: 3 * 60_000,
  expect: {timeout: 30_000},
  workers: 1,
  reporter: 'list',
  use: {
    baseURL: process.env.E2E_BASE_URL ?? 'http://localhost:3000',
    channel: process.env.E2E_CHANNEL === 'chromium' ? undefined : (process.env.E2E_CHANNEL ?? 'msedge'),
    viewport: {width: 1366, height: 860},
    actionTimeout: 30_000,
    trace: 'off',
    screenshot: 'only-on-failure',
  },
});
