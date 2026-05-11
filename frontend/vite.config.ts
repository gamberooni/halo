/// <reference types="vitest/config" />
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { resolve } from "path";
import path from "path";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test/setup.ts"],
    css: true,
  },
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  build: {
    rollupOptions: {
      input: {
        index: resolve(__dirname, "index.html"),
        chat: resolve(__dirname, "chat.html"),
      },
    },
  },
  server: {
    proxy: {
      "/app": "http://localhost:8000",
      "/auth": "http://localhost:8000",
      "/chat": "http://localhost:8000",
      "/appointments": "http://localhost:8000",
      "/employees": "http://localhost:8000",
      "/services": "http://localhost:8000",
      "/customers": "http://localhost:8000",
      "/availability": "http://localhost:8000",
      "/bookings": "http://localhost:8000",
      "/outlets": "http://localhost:8000",
      "/blasts": "http://localhost:8000",
      "/leave": "http://localhost:8000",
      "/admin": "http://localhost:8000",
      "/ws": { target: "ws://localhost:8000", ws: true },
    },
  },
});
