import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": "/src",
    },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test/setup.ts"],
    include: ["src/**/*.test.{ts,tsx}"],
    // Vitest 3+ narrowed restoreMocks to vi.spyOn spies; mockReset keeps the
    // Vitest 2 behaviour of resetting every vi.fn() between tests, without
    // which call history leaks from one test into the next.
    restoreMocks: true,
    mockReset: true,
  },
});
