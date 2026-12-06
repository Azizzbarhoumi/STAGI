import {defineConfig} from '@playwright/test';

/**
 * Demo test: plays the golden path against the running stack (docker compose up --build -d),
 * whose AI service runs in replay with no keys.
 *
 * E2E_BASE_URL  front end to test (default http://localhost:3000, the Compose service)
 * E2E_CHANNEL   browser channel (default msedge, already on Windows; set "chromium" to use the
 *               Playwright browser where it is installed)
 * E2E_SKIP_RESET=1  do not reset the database before the run
 *
 * Projects: "golden" plays the golden path on fresh demo data; "smoke" (one test per use case) runs after it,
 * on the data it leaves (verified organisme, published offer, CV, application, interview); "ui" holds the
 * login and dictionary tests. Reports go to deliverables/tests (junit.xml and the HTML report).
 */
export default defineConfig({
  testDir: './e2e',
  timeout: 3 * 60_000,
  expect: {timeout: 10_000},
  workers: 1,
  reporter: [
    ['list'],
    ['junit', {outputFile: '../deliverables/tests/junit.xml'}],
    ['html', {outputFolder: '../deliverables/tests/playwright-report', open: 'never'}],
  ],
  projects: [
    {name: 'golden', testMatch: /golden\.spec\.ts/},
    {name: 'smoke', testMatch: /smoke\.spec\.ts/, dependencies: ['golden']},
    // resets the data itself: runs after the smoke tests, which use what the golden path leaves
    {name: 'alignment', testMatch: /alignment\.spec\.ts/, dependencies: ['smoke']},
    {name: 'ui', testMatch: /(login|i18n-keys)\.spec\.ts/},
  ],
  use: {
    baseURL: process.env.E2E_BASE_URL ?? 'http://localhost:3000',
    channel: process.env.E2E_CHANNEL === 'chromium' ? undefined : (process.env.E2E_CHANNEL ?? 'msedge'),
    viewport: {width: 1366, height: 860},
    actionTimeout: 30_000,
    trace: 'off',
    screenshot: 'only-on-failure',
  },
});
