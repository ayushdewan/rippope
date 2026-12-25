import path from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, "..");
const outDir = path.resolve(rootDir, "build/web");

export default defineConfig(({ command }) => ({
  root: __dirname,
  envDir: rootDir,
  publicDir: command === "serve" ? outDir : false,
  plugins: [react()],
  build: {
    outDir,
    emptyOutDir: false,
    sourcemap: false,
  },
  server: {
    port: 5173,
    strictPort: false,
  },
}));
