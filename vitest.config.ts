import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    include: ["convex/**/*.test.ts"],
    exclude: ["convex/_generated/**", "node_modules/**"],
    environment: "node",
  },
});
