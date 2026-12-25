import { defineConfig } from '@playwright/test'

const baseURL = process.env.E2E_BASE_URL || 'http://127.0.0.1:3011'

export default defineConfig({
  testDir: './testing/e2e',
  outputDir: './testing/evidence/test-results',
  timeout: 60_000,
  expect: {
    timeout: 15_000,
  },
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [
    ['list'],
    ['html', { outputFolder: 'testing/reports/playwright-html', open: 'never' }],
    ['json', { outputFile: 'testing/reports/playwright-results.json' }],
  ],
  use: {
    baseURL,
    channel: 'chrome',
    headless: true,
    viewport: { width: 1280, height: 800 },
    trace: 'off',
    screenshot: 'only-on-failure',
    video: 'off',
  },
})
