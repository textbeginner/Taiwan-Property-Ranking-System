// =============================================================================
// Vitest Configuration - Taiwan Property Ranking System Frontend
// =============================================================================
//
// Usage:
//   pnpm test           # Run tests in watch mode
//   pnpm test:run       # Run tests once
//   pnpm test:coverage  # Run with coverage
//   pnpm test:ui        # Run with Vitest UI
//
// =============================================================================

import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import path from "path";

export default defineConfig({
  plugins: [react()],

  // Path aliases (must match tsconfig.json)
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
      "@components": path.resolve(__dirname, "./src/components"),
      "@stores": path.resolve(__dirname, "./src/stores"),
      "@hooks": path.resolve(__dirname, "./src/hooks"),
      "@utils": path.resolve(__dirname, "./src/utils"),
      "@types": path.resolve(__dirname, "./src/types"),
      "@test": path.resolve(__dirname, "./src/test"),
    },
  },

  test: {
    // Environment
    environment: "jsdom",

    // Global test APIs (describe, it, expect)
    globals: true,

    // Setup files
    setupFiles: ["./src/test/setup.ts"],

    // Include patterns
    include: [
      "src/**/*.{test,spec}.{js,jsx,ts,tsx}",
      "tests/**/*.{test,spec}.{js,jsx,ts,tsx}",
    ],

    // Exclude patterns
    exclude: [
      "node_modules",
      "dist",
      ".git",
      ".cache",
      "**/e2e/**",
      "**/*.e2e.{test,spec}.{js,jsx,ts,tsx}",
    ],

    // Coverage configuration
    coverage: {
      provider: "v8",
      enabled: true,
      reporter: ["text", "text-summary", "html", "lcov", "json"],
      reportsDirectory: "./coverage",

      // Coverage thresholds
      thresholds: {
        // Global thresholds
        lines: 70,
        branches: 65,
        functions: 70,
        statements: 70,

        // Per-file thresholds for critical modules
        "src/stores/**/*.ts": {
          lines: 80,
          branches: 75,
          functions: 85,
          statements: 80,
        },
      },

      // Include patterns
      include: ["src/**/*.{js,jsx,ts,tsx}"],

      // Exclude patterns
      exclude: [
        "src/test/**",
        "src/**/*.d.ts",
        "src/**/*.stories.{js,jsx,ts,tsx}",
        "src/main.tsx",
        "src/vite-env.d.ts",
      ],

      // Clean coverage on re-run
      clean: true,
    },

    // Reporter configuration
    reporters: ["verbose", "html", "junit"],
    outputFile: {
      junit: "./test-results/junit.xml",
      html: "./test-results/html/index.html",
    },

    // Test timeout
    testTimeout: 10000,

    // Hook timeout
    hookTimeout: 10000,

    // Retry failed tests
    retry: process.env.CI ? 2 : 0,

    // Pool configuration
    pool: "forks",
    poolOptions: {
      forks: {
        singleFork: true,
      },
    },

    // Watch mode configuration
    watch: true,
    watchExclude: ["node_modules", "dist"],

    // Snapshot configuration
    snapshotFormat: {
      escapeString: true,
      printBasicPrototype: true,
    },

    // Mock configuration
    mockReset: true,
    clearMocks: true,
    restoreMocks: true,

    // CSS handling
    css: {
      modules: {
        classNameStrategy: "stable",
      },
    },

    // Dependency optimization
    deps: {
      optimizer: {
        web: {
          include: ["@testing-library/react", "msw"],
        },
      },
    },

    // Type checking
    typecheck: {
      enabled: false, // Use tsc separately for better performance
    },
  },
});
