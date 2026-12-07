/// <reference types="vitest/config" />
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import basicSsl from "@vitejs/plugin-basic-ssl";
import { faceAssets } from "./faceAssets.ts";

// The owner's host will mount our backend at /api/enroute-waypoint/.
// Locally, the team's server (uvicorn backend.main:app --port 8000) serves at its root,
// so the dev server strips the prefix when forwarding.
//
// `npm run dev:phone` uses mode "phone": https with a self-signed certificate on your network,
// because phones allow GPS, the camera and the microphone only on secure pages.
export default defineConfig(({ mode }) => {
  const phone = mode === "phone";
  return {
    plugins: [react(), faceAssets(), ...(phone ? [basicSsl()] : [])],
    server: {
      host: phone ? true : undefined,
      proxy: {
        "/api/enroute-waypoint": {
          target: process.env.BACKEND_URL ?? "http://localhost:8000",
          changeOrigin: true,
          rewrite: (path: string) => path.replace(/^\/api\/enroute-waypoint/, "") || "/",
        },
      },
    },
    // MapLibre alone is about 1 MB; it is one file on purpose so the map works offline once loaded.
    build: { chunkSizeWarningLimit: 1500 },
    test: {
      environment: "node",
      include: ["src/**/*.test.ts"],
    },
  };
});
