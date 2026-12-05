import {defineConfig} from '@playwright/test';

/**
 * The full guided tour of STAGI, recorded as a video at a slow pace (not part of the test suite):
 *   npx playwright test -c playwright.tour.config.ts
 * TOUR_CV: the PDF the student imports (default: the demo CV of Sami Ben Salah).
 * The video is copied to demo_video/ at the root of the repository.
 */
export default defineConfig({
  testDir: './tour',
  timeout: 20 * 60_000,
  expect: {timeout: 20_000},
  workers: 1,
  reporter: 'list',
  outputDir: './test-results-tour',
  use: {
    baseURL: process.env.E2E_BASE_URL ?? 'http://localhost:3000',
    channel: process.env.E2E_CHANNEL === 'chromium' ? undefined : (process.env.E2E_CHANNEL ?? 'msedge'),
    viewport: {width: 1440, height: 900},
    video: {mode: 'on', size: {width: 1440, height: 900}},
    actionTimeout: 30_000,
    launchOptions: {slowMo: 250},
    trace: 'off',
  },
});
