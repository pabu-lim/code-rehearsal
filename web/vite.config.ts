import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  base: "/",
  build: { outDir: "dist", emptyOutDir: true, chunkSizeWarningLimit: 6000 },
  server: {
    port: 5173,
    proxy: { "/api": { target: "http://localhost:7878", headers: { host: "localhost:7878" } } },
  },
});
