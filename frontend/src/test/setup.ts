// =============================================================================
// Vitest Test Setup - Taiwan Property Ranking System Frontend
// =============================================================================
//
// This file is run before each test file.
// It sets up the testing environment with necessary configurations.
//
// =============================================================================

import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach, beforeAll, afterAll, vi } from "vitest";

// -----------------------------------------------------------------------------
// Cleanup after each test
// -----------------------------------------------------------------------------
afterEach(() => {
  cleanup();
});

// -----------------------------------------------------------------------------
// Mock window.matchMedia
// -----------------------------------------------------------------------------
Object.defineProperty(window, "matchMedia", {
  writable: true,
  value: vi.fn().mockImplementation((query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(), // deprecated
    removeListener: vi.fn(), // deprecated
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })),
});

// -----------------------------------------------------------------------------
// Mock ResizeObserver
// -----------------------------------------------------------------------------
global.ResizeObserver = vi.fn().mockImplementation(() => ({
  observe: vi.fn(),
  unobserve: vi.fn(),
  disconnect: vi.fn(),
}));

// -----------------------------------------------------------------------------
// Mock IntersectionObserver
// -----------------------------------------------------------------------------
global.IntersectionObserver = vi.fn().mockImplementation(() => ({
  observe: vi.fn(),
  unobserve: vi.fn(),
  disconnect: vi.fn(),
  root: null,
  rootMargin: "",
  thresholds: [],
}));

// -----------------------------------------------------------------------------
// Mock scrollTo
// -----------------------------------------------------------------------------
window.scrollTo = vi.fn();

// -----------------------------------------------------------------------------
// Mock fetch (if not using MSW)
// -----------------------------------------------------------------------------
// Uncomment if you need a basic fetch mock without MSW
// global.fetch = vi.fn();

// -----------------------------------------------------------------------------
// MSW Server Setup (if using Mock Service Worker)
// -----------------------------------------------------------------------------
// Uncomment and configure if using MSW for API mocking
/*
import { server } from './mocks/server';

beforeAll(() => {
  server.listen({ onUnhandledRequest: 'error' });
});

afterEach(() => {
  server.resetHandlers();
});

afterAll(() => {
  server.close();
});
*/

// -----------------------------------------------------------------------------
// Console error/warning suppression for expected errors
// -----------------------------------------------------------------------------
const originalError = console.error;
const originalWarn = console.warn;

beforeAll(() => {
  console.error = (...args: unknown[]) => {
    // Suppress React act() warnings in tests
    if (
      typeof args[0] === "string" &&
      args[0].includes("Warning: An update to")
    ) {
      return;
    }
    originalError.call(console, ...args);
  };

  console.warn = (...args: unknown[]) => {
    // Suppress specific warnings if needed
    originalWarn.call(console, ...args);
  };
});

afterAll(() => {
  console.error = originalError;
  console.warn = originalWarn;
});

// -----------------------------------------------------------------------------
// Custom Matchers
// -----------------------------------------------------------------------------
// Add custom matchers for property-specific assertions
expect.extend({
  toBeValidPrice(received: number) {
    const pass = typeof received === "number" && received > 0 && isFinite(received);
    if (pass) {
      return {
        message: () => `expected ${received} not to be a valid price`,
        pass: true,
      };
    } else {
      return {
        message: () => `expected ${received} to be a valid price (positive number)`,
        pass: false,
      };
    }
  },

  toBeValidQualityGrade(received: string) {
    const validGrades = ["A", "B", "C", "D"];
    const pass = validGrades.includes(received);
    if (pass) {
      return {
        message: () => `expected ${received} not to be a valid quality grade`,
        pass: true,
      };
    } else {
      return {
        message: () =>
          `expected ${received} to be a valid quality grade (A, B, C, or D)`,
        pass: false,
      };
    }
  },
});

// TypeScript declaration for custom matchers
declare global {
  namespace Vi {
    interface Assertion {
      toBeValidPrice(): void;
      toBeValidQualityGrade(): void;
    }
  }
}

// -----------------------------------------------------------------------------
// Test Utilities
// -----------------------------------------------------------------------------
export const PING_TO_SQM = 3.30579;
export const WAN = 10000;

/**
 * Convert square meters to ping (Taiwan unit)
 */
export function sqmToPing(sqm: number): number {
  return sqm / PING_TO_SQM;
}

/**
 * Calculate price per ping
 */
export function calculatePricePerPing(
  totalPriceWan: number,
  areaSqm: number
): number {
  return totalPriceWan / sqmToPing(areaSqm);
}
