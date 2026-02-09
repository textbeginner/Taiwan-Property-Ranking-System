// =============================================================================
// Playwright Global Teardown - Taiwan Property Ranking System
// =============================================================================
//
// This file runs once after all tests.
// Use it to clean up global state, clear databases, or generate reports.
//
// =============================================================================

import { FullConfig } from "@playwright/test";

async function globalTeardown(config: FullConfig) {
  console.log("Running global teardown...");

  try {
    // Perform any global cleanup tasks here:
    // - Clear test data from database
    // - Close external connections
    // - Generate custom reports
    // - Clean up temporary files

    // Example: Clean up authentication state
    /*
    const fs = await import('fs/promises');
    try {
      await fs.rm('./e2e/.auth', { recursive: true });
    } catch {
      // Ignore if directory doesn't exist
    }
    */

    console.log("Global teardown complete.");
  } catch (error) {
    console.error("Global teardown failed:", error);
    // Don't throw - teardown failures shouldn't fail the test run
  }
}

export default globalTeardown;
