// Serves (dev) and copies (build) MediaPipe's face detector files from node_modules, so the
// app can blur faces on the phone without a CDN and without committing large binaries.
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import type { Plugin } from "vite";

const require = createRequire(import.meta.url);
const DIR = dirname(require.resolve("@mediapipe/face_detection/package.json"));
const PREFIX = "face-detection/";
export const FACE_FILES = [
  "face_detection.js",
  "face_detection_full.binarypb",
  "face_detection_short.binarypb",
  "face_detection_full_range.tflite",
  "face_detection_full_range_sparse.tflite",
  "face_detection_short_range.tflite",
  "face_detection_solution_simd_wasm_bin.js",
  "face_detection_solution_simd_wasm_bin.wasm",
  "face_detection_solution_simd_wasm_bin.data",
  "face_detection_solution_wasm_bin.js",
  "face_detection_solution_wasm_bin.wasm",
];

const TYPES: Record<string, string> = { js: "text/javascript", wasm: "application/wasm" };

export function faceAssets(): Plugin {
  return {
    name: "waypoint-face-assets",
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const path = (req.url ?? "").split("?")[0];
        const i = path.indexOf("/" + PREFIX);
        const name = i >= 0 ? path.slice(i + PREFIX.length + 1) : "";
        if (!FACE_FILES.includes(name)) return next();
        res.setHeader("Content-Type", TYPES[name.split(".").pop() ?? ""] ?? "application/octet-stream");
        res.end(readFileSync(join(DIR, name)));
      });
    },
    generateBundle() {
      for (const name of FACE_FILES) {
        this.emitFile({ type: "asset", fileName: PREFIX + name, source: readFileSync(join(DIR, name)) });
      }
    },
  };
}
