import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  // Puerto fijo: es el que la API autoriza en BACKEND_CORS_ORIGINS
  server: { port: 5173, strictPort: true },
  // jsdom simula el navegador; TZ fija para que las fechas no dependan del equipo
  test: {
    environment: "jsdom",
    setupFiles: "./src/test/setup.js",
    env: { TZ: "America/Mexico_City" },
  },
});
