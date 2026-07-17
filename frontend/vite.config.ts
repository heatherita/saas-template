import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import path from 'node:path'; // or just 'path' in non-module setups

console.log("VITE CONFIG LOADED");

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "src"),
    },
  },
  build: {
    manifest: "manifest.json", //not manifest:true
    outDir: 'dist',
    emptyOutDir: true,
    rollupOptions: {
      input: path.resolve(__dirname, 'index.html'),
    },
    sourcemap: false,
  },
  server: {
    host: true,           // so it binds 0.0.0.0 in the container
    port: 5173,
    proxy: {
      '/api': 'http://backend:8000',
      '/public': {
        target: "http://backend:8000",
        changeOrigin: true,
      },
      '/auth': 'http://backend:8000',
      '/setup': 'http://backend:8000',
      '/admin': 'http://backend:8000',
      '^/media(?:/|$)': 'http://backend:8000',

    }
  },
  base: "/",
})
