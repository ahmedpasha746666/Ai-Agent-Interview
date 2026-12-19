import path from "node:path";

import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");

  // The FastAPI backend. Requests to /api are proxied so the
  // browser talks to a single origin (no CORS, no hardcoded URLs).
  const apiTarget = env.VITE_API_PROXY_TARGET || "http://127.0.0.1:8000";

  const proxy = {
    "/api": { target: apiTarget, changeOrigin: true },
  };

  return {
    plugins: [react(), tailwindcss()],
    resolve: {
      alias: { "@": path.resolve(import.meta.dirname, "src") },
    },
    server: { port: 5173, proxy },
    preview: { port: 4173, proxy },
    build: {
      target: "es2022",
      // three.js is one large chunk, loaded lazily with the 3D orb.
      chunkSizeWarningLimit: 1000,
    },
  };
});
