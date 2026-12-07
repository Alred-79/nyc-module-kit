/// <reference types="vitest/config" />
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The owner's host will mount our backend at /api/enroute-waypoint/.
// Locally, Person 1's server (uvicorn backend.main:app --port 8000) serves at its root,
// so the dev server strips the prefix when forwarding.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api/enroute-waypoint": {
        target: process.env.BACKEND_URL ?? "http://localhost:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api\/enroute-waypoint/, "") || "/",
      },
    },
  },
  // MapLibre alone is about 1 MB; it is one file on purpose so the map works offline once loaded.
  build: { chunkSizeWarningLimit: 1500 },
  test: {
    environment: "node",
    include: ["src/**/*.test.ts"],
  },
});
