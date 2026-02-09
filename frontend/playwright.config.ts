// =============================================================================
// Playwright E2E Testing Configuration - Taiwan Property Ranking System
// =============================================================================
//
// Usage:
//   pnpm test:e2e           # Run all E2E tests
//   pnpm test:e2e:ui        # Run with Playwright UI
//   pnpm test:e2e:debug     # Run in debug mode
//   pnpm test:e2e:headed    # Run with visible browser
//   pnpm test:e2e:report    # View HTML report
//
// Installation:
//   pnpm exec playwright install
//
// =============================================================================

import { defineConfig, devices } from "@playwright/test";

/**
 * Read environment variables
 * @see https://playwright.dev/docs/test-configuration
 */
const isCI = !!process.env.CI;
const baseURL = process.env.BASE_URL || "http://localhost:5173";
const apiURL = process.env.API_URL || "http://localhost:8000";

export default defineConfig({
  // Test directory
  testDir: "./e2e",

  // Test file pattern
  testMatch: "**/*.spec.ts",

  // Timeout for each test
  timeout: 30 * 1000,

  // Timeout for expect assertions
  expect: {
    timeout: 5000,
    toHaveScreenshot: {
      maxDiffPixelRatio: 0.05,
    },
  },

  // Run tests in parallel
  fullyParallel: true,

  // Fail the build on CI if you accidentally left test.only in the source code
  forbidOnly: isCI,

  // Retry on CI only
  retries: isCI ? 2 : 0,

  // Workers - limit in CI to avoid flakiness
  workers: isCI ? 1 : undefined,

  // Reporter configuration
  reporter: [
    // Always output to console
    ["list"],
    // HTML report for detailed analysis
    ["html", { open: isCI ? "never" : "on-failure" }],
    // JUnit for CI integration
    [
      "junit",
      {
        outputFile: "./test-results/e2e-junit.xml",
        embedAnnotationsAsProperties: true,
      },
    ],
    // JSON for programmatic analysis
    ["json", { outputFile: "./test-results/e2e-results.json" }],
  ],

  // Shared settings for all projects
  use: {
    // Base URL for navigation
    baseURL,

    // Collect trace when retrying failed test
    trace: "on-first-retry",

    // Screenshot on failure
    screenshot: "only-on-failure",

    // Video recording
    video: isCI ? "retain-on-failure" : "off",

    // Viewport size
    viewport: { width: 1280, height: 720 },

    // Browser context options
    contextOptions: {
      ignoreHTTPSErrors: true,
    },

    // Extra HTTP headers
    extraHTTPHeaders: {
      "Accept-Language": "zh-TW",
    },

    // Locale
    locale: "zh-TW",

    // Timezone
    timezoneId: "Asia/Taipei",

    // Action timeout
    actionTimeout: 10000,

    // Navigation timeout
    navigationTimeout: 30000,
  },

  // Configure projects for major browsers
  projects: [
    // ==========================================================================
    // Setup Project (runs before all tests)
    // ==========================================================================
    {
      name: "setup",
      testMatch: /global\.setup\.ts/,
    },

    // ==========================================================================
    // Desktop Browsers
    // ==========================================================================
    {
      name: "chromium",
      use: {
        ...devices["Desktop Chrome"],
        // Inject custom styles for testing
        contextOptions: {
          ignoreHTTPSErrors: true,
        },
      },
      dependencies: ["setup"],
    },

    {
      name: "firefox",
      use: { ...devices["Desktop Firefox"] },
      dependencies: ["setup"],
    },

    {
      name: "webkit",
      use: { ...devices["Desktop Safari"] },
      dependencies: ["setup"],
    },

    // ==========================================================================
    // Mobile Browsers
    // ==========================================================================
    {
      name: "mobile-chrome",
      use: { ...devices["Pixel 7"] },
      dependencies: ["setup"],
    },

    {
      name: "mobile-safari",
      use: { ...devices["iPhone 14"] },
      dependencies: ["setup"],
    },

    // ==========================================================================
    // Tablet
    // ==========================================================================
    {
      name: "tablet",
      use: { ...devices["iPad Pro 11"] },
      dependencies: ["setup"],
    },
  ],

  // Web server configuration
  webServer: [
    // Frontend dev server
    {
      command: "pnpm dev",
      url: baseURL,
      reuseExistingServer: !isCI,
      timeout: 120 * 1000,
      stdout: "pipe",
      stderr: "pipe",
    },
    // Backend API server (if running locally)
    // Uncomment if you need to start the backend automatically
    /*
    {
      command: 'cd .. && uvicorn src.api.main:app --host 0.0.0.0 --port 8000',
      url: apiURL,
      reuseExistingServer: !isCI,
      timeout: 120 * 1000,
    },
    */
  ],

  // Global setup/teardown
  globalSetup: "./e2e/global.setup.ts",
  globalTeardown: "./e2e/global.teardown.ts",

  // Output directory for test artifacts
  outputDir: "./test-results/",

  // Snapshot directory
  snapshotDir: "./e2e/__snapshots__",

  // Snapshot path template
  snapshotPathTemplate:
    "{snapshotDir}/{testFilePath}/{arg}{-projectName}{-snapshotSuffix}{ext}",

  // Maximum time for the entire test suite
  globalTimeout: 30 * 60 * 1000, // 30 minutes

  // Preserve output directory
  preserveOutput: isCI ? "always" : "failures-only",

  // Update snapshots
  updateSnapshots: "missing",
});
