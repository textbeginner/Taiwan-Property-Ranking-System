// =============================================================================
// Playwright Global Setup - Taiwan Property Ranking System
// =============================================================================
//
// This file runs once before all tests.
// Use it to set up global state, seed databases, or authenticate users.
//
// =============================================================================

import { chromium, FullConfig } from "@playwright/test";

async function globalSetup(config: FullConfig) {
  console.log("Running global setup...");

  // Get the base URL from the project configuration
  const baseURL = config.projects[0]?.use?.baseURL || "http://localhost:5173";

  // Launch browser for setup tasks
  const browser = await chromium.launch();
  const context = await browser.newContext();
  const page = await context.newPage();

  try {
    // Wait for the application to be ready
    console.log(`Waiting for application at ${baseURL}...`);
    await page.goto(baseURL, { waitUntil: "networkidle", timeout: 60000 });
    console.log("Application is ready.");

    // Perform any global setup tasks here:
    // - Authenticate a test user and save state
    // - Seed the database with test data
    // - Configure feature flags

    // Example: Save authentication state for reuse
    /*
    await page.goto(`${baseURL}/login`);
    await page.fill('[name="email"]', 'test@example.com');
    await page.fill('[name="password"]', 'testpassword');
    await page.click('button[type="submit"]');
    await page.waitForURL(`${baseURL}/dashboard`);

    // Save signed-in state
    await context.storageState({ path: './e2e/.auth/user.json' });
    */

    console.log("Global setup complete.");
  } catch (error) {
    console.error("Global setup failed:", error);
    throw error;
  } finally {
    await browser.close();
  }
}

export default globalSetup;
