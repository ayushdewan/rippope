import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    include: ["convex/**/*.test.ts", "web/src/**/*.test.ts"],
    exclude: ["convex/_generated/**", "node_modules/**"],
    environment: "node",
  },
});
